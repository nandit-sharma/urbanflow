from __future__ import annotations

from pathlib import Path
from os import getenv
from tempfile import NamedTemporaryFile

from flask import Flask, jsonify, request
from flask_cors import CORS

from ai_engine.yolo_adapter import YoloModeUnavailable, detect_vehicle_counts
from backend.traffic_state import TrafficSystemState


def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app)
    state = TrafficSystemState()

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "IntelliTraffic"})

    @app.get("/api/state")
    def get_state():
        return jsonify(state.snapshot())

    @app.post("/api/vehicles/<lane_id>/add")
    def add_vehicle(lane_id: str):
        amount = int((request.get_json(silent=True) or {}).get("amount", 1))
        state.add_vehicle(lane_id, amount)
        return jsonify(state.snapshot())

    @app.post("/api/vehicles/<lane_id>/remove")
    def remove_vehicle(lane_id: str):
        amount = int((request.get_json(silent=True) or {}).get("amount", 1))
        state.remove_vehicle(lane_id, amount)
        return jsonify(state.snapshot())

    @app.post("/api/emergency/<lane_id>")
    def emergency(lane_id: str):
        state.trigger_emergency(lane_id.upper())
        return jsonify(state.snapshot())

    @app.post("/api/emergency/clear")
    def clear_emergency():
        state.clear_emergency()
        return jsonify(state.snapshot())

    @app.post("/api/mode")
    def set_mode():
        mode = (request.get_json(silent=True) or {}).get("mode", "simulation")
        state.set_mode(mode)
        return jsonify(state.snapshot())

    @app.post("/api/yolo/upload")
    def yolo_upload():
        upload = request.files.get("file")
        if upload is None:
            return jsonify({"error": "Missing upload field named file."}), 400

        suffix = Path(upload.filename or "upload").suffix or ".mp4"
        with NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            upload.save(tmp.name)
            tmp_path = tmp.name

        try:
            counts = detect_vehicle_counts(tmp_path)
        except YoloModeUnavailable as exc:
            return jsonify({"error": str(exc), "fallback": "Simulation mode remains available."}), 503

        state.set_mode("yolo")
        state.update_counts(counts, "YOLO detection updated lane vehicle counts.")
        return jsonify(state.snapshot())

    return app


app = create_app()


if __name__ == "__main__":
    debug = getenv("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=5000, debug=debug, use_reloader=debug)
