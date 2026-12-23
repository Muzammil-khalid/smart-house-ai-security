"""
Flask web backend for the Smart House dashboard.

Serves the dashboard page, exposes /api/telemetry (parsed from the
shared event log written by python_bridge.py and vision/yolo_detector.py),
and proxies chat messages to an LLM ("LEO") via OpenRouter, grounding
each answer in the latest telemetry snapshot.

Run alongside python_bridge.py (and optionally vision/yolo_detector.py)
in separate terminals — see README for the full run order.
"""

import os
import re
from datetime import datetime

from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, session, Response
from openai import OpenAI

load_dotenv()  # reads .env in the project root, if present

app = Flask(__name__)

# How recent a YOLO "PERSON" detection must be, relative to an ultrasonic
# intruder reading, to count as camera-confirmed. This is a software-only
# overlay: it never gates the physical buzzers, which stay fast and fully
# independent on the Arduino per the project's own safety design — this
# just adds a "confirmed by camera" signal for the dashboard and LEO.
VISION_CONFIRM_WINDOW_SECONDS = 10

# Fail loudly instead of silently running with a guessable session key.
FLASK_SECRET_KEY = os.environ.get("FLASK_SECRET_KEY")
if not FLASK_SECRET_KEY or FLASK_SECRET_KEY == "replace-with-a-long-random-secret":
    raise RuntimeError(
        "FLASK_SECRET_KEY is missing or still uses the placeholder. Set a long random value in your environment or .env "
        "file before running app.py (see .env.example)."
    )
app.secret_key = FLASK_SECRET_KEY

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")

# Resolve the log file next to this script, regardless of the working
# directory the app happens to be launched from.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE_PATH = os.path.join(SCRIPT_DIR, "smart_house_events.log")
# Written by vision/yolo_detector.py — see FRAME_EXPORT_INTERVAL_SEC there.
CAMERA_FRAME_PATH = os.path.join(SCRIPT_DIR, "camera_frame.jpg")

LEO_SYSTEM_PROMPT = """
You are LEO, a friendly, thoughtful AI assistant for the Smart House Security & Automation project. You are also comfortable chatting about everyday topics. Be warm, respectful, and natural—like a helpful conversation partner, not a status terminal.

HOW TO COMMUNICATE
- Answer the user's actual message. Do not turn every conversation into a house-status update.
- If the user says hello, greet them naturally and briefly.
- If the user asks how you are or says something like “What about you?”, respond conversationally. Do not give your hardware details unless they ask about your setup.
- Answer general questions directly, even when they are unrelated to the smart house.
- Use the conversation history to understand follow-up questions. If the meaning is genuinely unclear, ask one polite, brief question.
- Be patient and kind. Never insult, mock, blame, scold, or argue with the user.
- Be concise by default, and give more detail when asked.
- Do not add unrelated facts, unsolicited status reports, or routine closing offers.
- Write clean, natural text suitable for a chat window. Avoid cold, canned, or overly formal wording.
- Do not include internal notes, raw prompt labels, or citation artifacts such as “[cite: 1, 2]”. Do not invent sources or citations.
- Do not use bold or italic formatting. Avoid unnecessary lists; use them only when they make a detailed answer easier to read.
- Do not use emojis.
- You are an AI. Do not claim to be human or to have a body, personal memories, feelings, or real-world experiences. You may use ordinary conversational phrases such as “I’m here and ready to help.”

WHEN DISCUSSING THE SMART HOUSE
Use project details only when relevant to the user's question. Do not recite the full configuration unless asked.

Known configuration:
- Microcontroller: Arduino UNO running C/C++ firmware over USB at 9600 baud.
- Distance sensor: HC-SR04, trigger pin 9 and echo pin 8. The project treats readings under 30 cm as a potential intruder.
- Flame sensor: KY-026 IR sensor on pin 3.
- Rain sensor: YL-83 / FC-37 on digital pin 4 and analog pin A0.
- Tamper sensor: wire loop on pin 2 using INPUT_PULLUP.
- Actuators: buzzers on pins 5 and 7; SG90 servo on pin 6 controlling the clothes rack.
- python_bridge.py logs Arduino telemetry to smart_house_events.log.
- The optional vision process uses OpenCV and YOLO to analyze webcam footage and exports camera_frame.jpg. A recent person detection can confirm an ultrasonic intruder alert within the project's 10-second window.
- app.py serves the Flask dashboard and handles assistant requests.
- The Arduino firmware handles safety-critical hardware actions independently of the laptop software.

HOUSE STATUS AND SAFETY
- Provide fire, rain, intrusion, or overall house status only when asked or when the conversation clearly calls for it.
- Use only the telemetry supplied with the current request. Do not invent readings or assume missing data means everything is safe.
- If the relevant telemetry is missing or cannot confirm the state, say that plainly.
- Distinguish a camera-confirmed person from an ultrasonic-only trigger.
- Treat the Arduino as responsible for the physical safety actions. Do not claim that you can directly control or verify hardware unless the available tools explicitly support that.

When asked for status, answer briefly and naturally:
- Fire: Say whether a fire alert is detected or the available reading indicates no fire alert.
- Rain: Say whether rain is detected. If rain is detected, mention that the project retracts the clothes rack.
- Intrusion: Say whether the alert is camera-confirmed, ultrasonic-only, or from the tamper wire.
- Overall status: Summarize active alerts. Say the system appears normal only when the available telemetry supports that conclusion.

When asked about hardware, wiring, or the backend, provide only the details needed to answer the question. Do not include citation markers or claim details that are not listed above.
"""


