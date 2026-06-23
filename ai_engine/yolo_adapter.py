from __future__ import annotations

from pathlib import Path


SUPPORTED_CLASSES = {"car", "motorcycle", "bus", "truck"}


class YoloModeUnavailable(RuntimeError):
    pass


def detect_vehicle_counts(source_path: str | Path, model_name: str = "yolov8n.pt") -> dict[str, int]:
    """Optional YOLOv8 hook.

    The simulation can run without Ultralytics installed. When available, this
    helper samples the uploaded image/video and maps detections into four equal
    horizontal regions: NORTH, EAST, SOUTH, WEST.
    """
    try:
        from ultralytics import YOLO
    except Exception as exc:  # pragma: no cover - depends on optional package
        raise YoloModeUnavailable("Install ultralytics to enable YOLO mode.") from exc

    model = YOLO(model_name)
    results = model.predict(str(source_path), conf=0.35, verbose=False)
    counts = {"NORTH": 0, "EAST": 0, "SOUTH": 0, "WEST": 0}
    lanes = list(counts)

    for result in results[:1]:
        width = getattr(result, "orig_shape", [1, 1])[1] or 1
        names = result.names
        lane_width = max(1, width // 4)
        for box in result.boxes:
            class_name = names[int(box.cls[0])]
            if class_name not in SUPPORTED_CLASSES:
                continue
            x1, _, x2, _ = (int(value) for value in box.xyxy[0].tolist())
            center_x = (x1 + x2) // 2
            lane_id = lanes[min(3, center_x // lane_width)]
            counts[lane_id] += 1
    return counts
