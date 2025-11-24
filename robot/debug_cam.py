import cv2
import time
import sys

def log(msg):
    print(msg)
    with open("cam_test.log", "a") as f:
        f.write(f"{time.ctime()}: {msg}\n")

log("Starting Camera Debug Script...")
log(f"OpenCV Version: {cv2.__version__}")

# Try to force AVFoundation on Mac, or keep it auto
# cv2.CAP_AVFOUNDATION is often the backend for Mac
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    log("Failed to open Camera 0. Trying Camera 1...")
    camera = cv2.VideoCapture(1)

if not camera.isOpened():
    log("CRITICAL FAILURE: Could not open any camera.")
    sys.exit(1)

log("Camera opened successfully!")
log("Entering 10-second Keep-Alive Loop. CHECK YOUR WEBCAM LIGHT NOW.")

start_time = time.time()
frames = 0

try:
    while (time.time() - start_time) < 10:
        ret, frame = camera.read()
        if not ret:
            log("Failed to grab frame!")
            time.sleep(0.1)
        else:
            frames += 1
            if frames % 30 == 0:
                log(f"Still running... Frame {frames} captured. Shape: {frame.shape}")

        # specific sleep to emulate 30fps, keeps CPU usage sanity
        time.sleep(0.03)

    log("10 seconds finished. Closing camera.")

except KeyboardInterrupt:
    log("Interrupted by user.")
except Exception as e:
    log(f"Crashed: {e}")
finally:
    camera.release()
    log("Camera released.")
