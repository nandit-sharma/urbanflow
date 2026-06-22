from __future__ import annotations

from urbanflow.models import Detection, Lane, VehicleClass


COCO_TO_VEHICLE = {
    "car": VehicleClass.CAR,
    "motorcycle": VehicleClass.BIKE,
    "bus": VehicleClass.BUS,
    "truck": VehicleClass.TRUCK,
}


class YoloVehicleDetector:
    def __init__(self, model_name: str = "yolov8n.pt", confidence_threshold: float = 0.35) -> None:
        from ultralytics import YOLO

        self.model = YOLO(model_name)
        self.confidence_threshold = confidence_threshold

    def detect(self, frame, lanes: tuple[Lane, ...]) -> list[Detection]:
        results = self.model.predict(frame, conf=self.confidence_threshold, verbose=False)
        detections: list[Detection] = []

        for result in results:
            names = result.names
            for box in result.boxes:
                class_name = names[int(box.cls[0])]
                if class_name not in COCO_TO_VEHICLE:
                    continue

                x1, y1, x2, y2 = (int(value) for value in box.xyxy[0].tolist())
                detection = Detection(
                    vehicle_class=COCO_TO_VEHICLE[class_name],
                    confidence=float(box.conf[0]),
                    bbox=(x1, y1, x2, y2),
                )
                detections.append(assign_lane(detection, lanes, frame.shape[1]))
        return detections


def assign_lane(detection: Detection, lanes: tuple[Lane, ...], frame_width: int) -> Detection:
    if not lanes:
        return detection

    center_x, _ = detection.center
    lane_width = max(1, frame_width // len(lanes))
    lane_index = min(len(lanes) - 1, center_x // lane_width)
    lane = lanes[lane_index]
    return Detection(
        vehicle_class=detection.vehicle_class,
        confidence=detection.confidence,
        bbox=detection.bbox,
        lane_id=lane.id,
    )

