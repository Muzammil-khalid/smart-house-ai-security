# 🏠 Smart House Security & Automation System with AI-Assisted Monitoring

An Arduino UNO-based smart house security and automation system extended with an AI-powered monitoring layer, real-time computer vision, and an interactive Flask web dashboard.

The project combines embedded systems, Python, OpenCV, YOLOv8n object detection, and a Large Language Model (LLM) assistant called **LEO** to provide intelligent home monitoring and automated safety responses.










---

## 1. What Is This Project?

The Smart House Security and Automation System is a working scale-model smart house designed to detect potential security threats and environmental hazards while providing automated responses.

The Arduino UNO handles all immediate hardware-level safety operations independently. A laptop provides additional intelligent functionality through computer vision, event logging, AI-assisted monitoring, and a web-based dashboard.

The system consists of four main components:

| Layer            | File                                                    | Responsibility                                                                                     |
| ---------------- | ------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Arduino Firmware | `arduino/smart_house_firmware/smart_house_firmware.ino` | Reads sensors and controls buzzers, servo motor, and water pump.                                   |
| Serial Bridge    | `python_bridge.py`                                      | Receives Arduino telemetry through USB serial and records timestamped events.                      |
| Computer Vision  | `vision/yolo_detector.py`                               | Uses YOLOv8n to detect people and animals through a webcam.                                        |
| Dashboard & AI   | `app.py`                                                | Runs Flask, displays sensor information, streams camera frames, and provides the LEO AI assistant. |

All system components share a common event log:

`smart_house_events.log`

This file acts as the central event source for sensor telemetry, camera detections, and dashboard monitoring.

---

## 2. System Architecture

The project follows a two-layer architecture.

### Hardware Layer

The Arduino UNO directly handles:

- Ultrasonic distance measurement.
- Rain detection.
- Flame detection.
- Security wire monitoring.
- Buzzer activation.
- Automatic clothes-rack movement.
- Water pump control.

### AI & Software Layer

The laptop handles:

- USB serial communication.
- Event logging and timestamps.
- Webcam processing.
- YOLOv8n object detection.
- Camera-based person confirmation.
- AI-generated event summaries.
- Flask dashboard and API services.

### Architecture Diagram

```mermaid
flowchart TD
    A[Arduino UNO] --> B[Python Serial Bridge]
    C[Webcam] --> D[YOLOv8n Detector]

    B --> E[(smart_house_events.log)]
    D --> E

    D --> F[camera_frame.jpg]

    E --> G[Flask Backend]
    F --> G

    G --> H[Web Dashboard]
    G --> I[LEO AI Assistant]

    I --> J[OpenRouter API]
    J --> I
    I --> H
```

### Data Flow

```text
Sensors
   |
   v
Arduino UNO
   |
   v
USB Serial Communication
   |
   v
Python Bridge
   |
   v
Event Logging
   |
   +----------------------+
   |                      |
   v                      v
YOLOv8n Vision       Flask Backend
   |                      |
   v                      v
Camera Detection      LEO AI Assistant
   |                      |
   +----------+-----------+
              |
              v
        Web Dashboard
```

---

## 3. Safety Design Principle

One of the most important design principles is the separation of hardware safety operations from AI-based monitoring.

The Arduino is responsible for all physical hardware responses.

- Buzzers are controlled directly by the Arduino.
- The SG90 servo controls the automatic clothes rack.
- The water pump is controlled through a transistor or MOSFET driver.
- Sensor-based safety decisions do not depend on the laptop.
- YOLO camera detection provides additional intrusion information but does not control the hardware alarms.

The vision system adds a software-only `intruder_confirmed` status to the dashboard.

A person detection is considered relevant when YOLO detects a person within the configured 10-second confirmation window after an ultrasonic intrusion trigger.

This approach allows the Arduino to continue its programmed functions even if the laptop, camera, internet connection, or dashboard becomes unavailable.

---

## 4. Hardware Components & Wiring

The following connections must match the Arduino firmware.

| Component          | Arduino Pin | Description                         |
| ------------------ | :---------: | ----------------------------------- |
| Security Wire      |      D2     | Tamper detection using INPUT_PULLUP |
| Flame Sensor DO    |      D3     | Detects possible flame              |
| Rain Sensor DO     |      D4     | Detects rainfall                    |
| Rain Sensor AO     |      A0     | Analog rainfall measurement         |
| Buzzer 1           |      D5     | First warning buzzer                |
| SG90 Servo         |      D6     | Automatic clothes-rack movement     |
| Buzzer 2           |      D7     | Second warning buzzer               |
| HC-SR04 Echo       |      D8     | Ultrasonic echo signal              |
| HC-SR04 Trigger    |      D9     | Ultrasonic trigger signal           |
| Water Pump Control |     D10     | Transistor/MOSFET control           |

