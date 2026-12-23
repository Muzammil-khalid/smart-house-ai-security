"""
Serial bridge: reads telemetry lines from the Arduino over USB and
appends them, timestamped, to smart_house_events.log.

This log file is the shared "event bus" between:
  - this script (hardware telemetry)
  - vision/yolo_detector.py (camera detections)
  - app.py (reads the log to answer /api/telemetry and feed LEO)

Run this in its own terminal, alongside app.py and (optionally)
vision/yolo_detector.py.
"""

import os
import time
import serial
from dotenv import load_dotenv

load_dotenv()  # reads .env in the project root, if present

# ---- Configuration ----
# Windows: something like "COM3"
# Linux/Mac: something like "/dev/ttyUSB0" or "/dev/ttyACM0"
SERIAL_PORT = os.environ.get("ARDUINO_PORT", "COM3")
BAUD_RATE = 9600

# Always resolve the log file relative to this script's own location,
# so it writes to the same place no matter what directory you launch
# it from.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(SCRIPT_DIR, "smart_house_events.log")


def read_loop(ser):
    """Read and log lines until a serial error interrupts the connection.
    Raises serial.SerialException upward so the caller can decide whether
    to reconnect."""
    while True:
        if ser.in_waiting > 0:
            raw_line = ser.readline()
            line = raw_line.decode("utf-8", errors="ignore").strip()
            if line:
                timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
                formatted_log = f"[{timestamp}] {line}\n"
                print(formatted_log.strip())
                with open(LOG_FILE, "a") as f:
                    f.write(formatted_log)
        time.sleep(0.1)


def start_serial_bridge():
    """Keeps the bridge alive across transient serial errors (a brief USB
    re-enumeration, Windows momentarily reclaiming the port, static, etc.)
    by reconnecting instead of exiting. Only Ctrl+C or an unset port
    actually stops it."""
    reconnect_delay = 2  # seconds; backs off up to RECONNECT_DELAY_MAX
    RECONNECT_DELAY_MAX = 10

    while True:
        try:
            print(f"[BRIDGE] Connecting to Arduino on {SERIAL_PORT}...")
            ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
            time.sleep(2)  # Allow the Arduino to reset after the port opens
            print("[BRIDGE] Connected! Logging hardware telemetry...")
            print(f"[BRIDGE] Writing to: {LOG_FILE}")
            reconnect_delay = 2  # reset backoff after a successful connect

            read_loop(ser)

        except serial.SerialException as e:
            print(f"[BRIDGE ERROR] Serial connection lost: {e}")
            print(f"[BRIDGE] Retrying in {reconnect_delay}s... "
                  "(Ctrl+C to stop). If this keeps happening, check that "
                  "ARDUINO_PORT is correct and no other program "
                  "— Arduino IDE, VS Code's serial monitor, another "
                  "terminal — has the port open.")
            try:
                ser.close()
            except Exception:
                pass
            time.sleep(reconnect_delay)
            reconnect_delay = min(reconnect_delay * 2, RECONNECT_DELAY_MAX)

        except KeyboardInterrupt:
            print("\n[BRIDGE] Stopping serial bridge.")
            break


if __name__ == "__main__":
    start_serial_bridge()