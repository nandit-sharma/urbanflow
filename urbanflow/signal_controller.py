from __future__ import annotations

from dataclasses import dataclass
from time import monotonic

from urbanflow.config import TimingConfig
from urbanflow.models import SignalDecision, SignalPhase


@dataclass
class SignalState:
    active_lane_id: str | None = None
    phase: SignalPhase = SignalPhase.RED
    phase_started_at: float = 0.0
    phase_duration_seconds: int = 0

    @property
    def remaining_seconds(self) -> int:
        elapsed = monotonic() - self.phase_started_at
        return max(0, round(self.phase_duration_seconds - elapsed))


class SignalController:
    def __init__(self, timing: TimingConfig) -> None:
        self.timing = timing
        self.state = SignalState()

    def start_green(self, decision: SignalDecision) -> SignalState:
        self.state = SignalState(
            active_lane_id=decision.lane_id,
            phase=SignalPhase.GREEN,
            phase_started_at=monotonic(),
            phase_duration_seconds=decision.green_seconds,
        )
        return self.state

    def advance_if_needed(self) -> SignalState:
        if self.state.remaining_seconds > 0:
            return self.state

        if self.state.phase == SignalPhase.GREEN:
            self.state = SignalState(
                active_lane_id=self.state.active_lane_id,
                phase=SignalPhase.YELLOW,
                phase_started_at=monotonic(),
                phase_duration_seconds=self.timing.yellow_seconds,
            )
        elif self.state.phase == SignalPhase.YELLOW:
            self.state = SignalState(
                active_lane_id=None,
                phase=SignalPhase.RED,
                phase_started_at=monotonic(),
                phase_duration_seconds=self.timing.all_red_seconds,
            )
        return self.state

