import cv2
import threading
import time
from flask import Flask, Response

app = Flask(__name__)

# Global frame buffer
outputFrame = None
lock = threading.Lock()

def log(msg):
    try:
        with open("robot_debug.log", "a") as f:
            f.write(f"{time.ctime()}: {msg}\n")
        print(msg)
    except Exception as e:
        pass

# Beacon Color Definition (HSV Format)
LOWER_COLOR = np.array([40, 40, 40])   # Lower bound of Green
UPPER_COLOR = np.array([80, 255, 255]) # Upper bound of Green
MIN_CONTOUR_AREA = 500

def calculate_motor_command(center_x, frame_width):
    dead_zone_width = 100
    frame_center = frame_width // 2
    if center_x < (frame_center - dead_zone_width // 2):
        return "TURN LEFT"
    elif center_x > (frame_center + dead_zone_width // 2):
        return "TURN RIGHT"
    else:
        return "FORWARD"

def process_frame(frame):
    import numpy as np # ensure numpy is available inside

    # 1. Convert BGR to HSV
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # 2. Create a mask for the defined color
    mask = cv2.inRange(hsv, LOWER_COLOR, UPPER_COLOR)
    mask = cv2.erode(mask, None, iterations=2)
    mask = cv2.dilate(mask, None, iterations=2)

    # 3. Find contours
    contours, _ = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    height, width = frame.shape[:2]
    center_x, center_y = width // 2, height // 2

    # Crosshair
    cv2.line(frame, (center_x - 20, center_y), (center_x + 20, center_y), (200, 200, 200), 1)
    cv2.line(frame, (center_x, center_y - 20), (center_x, center_y + 20), (200, 200, 200), 1)

    beacon_found = False
    if len(contours) > 0:
        c = max(contours, key=cv2.contourArea)
        if cv2.contourArea(c) > MIN_CONTOUR_AREA:
            beacon_found = True
            ((x, y), radius) = cv2.minEnclosingCircle(c)
            M = cv2.moments(c)
            if M["m00"] > 0:
                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])
                cv2.circle(frame, (int(x), int(y)), int(radius), (0, 255, 255), 2)
                cv2.circle(frame, (cx, cy), 5, (0, 0, 255), -1)
                cv2.line(frame, (center_x, center_y), (cx, cy), (0, 255, 255), 2)
                command = calculate_motor_command(cx, width)
                cv2.putText(frame, f"TARGET LOCKED: {command}", (10, height - 20),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    if not beacon_found:
        cv2.putText(frame, "SCANNING FOR BEACON...", (10, height - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

    return frame

def capture_frames():
    global outputFrame, lock
    import numpy as np # Ensure numpy is available

    log("Starting capture thread...")

    # Try to open camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        log("Failed to open camera 0, trying 1...")
        cap = cv2.VideoCapture(1)
        if not cap.isOpened():
            log("Failed to open camera 1. Exiting thread.")
            return

    log("Camera opened successfully. Starting loop.")

    while True:
        success, frame = cap.read()
        if not success:
            log("Failed to read frame")
            time.sleep(0.1)
            continue

        # Process the frame
        processed = process_frame(frame)

        with lock:
            outputFrame = processed.copy()

        time.sleep(0.03) # ~30 FPS

def generate():
    global outputFrame, lock
    while True:
        with lock:
            if outputFrame is None:
                continue
            (flag, encodedImage) = cv2.imencode(".jpg", outputFrame)
            if not flag:
                continue

        yield(b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' +
              bytearray(encodedImage) + b'\r\n')
        time.sleep(0.05)

@app.route("/video_feed")
def video_feed():
    return Response(generate(), mimetype = "multipart/x-mixed-replace; boundary=frame")

if __name__ == '__main__':
    import numpy as np # Needed for global scope if referenced

    # Start background thread
    t = threading.Thread(target=capture_frames, daemon=True)
    t.start()

    log("Starting Flask server on 5001")
    app.run(host="0.0.0.0", port=5001, debug=False, threaded=True, use_reloader=False)