### Hardware Components

| Component         | Model                    | Purpose                          |
| ----------------- | ------------------------ | -------------------------------- |
| Microcontroller   | Arduino UNO              | Main hardware controller         |
| Ultrasonic Sensor | HC-SR04                  | Distance and intrusion detection |
| Rain Sensor       | YL-83 / FC-37            | Rain detection                   |
| Flame Sensor      | HW-072 / KY-026          | Possible fire detection          |
| Servo Motor       | SG90                     | Clothes-rack automation          |
| Buzzers           | Piezo ×2                 | Audible warnings                 |
| Security Wire     | Metal Wire Loop          | Tamper detection                 |
| Water Pump        | 5V Mini Submersible Pump | Water-related automation         |
| Webcam            | USB Camera               | AI-based visual monitoring       |

### Power Management

The system uses two separate 5V power rails.

**Rail A: Arduino and Sensors**

Powered through the laptop USB connection.

Supplies:

- Arduino UNO.
- Ultrasonic sensor.
- Flame sensor.
- Rain sensor.
- Piezo buzzers.

**Rail B: Servo and Water Pump**

Powered using an external 5V wall charger with a USB breakout board.

Supplies:

- SG90 servo motor.
- 5V mini submersible water pump.

**Important:** Both power rails must share a common ground. The pump must use an appropriate transistor or MOSFET driver and flyback diode for electrical protection. Do not power the pump or servo directly from an Arduino I/O pin.

See the project power-management diagram for the complete wiring arrangement.

---

## 5. Project Structure

```text
smart_house_system/
│
├── arduino/
│   └── smart_house_firmware/
│       └── smart_house_firmware.ino
│
├── vision/
│   └── yolo_detector.py
│
├── templates/
│   └── index.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   │
│   └── js/
│       └── dashboard.js
│
├── app.py
├── python_bridge.py
├── smart_house_events.log
├── camera_frame.jpg
│
├── preview.html
├── requirements.txt
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

### Important Files

| File               | Description                                                  |
| ------------------ | ------------------------------------------------------------ |
| `app.py`           | Flask backend, API endpoints, and LEO assistant integration. |
| `python_bridge.py` | Reads Arduino serial data and records system events.         |
| `yolo_detector.py` | Performs real-time webcam object detection.                  |
| `index.html`       | Main dashboard interface.                                    |
| `style.css`        | Dashboard styling and layout.                                |
| `dashboard.js`     | Dashboard interactions and live telemetry updates.           |
| `requirements.txt` | Python project dependencies.                                 |
| `.env.example`     | Example environment configuration.                           |
| `preview.html`     | Offline dashboard preview.                                   |

The `preview.html` file is a standalone dashboard snapshot. It is not used by the Flask application. Actual dashboard modifications should be made in `templates/index.html` and the `static/` directory.

---

## 6. Software Requirements

Before running the project, make sure the following are installed:

- Python 3.10 or higher.
- Arduino IDE.
- Arduino UNO board.
- USB webcam (optional but required for computer vision).
- USB cable for Arduino communication.
- Internet connection for OpenRouter-based AI functionality.

### Technologies Used

| Technology  | Purpose                 |
| ----------- | ----------------------- |
| C/C++       | Arduino firmware        |
| Python 3    | Backend processing      |
| Flask       | Web server              |
| OpenCV      | Computer vision         |
| YOLOv8n     | Object detection        |
| Ultralytics | YOLO model integration  |
| PySerial    | Arduino communication   |
| HTML        | Dashboard structure     |
| CSS         | Dashboard styling       |
| JavaScript  | Dashboard functionality |
| OpenRouter  | LLM API integration     |

---

## 7. Installation & Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/USERNAME/REPOSITORY.git
```

Navigate to the project directory:

```bash
cd smart_house_system
```

### Step 2: Install Python Dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Configure Environment Variables

Create a `.env` file using the example configuration:

```bash
cp .env.example .env
```

On Windows Command Prompt:

```cmd
copy .env.example .env
```

Open `.env` and configure the following variables:

