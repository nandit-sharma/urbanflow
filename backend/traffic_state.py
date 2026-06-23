from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from time import monotonic, time
from uuid import uuid4

from ai_engine import DEFAULT_LANES, EmergencyOverride, LaneDecision, LaneSnapshot, TrafficDecisionEngine


def utc_stamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class LaneState:
    lane_id: str
    vehicles: int = 0
    waiting_seconds: float = 0.0
    emergency: bool = False


@dataclass
class SignalState:
    active_lane: str = "NORTH"
    phase: str = "green"
    remaining_seconds: int = 10
    green_seconds: int = 10
    phase_started_monotonic: float = field(default_factory=monotonic)
    phase_duration_seconds: int = 10
    yellow_seconds: int = 3
    all_red_seconds: int = 1


class TrafficSystemState:
    def __init__(self) -> None:
        self.engine = TrafficDecisionEngine()
        self.lanes = {lane: LaneState(lane_id=lane, vehicles=count) for lane, count in zip(DEFAULT_LANES, [14, 7, 20, 4])}
        self.signal = SignalState()
        self.mode = "simulation"
        self.emergency_override: EmergencyOverride | None = None
        self.history: list[dict] = []
        self.events: list[dict] = []
        self.last_tick = monotonic()
        self.current_decision = LaneDecision(
            lane_id="NORTH",
            green_seconds=10,
            density_score=0,
            category="Low",
            reason="Initial cycle selected North approach.",
        )
        self.log("System initialized in Simulation Mode.")
        self.recalculate("Initial AI timing calculated.")

    def log(self, message: str, event_type: str = "system") -> None:
        self.events.insert(
            0,
            {
                "id": str(uuid4()),
                "timestamp": utc_stamp(),
                "type": event_type,
                "message": message,
            },
        )
        self.events = self.events[:120]

    def tick(self) -> None:
        now = monotonic()
        elapsed = max(0.0, now - self.last_tick)
        self.last_tick = now
        active = self.signal.active_lane if self.signal.phase == "green" else None

        for lane in self.lanes.values():
            if lane.lane_id == active:
                lane.waiting_seconds = max(0.0, lane.waiting_seconds - elapsed * 2)
            elif lane.vehicles > 0:
                lane.waiting_seconds += elapsed

        phase_elapsed = now - self.signal.phase_started_monotonic
        self.signal.remaining_seconds = max(0, round(self.signal.phase_duration_seconds - phase_elapsed))
        if self.signal.remaining_seconds > 0:
            return

        if self.signal.phase == "green":
            self._complete_green_phase()
            self._set_phase(self.signal.active_lane, "yellow", self.signal.yellow_seconds)
            self.log(f"Signal switched to yellow on {self.signal.active_lane}.", "signal")
        elif self.signal.phase == "yellow":
            self._set_phase(self.signal.active_lane, "all_red", self.signal.all_red_seconds)
            self.log("Intersection all-red clearance started.", "signal")
        else:
            self.recalculate(
                "Signal cycle completed; AI selected next green.",
                previous_active_lane=active,
                prefer_same_lane=False,
            )

    def add_vehicle(self, lane_id: str, amount: int = 1) -> None:
        lane = self._lane(lane_id)
        lane.vehicles = min(80, lane.vehicles + amount)
        self.log(f"Traffic increased on {lane_id} lane by {amount}.", "traffic")
        self.recalculate("Green time adjusted after traffic increased.")

    def remove_vehicle(self, lane_id: str, amount: int = 1) -> None:
        lane = self._lane(lane_id)
        lane.vehicles = max(0, lane.vehicles - amount)
        self.log(f"Traffic reduced on {lane_id} lane by {amount}.", "traffic")
        self.recalculate("Green time adjusted after traffic reduced.")

    def trigger_emergency(self, lane_id: str) -> None:
        lane = self._lane(lane_id)
        for item in self.lanes.values():
            item.emergency = False
        lane.emergency = True
        self.emergency_override = EmergencyOverride(lane_id=lane_id, requested_at=time())
        self.log(f"Emergency override activated on {lane_id}.", "emergency")
        self.recalculate("Emergency vehicle receives immediate signal priority.")

    def clear_emergency(self) -> None:
        for lane in self.lanes.values():
            lane.emergency = False
        self.emergency_override = None
        self.log("Emergency override cleared.", "emergency")
        self.recalculate("Normal adaptive timing resumed.")

    def set_mode(self, mode: str) -> None:
        if mode not in {"simulation", "yolo"}:
            raise ValueError("Mode must be simulation or yolo.")
        self.mode = mode
        self.log(f"Switched to {mode.upper()} Mode.", "mode")

    def update_counts(self, counts: dict[str, int], reason: str = "Lane counts updated.") -> None:
        for lane_id, count in counts.items():
            if lane_id in self.lanes:
                self.lanes[lane_id].vehicles = max(0, min(80, int(count)))
        self.log(reason, "traffic")
        self.recalculate("AI recalculated priorities from updated lane counts.")

    def recalculate(
        self,
        reason: str,
        previous_active_lane: str | None = None,
        prefer_same_lane: bool = True,
    ) -> None:
        decision, metrics = self.engine.evaluate(
            self._snapshots(),
            self.emergency_override,
            previous_active_lane=previous_active_lane,
            prefer_same_lane=prefer_same_lane,
        )
        self.current_decision = decision
        self.signal.green_seconds = decision.green_seconds
        self._set_phase(decision.lane_id, "green", decision.green_seconds)
        if decision.emergency:
            self.log(f"Emergency green assigned to {decision.lane_id} for {decision.green_seconds}s.", "decision")
        else:
            self.log(f"{reason} Active lane: {decision.lane_id}, green: {decision.green_seconds}s.", "decision")
        self._record_history(metrics, decision)

    def _complete_green_phase(self) -> None:
        active_lane = self._lane(self.signal.active_lane)
        if self.current_decision.emergency:
            crossed = 1 if active_lane.vehicles > 0 else 0
            active_lane.vehicles = max(0, active_lane.vehicles - crossed)
            active_lane.emergency = False
            self.emergency_override = None
            self.log(
                f"Emergency vehicle crossed on {active_lane.lane_id}; normal priority will resume.",
                "emergency",
            )
            return

        cleared = min(active_lane.vehicles, max(1, round(self.signal.green_seconds / 4)))
        active_lane.vehicles -= cleared
        self.log(f"{cleared} vehicles crossed from {active_lane.lane_id}.", "traffic")

    def snapshot(self) -> dict:
        self.tick()
        _, metrics = self.engine.evaluate(self._snapshots(), self.emergency_override)
        decision = self.current_decision
        signals = {
            lane_id: "red"
            for lane_id in self.lanes
        }
        if self.signal.phase == "green":
            signals[self.signal.active_lane] = "green"
        elif self.signal.phase == "yellow":
            signals[self.signal.active_lane] = "yellow"

        return {
            "mode": self.mode,
            "lanes": metrics,
            "signals": signals,
            "activeLane": self.signal.active_lane,
            "phase": self.signal.phase,
            "remainingSeconds": self.signal.remaining_seconds,
            "greenSeconds": self.signal.green_seconds,
            "decision": {
                "laneId": decision.lane_id,
                "greenSeconds": decision.green_seconds,
                "category": decision.category,
                "reason": decision.reason,
                "emergency": decision.emergency,
            },
            "averageWaitingTime": round(sum(lane.waiting_seconds for lane in self.lanes.values()) / len(self.lanes), 1),
            "history": self.history[-40:],
            "events": self.events[:40],
            "updatedAt": utc_stamp(),
        }

    def _set_phase(self, lane_id: str, phase: str, duration: int) -> None:
        self.signal.active_lane = lane_id
        self.signal.phase = phase
        self.signal.phase_duration_seconds = duration
        self.signal.remaining_seconds = duration
        self.signal.phase_started_monotonic = monotonic()

    def _lane(self, lane_id: str) -> LaneState:
        normalized = lane_id.upper()
        if normalized not in self.lanes:
            raise ValueError(f"Unknown lane: {lane_id}")
        return self.lanes[normalized]

    def _snapshots(self) -> list[LaneSnapshot]:
        return [
            LaneSnapshot(
                lane_id=lane.lane_id,
                vehicles=lane.vehicles,
                waiting_seconds=lane.waiting_seconds,
                emergency=lane.emergency,
            )
            for lane in self.lanes.values()
        ]

    def _record_history(self, metrics: list[dict], decision) -> None:
        self.history.append(
            {
                "timestamp": utc_stamp(),
                "activeLane": decision.lane_id,
                "greenSeconds": decision.green_seconds,
                "totalVehicles": sum(metric["vehicles"] for metric in metrics),
                "averageDensity": round(sum(metric["density_percent"] for metric in metrics) / len(metrics), 1),
                "laneCounts": {metric["lane_id"]: metric["vehicles"] for metric in metrics},
            }
        )
        self.history = self.history[-240:]
