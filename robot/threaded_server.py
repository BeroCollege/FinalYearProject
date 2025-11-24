import cv2
import time
import threading
from flask import Flask, Response
import numpy as np

app = Flask(__name__)

# Configuration
LOWER_COLOR = np.array([40, 40, 40])   # Lower bound of Green
UPPER_COLOR = np.array([80, 255, 255]) # Upper bound of Green
MIN_CONTOUR_AREA = 500

# Shared Frame Buffer
global_frame = None
lock = threading.Lock()

def camera_loop():
    global global_frame

    print("DEBUG: Camera thread started")

    # Try opening camera (AVFoundation usually preferred on Mac)
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("DEBUG: Camera 0 failed, trying 1...")
        cap = cv2.VideoCapture(1)

    if not cap.isOpened():
        print("DEBUG: CRITICAL - No camera found in thread.")
        return

    print("DEBUG: Camera opened successfully in thread.")

    while True:
        success, frame = cap.read()
        if not success:
            print("DEBUG: Failed to read frame in loop.")
            time.sleep(0.1)
            continue

        # Process Frame Here (to save main thread work)
        # 1. BGR -> HSV
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # 2. Mask
        mask = cv2.inRange(hsv, LOWER_COLOR, UPPER_COLOR)
        mask = cv2.erode(mask, None, iterations=2)
        mask = cv2.dilate(mask, None, iterations=2)

        # 3. Contours
        contours, _ = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        height, width = frame.shape[:2]
        center_x, center_y = width // 2, height // 2

        # Crosshair
        cv2.line(frame, (center_x - 20, center_y), (center_x + 20, center_y), (200, 200, 200), 1)
        cv2.line(frame, (center_x, center_y - 20), (center_x, center_y + 20), (200, 200, 200), 1)

        msg = "SCANNING..."
        color = (0, 0, 255)

        if contours:
            c = max(contours, key=cv2.contourArea)
            if cv2.contourArea(c) > MIN_CONTOUR_AREA:
                ((x, y), radius) = cv2.minEnclosingCircle(c)
                M = cv2.moments(c)
                if M["m00"] > 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])

                    cv2.circle(frame, (int(x), int(y)), int(radius), (0, 255, 255), 2)
                    cv2.line(frame, (center_x, center_y), (cx, cy), (0, 255, 0), 2)

                    offset = cx - center_x
                    if offset < -50: msg = "TURN LEFT"
                    elif offset > 50: msg = "TURN RIGHT"
                    else: msg = "FORWARD"
                    color = (0, 255, 0)

        cv2.putText(frame, msg, (10, height - 20), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)

        # Update shared buffer
        with lock:
            global_frame = frame.copy()

        time.sleep(0.01) # prevent CPU spin

def generate_frames():
    global global_frame
    while True:
        with lock:
            if global_frame is None:
                continue
            output = global_frame.copy()

        ret, buffer = cv2.imencode('.jpg', output)
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

        time.sleep(0.03) # 30fps stream

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    # Start camera thread BEFORE Flask
    t = threading.Thread(target=camera_loop, daemon=True)
    t.start()

    print("Starting Flask Server with Threaded Camera...")
    app.run(host='0.0.0.0', port=5001, debug=False, use_reloader=False)
