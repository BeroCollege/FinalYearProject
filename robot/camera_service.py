import cv2
import time
import sys
import os

# Force output flushing
sys.stdout.reconfigure(line_buffering=True)

def log(msg):
    print(msg)
    with open("camera_service.log", "a") as f:
        f.write(f"{time.ctime()}: {msg}\n")

log("Starting Camera Service...")

# 1. Open Camera (Main Thread)
camera = cv2.VideoCapture(0)
if not camera.isOpened():
    log("Failed camera 0, trying 1...")
    camera = cv2.VideoCapture(1)

if not camera.isOpened():
    log("CRITICAL: No camera found.")
    sys.exit(1)

log("Camera initialized. Starting infinite capture loop.")

frame_count = 0
try:
    while True:
        success, frame = camera.read()
        if not success:
            log("Failed to read frame.")
            time.sleep(0.5)
            continue

        # Save frame to disk (atomic write simulation)
        # Writing to a temp file then renaming ensures readers don't get half-written files
        cv2.imwrite("current_frame_tmp.jpg", frame)
        os.replace("current_frame_tmp.jpg", "current_frame.jpg")

        frame_count += 1
        if frame_count % 100 == 0:
            log(f"Alive. Frames captured: {frame_count}")

        time.sleep(0.03) # ~30 FPS

except KeyboardInterrupt:
    log("Stopped by user.")
finally:
    camera.release()
    log("Camera released.")