| Variable             | Description                                        |
| -------------------- | -------------------------------------------------- |
| `FLASK_SECRET_KEY`   | Secure secret key for Flask sessions.              |
| `OPENROUTER_API_KEY` | API key for the LEO AI assistant.                  |
| `ARDUINO_PORT`       | Arduino serial port, such as COM3 or /dev/ttyACM0. |

Example:

```env
FLASK_SECRET_KEY=your_secret_key
OPENROUTER_API_KEY=your_openrouter_api_key
ARDUINO_PORT=COM3
```

Generate a secure Flask secret key using:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

**Security Notice:** Never upload your `.env` file or API keys to GitHub. Keep `.env` in `.gitignore` and only upload `.env.example`.

---

## 8. Upload Arduino Firmware

1. Open Arduino IDE.

2. Open the following firmware file:

   `arduino/smart_house_firmware/smart_house_firmware.ino`

3. Select Arduino UNO as the board.

4. Select the correct USB serial port.

5. Upload the firmware.

6. Verify that the sensors and hardware components are connected correctly.

**Important:** Close the Arduino IDE Serial Monitor after uploading the firmware. Otherwise, it may lock the serial port and prevent Python from communicating with the Arduino.

---

## 9. Running the Project

The project uses three separate processes.

Open three terminal windows inside the project directory.

### Terminal 1: Arduino Serial Bridge

```bash
python python_bridge.py
```

This process:

- Connects to the Arduino UNO.
- Receives sensor readings through USB serial.
- Records events with timestamps.
- Updates `smart_house_events.log`.

### Terminal 2: YOLO Computer Vision

```bash
python vision/yolo_detector.py
```

This process:

- Opens the webcam.
- Runs YOLOv8n object detection.
- Detects people and animals.
- Records camera detection events.
- Saves the latest camera frame as `camera_frame.jpg`.

For systems without a graphical display:

```bash
HEADLESS=1 python vision/yolo_detector.py
```

### Terminal 3: Flask Dashboard

```bash
python app.py
```

The Flask server starts the dashboard and provides the API services.

### Access the Dashboard

Open your browser:

**Local Access**

```text
http://localhost:5000
```

**Network Access**

```text
http://<laptop-LAN-IP>:5000
```

To find your laptop's IP address:

Windows:

```bash
ipconfig
```

Linux:

```bash
ip addr
```

Mac:

```bash
ifconfig
```

Devices must be connected to the same Wi-Fi network for local network access.

---

## 10. Web Dashboard & LEO AI Assistant

The project includes a Flask-based dashboard that displays live hardware telemetry and provides an interactive AI assistant.

### Dashboard Features

The dashboard polls `/api/telemetry` every 1.5 seconds.

It displays:

- **Proximity:** Ultrasonic sensor distance in centimeters.
- **Intruder Alert:** Current ultrasonic detection state.
- **Wire Loop:** Security wire condition.
- **Fire Status:** Flame sensor readings.
- **Weather:** Rain sensor status.
- **Clothes Rack:** Current rack position.
- **Camera Monitoring:** Latest webcam frame.
- **System Logs:** Recent sensor and detection events.
- **Theme Toggle:** Dark and light dashboard themes.
- **LEO Assistant:** AI-powered conversational monitoring.

### LEO AI Assistant

LEO is a text-based AI assistant integrated through the OpenRouter API.

Its main purpose is to make sensor information easier to understand.

The assistant receives the latest available telemetry information and uses it to answer user questions about the smart house.

Example questions:

```text
What is the current house status?

Has any intrusion been detected?

Is the security wire intact?

What is the current rain status?

Has the camera detected a person?

Summarize the recent system events.
```

LEO is designed to use available telemetry rather than invent sensor readings.

The assistant is used for monitoring and reporting, not for controlling critical hardware operations.

---

## 11. API Reference

The Flask application provides the following endpoints:

| Endpoint            | Method | Description                                           |
| ------------------- | ------ | ----------------------------------------------------- |
| `/`                 | GET    | Loads the main dashboard.                             |
| `/api/telemetry`    | GET    | Returns the latest sensor information in JSON format. |
| `/api/camera_frame` | GET    | Returns the latest webcam frame.                      |
| `/chat`             | POST   | Sends a message to the LEO AI assistant.              |

### Telemetry API Example

Endpoint:

```text
GET /api/telemetry
```

Example response:

