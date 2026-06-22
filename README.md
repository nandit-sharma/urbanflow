# UrbanFlow

AI-based smart traffic light management system using YOLOv8, Streamlit, and ESP32.

UrbanFlow detects vehicles from a camera or video feed, estimates lane-wise traffic
density, chooses adaptive green-signal timing, and sends signal commands to an ESP32
traffic-light prototype.

## Features

- YOLOv8 vehicle detection for cars, motorcycles, buses, and trucks
- Lane-wise density scoring with configurable vehicle weights
- Adaptive green-time allocation with minimum and maximum timing limits
- Streamlit dashboard for live monitoring and simulation demos
- Optional USB serial communication with ESP32
- ESP32 Arduino firmware for four-way LED traffic-light control

## Project Structure

```text
urbanflow/
  config.py              Runtime configuration
  density.py             Lane density and signal timing logic
  detector.py            YOLOv8 detector wrapper
  models.py              Shared data models
  serial_link.py         ESP32 serial communication
  signal_controller.py   Signal-cycle state machine
  simulation.py          Demo traffic generator
  video.py               Camera/video helpers
app.py                   Streamlit dashboard
firmware/                ESP32 Arduino sketch
tests/                   Unit tests for core logic
```

## Setup

Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run the dashboard:

```powershell
streamlit run app.py
```

The dashboard starts in simulation mode, so it can be demonstrated without a camera,
YOLO weights, or ESP32 hardware.

## YOLO Mode

For real video detection, choose `YOLO camera/video` in the dashboard. By default the
app uses the `yolov8n.pt` model. The first run may download model weights through
Ultralytics.

Vehicle classes used from COCO:

- car
- motorcycle
- bus
- truck

## ESP32 Serial Protocol

The Python app sends plain-text commands:

```text
SIGNAL,<lane_id>,<green_seconds>
```

Example:

```text
SIGNAL,NORTH,25
```

The ESP32 acknowledges with:

```text
OK,SIGNAL,NORTH,25
```

Upload `firmware/esp32_traffic_controller/esp32_traffic_controller.ino` to the ESP32,
then select the serial port in the dashboard.

## Testing

```powershell
python -m pytest
```

