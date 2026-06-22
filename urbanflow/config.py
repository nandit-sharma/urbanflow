from __future__ import annotations

from dataclasses import dataclass, field

from urbanflow.models import Lane, VehicleClass


DEFAULT_LANES = (
    Lane("NORTH", "North approach"),
    Lane("EAST", "East approach"),
    Lane("SOUTH", "South approach"),
    Lane("WEST", "West approach"),
)


DEFAULT_WEIGHTS = {
    VehicleClass.BIKE: 0.5,
    VehicleClass.CAR: 1.0,
    VehicleClass.BUS: 2.5,
    VehicleClass.TRUCK: 2.5,
}


@dataclass(frozen=True)
class TimingConfig:
    min_green_seconds: int = 10
    max_green_seconds: int = 60
    yellow_seconds: int = 3
    all_red_seconds: int = 1
    extra_green_pool_seconds: int = 50


@dataclass(frozen=True)
class DetectionConfig:
    model_name: str = "yolov8n.pt"
    confidence_threshold: float = 0.35
    frame_skip: int = 2


@dataclass(frozen=True)
class UrbanFlowConfig:
    lanes: tuple[Lane, ...] = DEFAULT_LANES
    vehicle_weights: dict[VehicleClass, float] = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))
    timing: TimingConfig = field(default_factory=TimingConfig)
    detection: DetectionConfig = field(default_factory=DetectionConfig)

