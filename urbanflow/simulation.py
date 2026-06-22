from __future__ import annotations

import random

from urbanflow.config import DEFAULT_LANES
from urbanflow.models import Detection, VehicleClass


def generate_simulated_detections(
    lanes=DEFAULT_LANES,
    max_per_lane: int = 12,
    seed: int | None = None,
) -> list[Detection]:
    rng = random.Random(seed)
    detections: list[Detection] = []
    vehicle_classes = list(VehicleClass)

    for lane in lanes:
        count = rng.randint(0, max_per_lane)
        for index in range(count):
            vehicle_class = rng.choices(
                vehicle_classes,
                weights=[0.25, 0.55, 0.1, 0.1],
                k=1,
            )[0]
            x1 = 20 + index * 12
            y1 = 20 + index * 8
            detections.append(
                Detection(
                    vehicle_class=vehicle_class,
                    confidence=round(rng.uniform(0.65, 0.98), 2),
                    bbox=(x1, y1, x1 + 50, y1 + 35),
                    lane_id=lane.id,
                )
            )
    return detections

