import cv2
import time
import sys

def log(msg):
    print(msg)

log("Starting Local Preview Test...")

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    log("Failed 0, trying 1...")
    cap = cv2.VideoCapture(1)

if not cap.isOpened():
    log("CRITICAL: No camera found.")
    sys.exit(1)

log("Camera opened! Opening window... (Press 'q' to quit)")

while True:
    ret, frame = cap.read()
    if not ret:
        log("Failed to read frame")
        break

    cv2.imshow('Local Camera Test', frame)

    # Press 'q' to quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