```json
{
  "distance": 12,
  "intruder": true,
  "wire_cut": false,
  "fire": false,
  "rain": false,
  "rain_analog": 1022,
  "intruder_confirmed": true,
  "raw_log": "SENSOR DATA: Dist:12 Intruder:1 WireCut:0 Fire:0 Rain:0 RainAnalog:1022"
}
```

### Important Telemetry Fields

| Field                | Description                                                     |
| -------------------- | --------------------------------------------------------------- |
| `distance`           | Current ultrasonic distance in centimeters.                     |
| `intruder`           | Ultrasonic intrusion detection state.                           |
| `wire_cut`           | Security wire tampering state.                                  |
| `fire`               | Possible fire detection state.                                  |
| `rain`               | Rain detection state.                                           |
| `rain_analog`        | Analog rain sensor reading.                                     |
| `intruder_confirmed` | Ultrasonic detection supported by recent YOLO person detection. |
| `raw_log`            | Latest recorded sensor information.                             |

Special values:

- `distance` is `-1` when no distance reading is available.
- `rain_analog` can be `null` when older firmware does not provide the analog reading.
- `intruder_confirmed` is a software-only camera confirmation and does not affect Arduino hardware alarms.

---

## 12. Known Limitations

The current prototype has several limitations:

1. The computer vision and dashboard features require the laptop to remain running.
2. Camera-based detection depends on lighting, camera position, and object distance.
3. Sensor readings may occasionally produce incorrect or unexpected results.
4. The AI assistant requires a valid OpenRouter API key and internet connectivity.
5. LEO's conversation history is stored in the Flask session and is not permanently saved.
6. The camera confirmation window is fixed at 10 seconds.
7. The dashboard displays the latest sensor readings rather than historical charts.
8. The project is a scale-model prototype and has not been validated as a complete real-world home security system.

---

## 13. Troubleshooting

### Serial Connection Lost

**Problem:** `python_bridge.py` repeatedly reports serial connection errors.

**Possible solutions:**

- Close Arduino IDE Serial Monitor.
- Check the Arduino USB connection.
- Verify the `ARDUINO_PORT` setting in `.env`.
- Make sure another process is not using the same serial port.

### Incorrect Serial Data

**Problem:** Serial logs contain unexpected characters.

**Possible solutions:**

- Check the baud rate.
- Ensure Arduino firmware and Python bridge both use 9600 baud.
- Verify the USB connection.
- Ensure only one process is accessing the Arduino serial port.

### Dashboard Shows Missing Values

**Problem:** Dashboard cards display `--` instead of sensor readings.

**Possible solutions:**

- Make sure `python_bridge.py` is running.
- Check that `smart_house_events.log` exists.
- Verify that the log contains valid `SENSOR DATA:` entries.
- Open `/api/telemetry` in the browser to inspect the returned JSON.

### Camera Frame Not Available

**Problem:** The dashboard displays "No camera frame yet."

**Possible solutions:**

- Start `vision/yolo_detector.py`.
- Check webcam permissions.
- Verify that the camera is connected.
- Confirm that `camera_frame.jpg` is being generated.

### LEO Assistant Error

**Problem:** LEO cannot generate a response.

**Possible solutions:**

- Check the OpenRouter API key.
- Verify the internet connection.
- Make sure `OPENROUTER_API_KEY` is configured correctly in `.env`.
- Check the API account and model availability.

### Flask Secret Key Error

**Problem:** Flask refuses to start because the secret key is missing or invalid.

**Solution:**

Generate a new key and configure `FLASK_SECRET_KEY` in your `.env` file.

---

## 14. Future Improvements

Potential future developments include:

- Battery backup for uninterrupted operation.
- Offline LLM integration.
- SMS and push notifications.
- Multi-room monitoring.
- Additional temperature and gas sensors.
- Air-quality monitoring.
- Improved camera detection accuracy.
- Historical telemetry charts.
- Persistent AI conversation history.
- More advanced automation features.

---

## 15. License

This project is licensed under the MIT License.

---

## 16. Acknowledgements

Developed for **Researchathon 2026** at Aga Khan Higher Secondary School, Karachi.

Special thanks to the developers and communities behind:

- [Arduino](https://www.arduino.cc/)
- [Python](https://www.python.org/)
- [Flask](https://flask.palletsprojects.com/)
- [OpenCV](https://opencv.org/)
- [Ultralytics YOLO](https://docs.ultralytics.com/)
- [OpenRouter](https://openrouter.ai/)

---

**Developed by Muzammil Khalid**
