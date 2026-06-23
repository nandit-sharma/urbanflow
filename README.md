# IntelliTraffic

Modern web-based Smart Traffic Management System for a four-way intersection.
The original UrbanFlow Streamlit demo is still present, and the new IntelliTraffic
stack adds a Flask API, modular Python AI engine, and React + Tailwind command
center UI.

## Features

- Interactive North, South, East, West traffic simulation
- Add/remove vehicles dynamically with instant lane metrics
- Adaptive red/yellow/green signal control
- AI density categories: Low, Medium, High, Critical
- Emergency vehicle priority override per lane
- Timestamped real-time event log
- Analytics dashboard with historical traffic chart and average waiting time
- Optional YOLOv8 upload path for cars, motorcycles, buses, and trucks
- Dark command-center UI with responsive React + Tailwind layout

## Architecture

```mermaid
flowchart LR
  UI["React + Tailwind frontend"] -->|"Polling /api/state"| API["Flask backend"]
  UI -->|"Vehicle, emergency, mode actions"| API
  API --> State["TrafficSystemState"]
  State --> AI["Python AI Decision Engine"]
  API --> YOLO["Optional YOLOv8 adapter"]
  State --> Log["Event log + history"]
```

```mermaid
stateDiagram-v2
  [*] --> Green
  Green --> Yellow: timer expires
  Yellow --> AllRed: clearance
  AllRed --> Green: AI selects next lane
  Green --> Green: emergency override or traffic update
```

## Project Structure

```text
frontend/                React + Tailwind command center
backend/                 Flask API and live traffic state
ai_engine/               Density scoring and signal decision logic
static/                  Static assets placeholder
templates/               Flask template placeholder
data/                    Future persisted history/events
models/                  YOLO weights and model exports
logs/                    Runtime logs placeholder
urbanflow/               Original Streamlit/ESP32 modules
tests/                   Unit tests
```

## API Design

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service health check |
| `GET` | `/api/state` | Current lanes, signals, AI decision, history, and logs |
| `POST` | `/api/vehicles/<lane>/add` | Add vehicles to a lane |
| `POST` | `/api/vehicles/<lane>/remove` | Remove vehicles from a lane |
| `POST` | `/api/emergency/<lane>` | Activate emergency priority |
| `POST` | `/api/emergency/clear` | Resume normal adaptive timing |
| `POST` | `/api/mode` | Switch `simulation` or `yolo` mode |
| `POST` | `/api/yolo/upload` | Optional YOLOv8 upload detection |

## State Management Logic

- Flask owns canonical traffic state in `TrafficSystemState`.
- React polls `/api/state` every second and posts user actions.
- Every traffic mutation triggers `TrafficDecisionEngine.evaluate`.
- Signal phases cycle through green, yellow, and all-red clearance.
- Emergency overrides immediately assign priority green time to the selected lane.
- Event log entries are timestamped in UTC and returned newest-first.

## Setup

Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Install frontend dependencies:

```powershell
cd frontend
npm install
```

Run the Flask backend:

```powershell
python -m backend.app
```

Run the React frontend in another terminal:

```powershell
cd frontend
npm run dev
```

Open `http://localhost:5173`.

## YOLO Mode

Use the YOLO Upload control in the UI. The adapter supports COCO classes `car`,
`motorcycle`, `bus`, and `truck`, then maps detections into four lane regions.
If Ultralytics is not installed, the API returns a clear fallback error and
Simulation Mode remains available.

## Implementation Roadmap

1. Persist event logs and analytics snapshots into `data/`.
2. Replace upload-only YOLO with live webcam frame streaming.
3. Add WebSocket broadcasts using Flask-SocketIO for lower-latency updates.
4. Add lane polygon calibration for camera-specific YOLO mapping.
5. Expose controller settings for min/max green time and capacity thresholds.
6. Package frontend build into Flask static hosting for single-command deploys.

## Legacy Streamlit Demo

The previous Streamlit app remains available:

```powershell
streamlit run app.py
```

## Testing

```powershell
python -m pytest
```
