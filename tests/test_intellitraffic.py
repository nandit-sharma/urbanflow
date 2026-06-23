from ai_engine import EmergencyOverride, LaneSnapshot, TrafficDecisionEngine
from backend.app import create_app


def test_decision_engine_prioritizes_emergency_lane():
    engine = TrafficDecisionEngine()
    decision, metrics = engine.evaluate(
        [
            LaneSnapshot("NORTH", 2),
            LaneSnapshot("EAST", 30),
            LaneSnapshot("SOUTH", 4),
            LaneSnapshot("WEST", 3),
        ],
        EmergencyOverride("NORTH", requested_at=0),
    )

    assert decision.lane_id == "NORTH"
    assert decision.emergency is True
    assert any(metric["lane_id"] == "EAST" and metric["category"] == "Critical" for metric in metrics)


def test_decision_engine_selects_lane_with_most_vehicles():
    engine = TrafficDecisionEngine()
    decision, _ = engine.evaluate(
        [
            LaneSnapshot("NORTH", 8, waiting_seconds=900),
            LaneSnapshot("EAST", 12),
            LaneSnapshot("SOUTH", 10),
            LaneSnapshot("WEST", 3),
        ],
    )

    assert decision.lane_id == "EAST"


def test_api_vehicle_change_updates_state():
    app = create_app()
    client = app.test_client()

    before = client.get("/api/state").get_json()
    north_before = next(lane for lane in before["lanes"] if lane["lane_id"] == "NORTH")["vehicles"]

    after = client.post("/api/vehicles/NORTH/add", json={"amount": 3}).get_json()
    north_after = next(lane for lane in after["lanes"] if lane["lane_id"] == "NORTH")["vehicles"]

    assert north_after == north_before + 3
    assert after["decision"]["reason"]


def test_api_emergency_clear_route_is_reachable():
    app = create_app()
    client = app.test_client()

    active = client.post("/api/emergency/WEST").get_json()
    assert active["decision"]["emergency"] is True

    cleared = client.post("/api/emergency/clear").get_json()
    assert cleared["decision"]["emergency"] is False


def test_state_reports_current_decision_lane():
    app = create_app()
    client = app.test_client()

    state = client.get("/api/state").get_json()

    assert state["decision"]["laneId"] == state["activeLane"]


def test_vehicle_changes_recalculate_green_time_from_queue_size():
    app = create_app()
    client = app.test_client()

    smaller = client.post("/api/vehicles/SOUTH/remove", json={"amount": 18}).get_json()
    smaller_time = smaller["decision"]["greenSeconds"]

    larger = client.post("/api/vehicles/SOUTH/add", json={"amount": 40}).get_json()
    larger_time = larger["decision"]["greenSeconds"]

    assert larger["activeLane"] == "SOUTH"
    assert larger_time > smaller_time


def test_completed_green_clears_vehicles_then_next_max_lane_opens():
    from backend.traffic_state import TrafficSystemState

    state = TrafficSystemState()
    state.update_counts({"NORTH": 3, "EAST": 18, "SOUTH": 10, "WEST": 1})
    assert state.signal.active_lane == "EAST"

    state.signal.phase_started_monotonic -= state.signal.phase_duration_seconds + 1
    state.tick()
    state.signal.phase_started_monotonic -= state.signal.phase_duration_seconds + 1
    state.tick()
    state.signal.phase_started_monotonic -= state.signal.phase_duration_seconds + 1
    state.tick()

    assert state.signal.phase == "green"
    assert state.signal.active_lane == "SOUTH"


def test_emergency_clears_after_crossing_then_max_lane_resumes():
    from backend.traffic_state import TrafficSystemState

    state = TrafficSystemState()
    state.update_counts({"NORTH": 4, "EAST": 22, "SOUTH": 8, "WEST": 6})
    state.trigger_emergency("WEST")
    assert state.signal.active_lane == "WEST"

    state.signal.phase_started_monotonic -= state.signal.phase_duration_seconds + 1
    state.tick()
    state.signal.phase_started_monotonic -= state.signal.phase_duration_seconds + 1
    state.tick()
    state.signal.phase_started_monotonic -= state.signal.phase_duration_seconds + 1
    state.tick()

    assert state.emergency_override is None
    assert state.signal.phase == "green"
    assert state.signal.active_lane == "EAST"
