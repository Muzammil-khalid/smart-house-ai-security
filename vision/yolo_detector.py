"""
Standalone YOLOv8n camera detector.

Runs object detection on the SECOND webcam feed in a background thread
(so grabbing frames never blocks on I/O), and appends detections to
the same smart_house_events.log that python_bridge.py writes to.

Run this in its own terminal.

Press 'q' in the preview window to quit,
or Ctrl+C in the terminal if running headless.
"""

import os
import time
import threading

import cv2
from ultralytics import YOLO


# ============================================================
# CONFIGURATION
# ============================================================

# Camera index:
# 0 = Default / first camera
# 1 = Second camera
CAMERA_INDEX = 0

# COCO class IDs:
# 0=person, 14=bird, 15=cat, 16=dog, 17=horse,
# 18=sheep, 19=cow, 20=elephant, 21=bear,
# 22=zebra, 23=giraffe
TARGET_CLASSES = [
    0,   # person
    14,  # bird
    15,  # cat
    16,  # dog
    17,  # horse
    18,  # sheep
    19,  # cow
    20,  # elephant
    21,  # bear
    22,  # zebra
    23   # giraffe
]

CONFIDENCE_THRESHOLD = 0.50
ALERT_COOLDOWN_SEC = 3.0

# Export dashboard preview approximately 3 times per second
FRAME_EXPORT_INTERVAL_SEC = 0.3

# JPEG quality for dashboard preview
JPEG_QUALITY = 100

# Set HEADLESS=1 if running without a display
HEADLESS = os.environ.get("HEADLESS", "0") == "1"


# ============================================================
# FILE PATHS
# ============================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

# Shared event log used by python_bridge.py and app.py
LOG_FILE = os.path.join(
    PROJECT_ROOT,
    "smart_house_events.log"
)

# Latest camera frame for the web dashboard
FRAME_FILE = os.path.join(
    PROJECT_ROOT,
    "camera_frame.jpg"
)

# Temporary file prevents the dashboard from reading
# a partially written image
FRAME_FILE_TMP = FRAME_FILE + ".tmp"


# ============================================================
# LOAD YOLO MODEL
# ============================================================

model = YOLO("yolov8n.pt")


# ============================================================
# WEBCAM STREAM
# ============================================================

class WebcamStream:
    """
    Reads frames from the webcam using a background thread
    so the main YOLO detection loop does not block while
    waiting for the camera.
    """

    def __init__(self, src=CAMERA_INDEX):

        self.stream = cv2.VideoCapture(src)

        # Camera resolution
        self.stream.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            1280
        )

        self.stream.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            720
        )

        self.stream.set(
            cv2.CAP_PROP_FPS,
            30
        )

        self.grabbed, self.frame = self.stream.read()

        self.started = False

        self.read_lock = threading.Lock()


    def start(self):

        if self.started or not self.stream.isOpened():
            return self

        self.started = True

        self.thread = threading.Thread(
            target=self.update,
            daemon=True
        )

        self.thread.start()

        return self


    def update(self):

        while self.started:

            grabbed, frame = self.stream.read()

            with self.read_lock:

                self.grabbed = grabbed
                self.frame = frame

            # Small delay to reduce unnecessary CPU usage
            time.sleep(0.01)


    def read(self):

        with self.read_lock:

            if self.grabbed:
                return self.frame.copy()

        return None


    def stop(self):

        self.started = False

        if self.stream.isOpened():
            self.stream.release()


# ============================================================
# LOG DETECTIONS
# ============================================================

def log_detection(label, confidence):

    timestamp = time.strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    alert_msg = (
        f"[{timestamp}] "
        f"VISION ALERT: Detected "
        f"{label.upper()} "
        f"({confidence * 100:.1f}%)\n"
    )

    print(alert_msg.strip())

    with open(
        LOG_FILE,
        "a",
        encoding="utf-8"
    ) as f:

        f.write(alert_msg)


# ============================================================
# MAIN PROGRAM
# ============================================================

