import cv2
import sys

print("OpenCV version:", cv2.__version__)
try:
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Failed to open camera 0")
    else:
        print("Camera 0 opened successfully")
        ret, frame = cap.read()
        if ret:
            print(f"Frame captured: {frame.shape}")
            cv2.imwrite("test_frame.jpg", frame)
        else:
            print("Failed to read frame")
    cap.release()
except Exception as e:
    print(f"Error: {e}")
