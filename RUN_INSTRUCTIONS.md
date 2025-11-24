# Beacon Buddy Prototype - Setup & Run Guide

This guide explains how to run the "Beacon Buddy" robot vision simulation and the web portal.

## Prerequisites
- Python 3.x
- Node.js & npm
- A Webcam

## Quick Start

### 1. Start the Robot Vision System (Backend)
Open a terminal and run:

```bash
# Install Python dependencies (only needed once)
pip install -r robot/requirements.txt

# Run the Headless Server (Background Mode)
python robot/headless_server.py
```

*Note: This will turn on your webcam light. It runs on port 5001.*

### 2. Start the Web Portal (Frontend)
Open a **second** terminal window and run:

```bash
cd portal

# Install Node dependencies (only needed once)
npm install

# Start the development server
npm run dev
```

*The portal runs on port 3000.*

### 3. Use the System
1. Open your browser to [http://localhost:3000/dashboard/camera](http://localhost:3000/dashboard/camera)
2. Login (if prompted):
   - **Username:** `admin`
   - **Password:** `password123`
3. **Test Features:**
   - **Beacon Tracking:** Hold a bright **GREEN** object in front of the camera. The system should display "TARGET LOCKED" and navigation commands.
   - **Obstacle Avoidance:** Cover the camera lens with your hand. The system should display "OBSTACLE DETECTED! STOP".

## Troubleshooting

- **Webcam light is off:** The Python script stopped. Restart `robot/headless_server.py`.
- **"Connection Refused" on Dashboard:** Ensure the Python script is running. You can check directly at [http://localhost:5001/video_feed](http://localhost:5001/video_feed).
- **Database Error:** If login fails, run `npx prisma migrate deploy` inside the `portal/` folder.
