import cv2
import time
import sys
from flask import Flask, Response
import threading
import numpy as np

app = Flask(__name__)

# Configuration
LOWER_COLOR = np.array([40, 40, 40])   # Lower bound of Green
UPPER_COLOR = np.array([80, 255, 255]) # Upper bound of Green
MIN_CONTOUR_AREA = 500

# Shared Frame Buffer
outputFrame = None
lock = threading.Lock()

def process_frame(frame):
    # 1. Convert BGR to HSV
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # 2. Mask for Green
    mask = cv2.inRange(hsv, LOWER_COLOR, UPPER_COLOR)
    mask = cv2.erode(mask, None, iterations=2)
    mask = cv2.dilate(mask, None, iterations=2)

    # 3. Contours
    contours, _ = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    height, width = frame.shape[:2]
    center_x, center_y = width // 2, height // 2

    # Draw Crosshair
    cv2.line(frame, (center_x - 20, center_y), (center_x + 20, center_y), (200, 200, 200), 1)
    cv2.line(frame, (center_x, center_y - 20), (center_x, center_y + 20), (200, 200, 200), 1)

    msg = "SCANNING..."
    color = (0, 0, 255) # Red

    if contours:
        c = max(contours, key=cv2.contourArea)
        if cv2.contourArea(c) > MIN_CONTOUR_AREA:
            ((x, y), radius) = cv2.minEnclosingCircle(c)
            M = cv2.moments(c)
            if M["m00"] > 0:
                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])

                # Visuals
                cv2.circle(frame, (int(x), int(y)), int(radius), (0, 255, 255), 2)
                cv2.line(frame, (center_x, center_y), (cx, cy), (0, 255, 0), 2)

                # Logic
                offset = cx - center_x
                if offset < -50: msg = "TURN LEFT"
                elif offset > 50: msg = "TURN RIGHT"
                else: msg = "FORWARD"
                color = (0, 255, 0) # Green

    cv2.putText(frame, msg, (10, height - 20), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
    return frame

def capture_loop():
    global outputFrame, lock
    print("Starting Capture Loop...")

    # Same logic as local_preview.py
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Failed 0, trying 1...")
        cap = cv2.VideoCapture(1)

    if not cap.isOpened():
        print("CRITICAL: No camera found.")
        return

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to read frame")
            time.sleep(0.1)
            continue

        # Process the frame (Detection Logic)
        processed = process_frame(frame)

        # Show the local window (JUST LIKE BEFORE)
        # This ensures the camera stays active and you get instant feedback
        cv2.imshow('Robot Vision System', processed)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

        # Update buffer for the web stream
        with lock:
            outputFrame = processed.copy()

    cap.release()
    cv2.destroyAllWindows()

def generate_frames():
    global outputFrame, lock
    while True:
        with lock:
            if outputFrame is None:
                time.sleep(0.01)
                continue
            frame_copy = outputFrame.copy()

        ret, buffer = cv2.imencode('.jpg', frame_copy)
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        time.sleep(0.04)

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    # Start the capture loop in a separate thread
    # But wait! cv2.imshow must run in the MAIN thread on Mac usually.
    # So we run Flask in a thread, and the Camera in the main thread.

    t = threading.Thread(target=lambda: app.run(host='0.0.0.0', port=5001, debug=False, use_reloader=False), daemon=True)
    t.start()

    capture_loop()
