from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from time import time


class VehicleClass(str, Enum):
    BIKE = "bike"
    CAR = "car"
    BUS = "bus"
    TRUCK = "truck"


class SignalPhase(str, Enum):
    RED = "red"
    YELLOW = "yellow"
    GREEN = "green"


@dataclass(frozen=True)
class Lane:
    id: str
    name: str
    polygon: tuple[tuple[int, int], ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class Detection:
    vehicle_class: VehicleClass
    confidence: float
    bbox: tuple[int, int, int, int]
    lane_id: str | None = None

    @property
    def center(self) -> tuple[int, int]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) // 2, (y1 + y2) // 2)


@dataclass(frozen=True)
class LaneStats:
    lane_id: str
    counts: dict[VehicleClass, int]
    density: float

    @property
    def total_vehicles(self) -> int:
        return sum(self.counts.values())


@dataclass(frozen=True)
class SignalDecision:
    lane_id: str
    green_seconds: int
    density: float
    generated_at: float = field(default_factory=time)