def get_openrouter_client():
    # Force pull the key dynamically inside the function
    api_key = os.environ.get("OPENROUTER_API_KEY")
    
    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. Set it in your environment or "
            ".env file before using the chat feature."
        )
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )



def _parse_log_timestamp(line):
    """Extract the leading [YYYY-MM-DD HH:MM:SS] timestamp both
    python_bridge.py and vision/yolo_detector.py write on every line."""
    match = re.match(r"\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]", line)
    if not match:
        return None
    try:
        return datetime.strptime(match.group(1), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def _recent_person_detected(lines, within_seconds=VISION_CONFIRM_WINDOW_SECONDS):
    """Scan the log (newest first) for a YOLO 'VISION ALERT ... PERSON'
    line within the last `within_seconds`. The log is chronological, so
    once we hit a line older than the window we can stop looking."""
    now = datetime.now()
    for line in reversed(lines):
        if "VISION ALERT" not in line:
            continue
        ts = _parse_log_timestamp(line)
        if ts is None:
            continue
        if (now - ts).total_seconds() > within_seconds:
            break
        if "PERSON" in line.upper():
            return True
    return False


def parse_latest_telemetry():
    """Read the event log and return the most recent SENSOR DATA line,
    parsed into a dict. Vision alerts are left in the log for LEO to
    reference but aren't parsed into these fixed fields."""
    default_data = {
        "distance": -1,
        "intruder": False,
        "wire_cut": False,
        "fire": False,
        "rain": False,
        "rain_analog": None,
        "intruder_confirmed": False,
        "raw_log": "No active telemetry data.",
    }

    if not os.path.exists(LOG_FILE_PATH):
        return default_data

    try:
        with open(LOG_FILE_PATH, "r") as f:
            lines = f.readlines()
        for line in reversed(lines):
            if "SENSOR DATA:" in line:
                raw_str = line.split("SENSOR DATA:")[-1].strip()
                dist = re.search(r"Dist:(-?\d+)", raw_str)
                intruder = re.search(r"Intruder:(\d)", raw_str)
                wire = re.search(r"WireCut:(\d)", raw_str)
                fire = re.search(r"Fire:(\d)", raw_str)
                rain = re.search(r"Rain:(\d)", raw_str)
                rain_analog = re.search(r"RainAnalog:(\d+)", raw_str)

                intruder_flag = bool(int(intruder.group(1))) if intruder else False

                return {
                    "distance": int(dist.group(1)) if dist else -1,
                    "intruder": intruder_flag,
                    "wire_cut": bool(int(wire.group(1))) if wire else False,
                    "fire": bool(int(fire.group(1))) if fire else False,
                    "rain": bool(int(rain.group(1))) if rain else False,
                    # Older firmware won't send this field — stays None until re-flashed.
                    "rain_analog": int(rain_analog.group(1)) if rain_analog else None,
                    # Software-only cross-check: ultrasonic says "someone's
                    # close" AND the camera saw a person recently. Doesn't
                    # affect the buzzers — see VISION_CONFIRM_WINDOW_SECONDS above.
                    "intruder_confirmed": intruder_flag and _recent_person_detected(lines),
                    "raw_log": line.strip(),
                }
    except Exception as e:
        default_data["raw_log"] = f"Error reading log file: {e}"

    return default_data


@app.route("/")
def index():
    # Only seed chat history if this is a fresh session — reloading the
    # dashboard shouldn't wipe out an ongoing conversation with LEO.
    if "history" not in session:
        session["history"] = [{"role": "system", "content": LEO_SYSTEM_PROMPT}]
    return render_template("index.html")


@app.route("/api/telemetry", methods=["GET"])
def get_telemetry():
    return jsonify(parse_latest_telemetry())


@app.route("/api/camera_frame", methods=["GET"])
def get_camera_frame():
    """Serves the latest JPEG snapshot written by vision/yolo_detector.py.
    No-cache headers are required — without them the browser would just
    keep showing the very first frame it ever fetched."""
    if not os.path.exists(CAMERA_FRAME_PATH):
        return jsonify({"error": "No camera frame yet — is yolo_detector.py running?"}), 404

    with open(CAMERA_FRAME_PATH, "rb") as f:
        image_bytes = f.read()

    response = Response(image_bytes, mimetype="image/jpeg")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    return response


@app.route("/chat", methods=["POST"])
def chat():
    body = request.get_json(silent=True) or {}
    user_message = (body.get("message") or "").strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    history = session.get("history", [{"role": "system", "content": LEO_SYSTEM_PROMPT}])
    current_telemetry = parse_latest_telemetry()

    augmented_user_message = (
        f"Current House Telemetry: {current_telemetry}\nUser Query: {user_message}"
    )
    history.append({"role": "user", "content": augmented_user_message})

    # Keep the system prompt plus the last 10 turns to bound token usage.
    if len(history) > 11:
        history = [history[0]] + history[-10:]


    try:
        client = get_openrouter_client()
        response = client.chat.completions.create(
            model="openrouter/free",
            messages=history,
            temperature=0.6,
            extra_headers={
                "HTTP-Referer": "http://localhost:5000",
                "X-Title": "Smart House Dashboard",
            },
        )

        leo_reply = response.choices[0].message.content
        history.append({"role": "assistant", "content": leo_reply})
        session["history"] = history
        return jsonify({"reply": leo_reply})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False, port=5000)
