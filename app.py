from __future__ import annotations

import streamlit as st

from urbanflow.config import UrbanFlowConfig
from urbanflow.density import calculate_lane_stats, choose_next_signal
from urbanflow.detector import YoloVehicleDetector
from urbanflow.models import Detection, SignalDecision, VehicleClass
from urbanflow.serial_link import Esp32SerialClient, SerialConfig, build_signal_command
from urbanflow.simulation import generate_simulated_detections
from urbanflow.video import iter_video_frames


st.set_page_config(page_title="UrbanFlow", layout="wide")


def get_config() -> UrbanFlowConfig:
    return UrbanFlowConfig()


def stats_to_rows(stats):
    rows = []
    for lane in stats:
        row = {
            "Lane": lane.lane_id,
            "Total": lane.total_vehicles,
            "Density": lane.density,
        }
        for vehicle_class in VehicleClass:
            row[vehicle_class.value.title()] = lane.counts[vehicle_class]
        rows.append(row)
    return rows


def render_decision(decision: SignalDecision) -> None:
    st.metric("Active green lane", decision.lane_id)
    st.metric("Green duration", f"{decision.green_seconds}s")
    st.metric("Selected density", decision.density)


def send_to_esp32(decision: SignalDecision, port: str) -> str:
    client = Esp32SerialClient(SerialConfig(port=port))
    try:
        return client.send_signal(decision)
    finally:
        client.close()


config = get_config()

st.title("UrbanFlow")
st.caption("AI-based smart traffic light management using YOLOv8 and ESP32")

with st.sidebar:
    st.header("Controls")
    mode = st.radio("Input mode", ["Simulation", "YOLO camera/video"])
    min_green = st.slider("Minimum green time", 5, 30, config.timing.min_green_seconds)
    max_green = st.slider("Maximum green time", 20, 120, config.timing.max_green_seconds)
    confidence = st.slider("YOLO confidence", 0.1, 0.9, config.detection.confidence_threshold, 0.05)
    esp32_enabled = st.checkbox("Send commands to ESP32")
    serial_port = st.text_input("ESP32 serial port", "COM3")

timing = config.timing.__class__(
    min_green_seconds=min_green,
    max_green_seconds=max_green,
    yellow_seconds=config.timing.yellow_seconds,
    all_red_seconds=config.timing.all_red_seconds,
    extra_green_pool_seconds=config.timing.extra_green_pool_seconds,
)

left, right = st.columns([2, 1])

with left:
    st.subheader("Traffic Input")

    if mode == "Simulation":
        seed = st.number_input("Simulation seed", min_value=0, max_value=999999, value=42)
        detections = generate_simulated_detections(config.lanes, seed=int(seed))
        st.info("Simulation mode is active. Change the seed to generate a different traffic pattern.")
    else:
        video_source = st.text_input("Camera index or video path", "0")
        run_once = st.button("Analyze one frame")
        detections: list[Detection] = []

        if run_once:
            source: int | str = int(video_source) if video_source.isdigit() else video_source
            detector = YoloVehicleDetector(
                model_name=config.detection.model_name,
                confidence_threshold=confidence,
            )
            frame = next(iter_video_frames(source))
            detections = detector.detect(frame, config.lanes)
            st.image(frame, channels="BGR", caption="Analyzed frame")
        else:
            st.warning("Click Analyze one frame to run YOLO detection.")

    stats = calculate_lane_stats(detections, config.lanes, config.vehicle_weights)
    decision = choose_next_signal(stats, timing)

    rows = stats_to_rows(stats)
    st.dataframe(rows, use_container_width=True, hide_index=True)
    st.bar_chart(rows, x="Lane", y="Density")

with right:
    st.subheader("Signal Decision")
    render_decision(decision)

    command = build_signal_command(decision).strip()
    st.code(command, language="text")

    if esp32_enabled:
        if st.button("Send to ESP32"):
            try:
                response = send_to_esp32(decision, serial_port)
                st.success(response or "Command sent.")
            except Exception as exc:
                st.error(f"ESP32 communication failed: {exc}")
    else:
        st.caption("ESP32 output is disabled.")

    st.subheader("Signal Cycle Preview")
    st.write(f"Green: {decision.green_seconds}s")
    st.write(f"Yellow: {timing.yellow_seconds}s")
    st.write(f"All red: {timing.all_red_seconds}s")

with st.expander("Detected vehicles"):
    if detections:
        st.dataframe(
            [
                {
                    "Class": detection.vehicle_class.value,
                    "Confidence": round(detection.confidence, 2),
                    "Lane": detection.lane_id,
                    "Box": detection.bbox,
                }
                for detection in detections
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.write("No vehicles detected.")
