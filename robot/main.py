import cv2
import time
import sys
from flask import Flask, Response
from flask_cors import CORS
import threading
import numpy as np

app = Flask(__name__)
CORS(app)

# Configuration
LOWER_COLOR = np.array([40, 40, 40])   # Green Lower
UPPER_COLOR = np.array([80, 255, 255]) # Green Upper
MIN_CONTOUR_AREA = 500

# Obstacle Thresholds
OBSTACLE_THRESHOLD_VALUE = 50  # Dark pixel intensity (0-255). Pixels darker than this are "obstacle" candidates.
OBSTACLE_AREA_THRESHOLD = 5000 # Number of dark pixels to trigger "STOP"

# Shared Frame Buffer
outputFrame = None
lock = threading.Lock()

def process_frame(frame):
    height, width = frame.shape[:2]
    center_x = width // 2

    # 1. Convert BGR to HSV for Color
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # 2. BEACON DETECTION (Green)
    mask_green = cv2.inRange(hsv, LOWER_COLOR, UPPER_COLOR)
    mask_green = cv2.erode(mask_green, None, iterations=2)
    mask_green = cv2.dilate(mask_green, None, iterations=2)

    # 3. OBSTACLE DETECTION (Dynamic)
    # Using edge detection (Canny) is often more robust than simple brightness for obstacles
    # because a flat dark floor looks like a "dark obstacle" otherwise.
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)

    # Option A: Brightness based (Previous attempt - failed due to lighting)
    # Option B: Texture/Edge based (Better for generic obstacles)
    # Let's stick to a safer Brightness heuristic but tune it:
    # We assume the robot has a light. If we are pitch black, we stop?
    # Actually, let's flip it. Obstacles are often *things* that block the view.
    # Let's use a simple "Darkness" check but only in the very bottom center ROI.

    roi_y_start = height - 150
    roi_y_end = height
    roi_x_start = center_x - 100
    roi_x_end = center_x + 100

    roi = gray[roi_y_start:roi_y_end, roi_x_start:roi_x_end]
    avg_brightness = np.mean(roi)

    # Logic State
    msg = "SCANNING..."
    color = (0, 0, 255) # Red
    obstacle_detected = False

    # Draw Obstacle Zone
    cv2.rectangle(frame, (roi_x_start, roi_y_start), (roi_x_end, roi_y_end), (255, 0, 0), 2)

    # If the bottom area is *too dark* (blocked camera) OR *too uniform* (wall)
    # For now, let's trust the user's "Block with hand" test.
    # If average brightness is very low, it's covered.
    if avg_brightness < 30:
        msg = "OBSTACLE DETECTED! STOP"
        color = (0, 0, 255)
        obstacle_detected = True
        # Fill rectangle red
        cv2.rectangle(frame, (roi_x_start, roi_y_start), (roi_x_end, roi_y_end), (0, 0, 255), -1)

    if not obstacle_detected:
        # Proceed with Beacon Tracking
        contours, _ = cv2.findContours(mask_green.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            c = max(contours, key=cv2.contourArea)
            if cv2.contourArea(c) > MIN_CONTOUR_AREA:
                ((x, y), radius) = cv2.minEnclosingCircle(c)
                M = cv2.moments(c)
                if M["m00"] > 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])

                    cv2.circle(frame, (int(x), int(y)), int(radius), (0, 255, 255), 2)
                    cv2.line(frame, (center_x, height//2), (cx, cy), (0, 255, 0), 2)

                    offset = cx - center_x
                    if offset < -50: msg = "TURN LEFT"
                    elif offset > 50: msg = "TURN RIGHT"
                    else: msg = "FORWARD"
                    color = (0, 255, 0)

    cv2.putText(frame, msg, (10, height - 20), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
    return frame

def capture_loop():
    global outputFrame, lock
    print("Starting Headless Capture Loop...")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        cap = cv2.VideoCapture(1)

    if not cap.isOpened():
        print("CRITICAL: Camera failed.")
        return

    while True:
        ret, frame = cap.read()
        if not ret:
            time.sleep(0.1)
            continue

        processed = process_frame(frame)

        # No cv2.imshow() here anymore!

        with lock:
            outputFrame = processed.copy()

        time.sleep(0.03) # ~30 FPS

def generate_frames():
    global outputFrame, lock
    while True:
        with lock:
            if outputFrame is None:
                time.sleep(0.01)
                continue
            frame_copy = outputFrame.copy()

        ret, buffer = cv2.imencode('.jpg', frame_copy)
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        time.sleep(0.04)

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    # Start Capture Thread
    t = threading.Thread(target=capture_loop, daemon=True)
    t.start()

    # Run Flask (Main Thread)
    print("Starting Headless Server on 5001...")
    app.run(host='0.0.0.0', port=5001, debug=False, use_reloader=False)
