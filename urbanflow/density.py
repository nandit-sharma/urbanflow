from __future__ import annotations

from collections import Counter

from urbanflow.config import DEFAULT_WEIGHTS, TimingConfig
from urbanflow.models import Detection, Lane, LaneStats, SignalDecision, VehicleClass


def empty_counts() -> dict[VehicleClass, int]:
    return {vehicle_class: 0 for vehicle_class in VehicleClass}


def calculate_lane_stats(
    detections: list[Detection],
    lanes: tuple[Lane, ...],
    weights: dict[VehicleClass, float] | None = None,
) -> list[LaneStats]:
    weights = weights or DEFAULT_WEIGHTS
    lane_counts: dict[str, Counter[VehicleClass]] = {lane.id: Counter() for lane in lanes}

    for detection in detections:
        if detection.lane_id in lane_counts:
            lane_counts[detection.lane_id][detection.vehicle_class] += 1

    stats: list[LaneStats] = []
    for lane in lanes:
        counts = empty_counts()
        counts.update(lane_counts[lane.id])
        density = sum(count * weights[vehicle_class] for vehicle_class, count in counts.items())
        stats.append(LaneStats(lane_id=lane.id, counts=counts, density=round(density, 2)))
    return stats


def choose_next_signal(stats: list[LaneStats], timing: TimingConfig) -> SignalDecision:
    if not stats:
        raise ValueError("At least one lane is required to choose a signal.")

    selected = max(stats, key=lambda lane: (lane.density, lane.total_vehicles, lane.lane_id))
    total_density = sum(lane.density for lane in stats)

    if total_density <= 0:
        green_seconds = timing.min_green_seconds
    else:
        proportional_extra = (selected.density / total_density) * timing.extra_green_pool_seconds
        green_seconds = timing.min_green_seconds + round(proportional_extra)

    green_seconds = max(timing.min_green_seconds, min(timing.max_green_seconds, green_seconds))
    return SignalDecision(
        lane_id=selected.lane_id,
        green_seconds=green_seconds,
        density=selected.density,
    )

