from urbanflow.config import DEFAULT_LANES, TimingConfig
from urbanflow.density import calculate_lane_stats, choose_next_signal
from urbanflow.models import Detection, VehicleClass


def test_calculate_lane_stats_uses_vehicle_weights():
    detections = [
        Detection(VehicleClass.CAR, 0.9, (0, 0, 10, 10), lane_id="NORTH"),
        Detection(VehicleClass.BUS, 0.9, (0, 0, 10, 10), lane_id="NORTH"),
        Detection(VehicleClass.BIKE, 0.9, (0, 0, 10, 10), lane_id="EAST"),
    ]

    stats = calculate_lane_stats(detections, DEFAULT_LANES)
    north = next(lane for lane in stats if lane.lane_id == "NORTH")
    east = next(lane for lane in stats if lane.lane_id == "EAST")

    assert north.density == 3.5
    assert east.density == 0.5


def test_choose_next_signal_clamps_green_time():
    stats = calculate_lane_stats(
        [Detection(VehicleClass.TRUCK, 0.9, (0, 0, 10, 10), lane_id="WEST") for _ in range(50)],
        DEFAULT_LANES,
    )

    decision = choose_next_signal(
        stats,
        TimingConfig(min_green_seconds=10, max_green_seconds=30, extra_green_pool_seconds=100),
    )

    assert decision.lane_id == "WEST"
    assert decision.green_seconds == 30

