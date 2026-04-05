# Hand Gesture Volume Controller (Advanced)

Control your Windows system volume by changing the distance between your thumb and index finger in front of your webcam.

## Features

- Webcam capture with OpenCV
- Real-time hand tracking with MediaPipe
- Thumb-index distance mapped to system volume via PyCaw
- On-screen volume bar, distance readout, and FPS counter

## Requirements

- Python 3.9+
- Windows (PyCaw controls Windows audio endpoint APIs)
- Webcam

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

```powershell
python main.py
```

## Controls

- Open your hand toward the camera.
- Move thumb and index finger farther apart to increase volume.
- Bring them closer to decrease volume.
- Press `Q` or `ESC` to quit.

## Notes

- If tracking feels too sensitive, tune `MIN_HAND_DISTANCE`, `MAX_HAND_DISTANCE`, and `SMOOTHING_ALPHA` in `main.py`.
