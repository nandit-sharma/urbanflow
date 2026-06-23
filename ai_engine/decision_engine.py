from __future__ import annotations

from dataclasses import dataclass
from statistics import mean
from time import time


DEFAULT_LANES = ("NORTH", "EAST", "SOUTH", "WEST")


@dataclass(frozen=True)
class LaneSnapshot:
    lane_id: str
    vehicles: int
    waiting_seconds: float = 0.0
    emergency: bool = False


@dataclass(frozen=True)
class EmergencyOverride:
    lane_id: str
    requested_at: float
    duration_seconds: int = 25


@dataclass(frozen=True)
class LaneDecision:
    lane_id: str
    green_seconds: int
    density_score: float
    category: str
    reason: str
    emergency: bool = False


class TrafficDecisionEngine:
    """Small deterministic AI engine for congestion-aware signal timing."""

    def __init__(
        self,
        min_green_seconds: int = 10,
        max_green_seconds: int = 65,
        emergency_green_seconds: int = 35,
        vehicle_capacity: int = 24,
    ) -> None:
        self.min_green_seconds = min_green_seconds
        self.max_green_seconds = max_green_seconds
        self.emergency_green_seconds = emergency_green_seconds
        self.vehicle_capacity = vehicle_capacity

    def density_score(self, vehicle_count: int) -> float:
        return min(2.0, round(vehicle_count / self.vehicle_capacity, 3))

    def category_for_score(self, score: float) -> str:
        if score >= 1.2:
            return "Critical"
        if score >= 0.75:
            return "High"
        if score >= 0.35:
            return "Medium"
        return "Low"

    def green_time_for_score(self, vehicle_count: int, total_vehicles: int, average_waiting: float) -> int:
        if total_vehicles <= 0 or vehicle_count <= 0:
            return self.min_green_seconds

        load_factor = min(1.5, vehicle_count / self.vehicle_capacity)
        relative_share = min(1.0, vehicle_count / total_vehicles)
        wait_factor = min(0.35, average_waiting / 120)

        weighted_score = (load_factor * 0.55) + (relative_share * 0.3) + (wait_factor * 0.15)
        seconds = self.min_green_seconds + round((self.max_green_seconds - self.min_green_seconds) * min(1.0, weighted_score))
        return max(self.min_green_seconds, min(self.max_green_seconds, seconds))

    def evaluate(
        self,
        lanes: list[LaneSnapshot],
        emergency_override: EmergencyOverride | None = None,
        previous_active_lane: str | None = None,
        prefer_same_lane: bool = True,
    ) -> tuple[LaneDecision, list[dict]]:
        if not lanes:
            raise ValueError("At least one lane is required.")

        lane_metrics = [self._lane_metric(lane) for lane in lanes]
        if emergency_override:
            emergency_lane = next((lane for lane in lane_metrics if lane["lane_id"] == emergency_override.lane_id), None)
            if emergency_lane:
                decision = LaneDecision(
                    lane_id=emergency_override.lane_id,
                    green_seconds=self.emergency_green_seconds,
                    density_score=emergency_lane["density_score"],
                    category=emergency_lane["category"],
                    emergency=True,
                    reason=(
                        f"Emergency priority is active on {emergency_override.lane_id}. "
                        "Normal congestion scoring is temporarily overridden."
                    ),
                )
                return decision, lane_metrics

        total_vehicles = sum(metric["vehicles"] for metric in lane_metrics)
        def lane_sort_key(lane: dict) -> tuple[float, int, float, str]:
            penalty = 0
            if previous_active_lane and lane["lane_id"] == previous_active_lane and not prefer_same_lane:
                penalty = 30
            return (
                lane["priority_score"] - penalty,
                lane["vehicles"],
                lane["waiting_seconds"],
                lane["lane_id"],
            )

        selected = max(lane_metrics, key=lane_sort_key)
        average_wait = mean(metric["waiting_seconds"] for metric in lane_metrics)
        green_seconds = self.green_time_for_score(selected["vehicles"], total_vehicles, average_wait)
        reason = (
            f"{selected['lane_id']} has {selected['vehicles']} vehicles and "
            f"{selected['category'].lower()} density. Green time set to {green_seconds}s "
            "because it currently has the largest queue."
        )
        return (
            LaneDecision(
                lane_id=selected["lane_id"],
                green_seconds=green_seconds,
                density_score=selected["density_score"],
                category=selected["category"],
                reason=reason,
            ),
            lane_metrics,
        )

    def _lane_metric(self, lane: LaneSnapshot) -> dict:
        density_score = min(2.0, lane.vehicles / self.vehicle_capacity)
        category = self.category_for_score(density_score)
        priority_score = lane.vehicles * 100 + min(60, lane.waiting_seconds * 2)
        if lane.emergency:
            priority_score += 250
        return {
            "lane_id": lane.lane_id,
            "vehicles": lane.vehicles,
            "density_score": round(density_score, 3),
            "density_percent": round(min(100, density_score * 100), 1),
            "category": category,
            "waiting_seconds": round(lane.waiting_seconds, 1),
            "priority_score": round(priority_score, 2),
            "emergency": lane.emergency,
        }


def current_timestamp() -> float:
    return time()
