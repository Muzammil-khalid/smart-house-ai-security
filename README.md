# Smart House Security & Automation System — AI Layer

Researchathon 2026, Aga Khan Higher Secondary School, Karachi.

This adds a laptop-side AI/vision/dashboard layer on top of the existing
Arduino UNO smart-house build, without changing how the Arduino handles
safety-critical actions. The Arduino keeps working on its own (alarm,
fire pump, clothes rack) even if the laptop, camera, or Wi-Fi are off.

## 1. Wiring (must match the firmware exactly)

| Signal                | Arduino Pin |
|------------------------|:-----------:|
| Wire alarm loop         | D2 (INPUT_PULLUP) |
| IR flame sensor DO      | D3 |
| Rain sensor DO          | D4 |
| Rain sensor AO          | A0 |
| Buzzer 1                | D5 |
| Servo (clothes rack)    | D6 |
| Buzzer 2                | D7 |
| HC-SR04 Echo            | D8 |
| HC-SR04 Trig            | D9 |
| Pump control (transistor/MOSFET base/gate) | D10 |

Servo and pump power come from a **separate battery pack (Rail B)**, not
the Arduino's 5V pin — only their control/signal lines connect to the
Arduino. Tie Rail B's ground to the Arduino's ground. See the project's
wiring diagram PDF for the full power layout, including the flyback
diode across the pump terminals.

## 2. Install

Requires Python 3.10+ and the Arduino IDE.

```bash
cd smart_house_system
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and fill in:
- `FLASK_SECRET_KEY` — any long random string
- `OPENROUTER_API_KEY` — from https://openrouter.ai/
- `ARDUINO_PORT` — e.g. `COM3` (Windows) or `/dev/ttyACM0` (Linux/Mac)

## 3. Upload the firmware

Open `arduino/smart_house_firmware/smart_house_firmware.ino` in the
Arduino IDE, select Board = Arduino UNO and the correct Port, then
Upload. Close the Arduino IDE's Serial Monitor afterward — it will
otherwise lock the port and block `python_bridge.py`.

## 4. Run (three terminals, from the `smart_house_system/` folder)

```bash
# Terminal 1 — reads Arduino telemetry into smart_house_events.log
python python_bridge.py

# Terminal 2 — camera-based person/animal detection (optional)
python vision/yolo_detector.py
# On a headless machine, or if you don't want the preview window:
#   HEADLESS=1 python vision/yolo_detector.py

# Terminal 3 — dashboard + LEO assistant
python app.py
```

Then open **http://localhost:5000** on the laptop, or
**http://<laptop's-LAN-IP>:5000** from any phone/PC on the same Wi-Fi
network (find the IP with `ipconfig` on Windows or `ifconfig`/`ip a` on
Linux/Mac).

## 5. What each layer is responsible for

- **Arduino** — reads all sensors and instantly drives the buzzers,
  servo, and pump. This logic is hardcoded on the board and does not
  depend on the laptop being connected.
- **python_bridge.py** — reads the Arduino's serial telemetry and logs
  it with timestamps.
- **vision/yolo_detector.py** — runs YOLOv8n on the webcam locally
  (no cloud, no cost) and logs person/animal detections to the same
  log file.
- **app.py** — Flask server that parses the log for the dashboard's
  `/api/telemetry` endpoint, and relays chat questions to an LLM
  ("LEO") via OpenRouter, grounded in the latest telemetry.
- **templates/ + static/** — the browser dashboard (live status cards
  + LEO chat box), polling `/api/telemetry` every 1.5s.

## 6. Known limitations to mention in your writeup

- `yolo_detector.py` needs a display for its preview window unless run
  with `HEADLESS=1`.
- The dashboard shows the most recent sensor reading, not a running
  chart — Chart.js graphing (mentioned as a nice-to-have) isn't wired
  up yet.
- LEO's chat memory resets when the Flask server restarts (session
  data isn't persisted to disk).