def main():

    print(
        f"[VISION] Opening second camera "
        f"(device index {CAMERA_INDEX})..."
    )

    # CAMERA_INDEX = 1 means the second camera
    vs = WebcamStream(
        src=CAMERA_INDEX
    ).start()


    # Check if camera opened successfully
    if not vs.stream.isOpened():

        print(
            f"[VISION ERROR] Could not open "
            f"the second camera "
            f"(device index {CAMERA_INDEX})."
        )

        print(
            "[VISION ERROR] Make sure the camera is "
            "connected and not being used by another application."
        )

        return


    # Allow camera to warm up
    time.sleep(1.0)


    last_alert = 0.0
    last_frame_export = 0.0


    print(
        f"[VISION] Running detection using "
        f"camera index {CAMERA_INDEX}."
    )

    print(
        f"[VISION] Logging detections to: "
        f"{LOG_FILE}"
    )

    print(
        f"[VISION] Exporting preview frames to: "
        f"{FRAME_FILE}"
    )


    if HEADLESS:

        print(
            "[VISION] HEADLESS mode enabled. "
            "No preview window will open."
        )

        print(
            "[VISION] Press Ctrl+C to stop."
        )


    try:

        while True:

            # Get the latest frame from the background thread
            frame = vs.read()

            if frame is None:
                continue


            # Run YOLO object detection
            results = model(

                frame,

                imgsz=416,

                classes=TARGET_CLASSES,

                conf=CONFIDENCE_THRESHOLD,

                verbose=False

            )


            annotated_frame = frame


            # Process YOLO results
            for result in results:

                # Draw bounding boxes and labels
                annotated_frame = result.plot(

                    conf=True,

                    line_width=2,

                    font_size=1.0

                )


                # Check each detected object
                for box in result.boxes:

                    cls_id = int(
                        box.cls[0]
                    )

                    confidence = float(
                        box.conf[0]
                    )

                    label = model.names[cls_id]


                    # Prevent repeated alerts
                    if (
                        time.time()
                        - last_alert
                        > ALERT_COOLDOWN_SEC
                    ):

                        log_detection(
                            label,
                            confidence
                        )

                        last_alert = time.time()


            # ====================================================
            # EXPORT CAMERA FRAME FOR WEB DASHBOARD
            # ====================================================

            if (
                time.time()
                - last_frame_export
                > FRAME_EXPORT_INTERVAL_SEC
            ):

                ok, buffer = cv2.imencode(

                    ".jpg",

                    annotated_frame,

                    [
                        cv2.IMWRITE_JPEG_QUALITY,
                        JPEG_QUALITY
                    ]

                )


                if ok:

                    try:

                        # Write image to temporary file first
                        with open(
                            FRAME_FILE_TMP,
                            "wb"
                        ) as f:

                            f.write(
                                buffer.tobytes()
                            )


                    except OSError as error:

                        print(
                            f"[VISION] Skipped frame write: "
                            f"{error}"
                        )


                    else:

                        # Replace old image safely
                        for attempt in range(3):

                            try:

                                os.replace(
                                    FRAME_FILE_TMP,
                                    FRAME_FILE
                                )

                                break


                            except PermissionError:

                                if attempt == 2:

                                    print(
                                        "[VISION] Skipped frame swap "
                                        "because the file is temporarily "
                                        "locked."
                                    )

                                else:

                                    time.sleep(0.05)


                last_frame_export = time.time()


            # ====================================================
            # SHOW CAMERA PREVIEW
            # ====================================================

            if not HEADLESS:

                cv2.imshow(
                    "Smart House Camera Feed - Camera 2",
                    annotated_frame
                )


                # Press Q to quit
                if (
                    cv2.waitKey(1)
                    & 0xFF
                    == ord("q")
                ):

                    break


    except KeyboardInterrupt:

        print(
            "\n[VISION] Stopping camera detector."
        )


    finally:

        vs.stop()

        if not HEADLESS:

            cv2.destroyAllWindows()


# ============================================================
# START PROGRAM
# ============================================================

if __name__ == "__main__":

    main()