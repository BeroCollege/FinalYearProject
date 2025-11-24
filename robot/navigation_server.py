import cv2
import time
import sys
from flask import Flask, Response
import threading
import numpy as np

app = Flask(__name__)

# Configuration
LOWER_COLOR = np.array([40, 40, 40])   # Green Lower
UPPER_COLOR = np.array([80, 255, 255]) # Green Upper
MIN_CONTOUR_AREA = 500

# Shared Frame Buffer
outputFrame = None
lock = threading.Lock()

def process_frame(frame):
    height, width = frame.shape[:2]
    center_x = width // 2

    # 1. Convert BGR to HSV
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # 2. BEACON DETECTION (Green)
    mask_green = cv2.inRange(hsv, LOWER_COLOR, UPPER_COLOR)
    mask_green = cv2.erode(mask_green, None, iterations=2)
    mask_green = cv2.dilate(mask_green, None, iterations=2)

    # 3. OBSTACLE DETECTION (Brightness/Proximity Simulation)
    # Convert to grayscale
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # Threshold to find dark objects (obstacles usually block light) or very close objects
    # Here we simulate "Obstacle" as a large dark area in front
    _, mask_obstacle = cv2.threshold(gray, 50, 255, cv2.THRESH_BINARY_INV)

    # Check the bottom center of the screen (immediate path)
    roi_obstacle = mask_obstacle[height-200:height, center_x-100:center_x+100]
    obstacle_pixels = cv2.countNonZero(roi_obstacle)

    # Logic State
    msg = "SCANNING..."
    color = (0, 0, 255) # Red
    obstacle_detected = False

    # Draw Obstacle Zone (Visual Debug)
    cv2.rectangle(frame, (center_x-100, height-200), (center_x+100, height), (0, 0, 255), 2)

    # Check Obstacle First (Safety Priority)
    if obstacle_pixels > 5000: # Arbitrary threshold for "Big Obstacle"
        msg = "OBSTACLE DETECTED! STOP"
        color = (0, 0, 255)
        obstacle_detected = True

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
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        cap = cv2.VideoCapture(1)

    if not cap.isOpened():
        return

    while True:
        ret, frame = cap.read()
        if not ret:
            time.sleep(0.1)
            continue

        processed = process_frame(frame)

        # Local Window
        cv2.imshow('Robot Vision System', processed)

        # Handle Window Close event (X button)
        if cv2.waitKey(1) & 0xFF == ord('q') or cv2.getWindowProperty('Robot Vision System', cv2.WND_PROP_VISIBLE) < 1:
            break

        with lock:
            outputFrame = processed.copy()

    cap.release()
    cv2.destroyAllWindows()
    # Shut down Flask server when window closes (optional, but clean)
    os._exit(0)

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
    import os
    t = threading.Thread(target=lambda: app.run(host='0.0.0.0', port=5001, debug=False, use_reloader=False), daemon=True)
    t.start()
    capture_loop()
