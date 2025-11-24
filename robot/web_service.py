from flask import Flask, Response
from flask_cors import CORS
import time
import os

app = Flask(__name__)
CORS(app) # Enable CORS for all routes

def get_frame():
    while True:
        if os.path.exists("current_frame.jpg"):
            try:
                with open("current_frame.jpg", "rb") as f:
                    frame_data = f.read()

                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_data + b'\r\n')
            except Exception:
                pass # Ignore read errors, just try next loop

        time.sleep(0.05)

@app.route('/video_feed')
def video_feed():
    return Response(get_frame(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    # use_reloader=False prevents double execution
    app.run(host='0.0.0.0', port=5001, debug=False, use_reloader=False)
