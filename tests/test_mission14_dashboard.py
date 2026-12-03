from pathlib import Path

from demo_dashboard.core import EVENTS, load_event, nearest, transform_bbox


def test_selected_event_identity_and_provenance() -> None:
    assert EVENTS == ("train_events/event_002", "train_events/event_013")
    for event_id in EVENTS:
        event = load_event(event_id)
        assert event["provenance"]["timestamp_basis"] == "source_pts"
        assert event["provenance"]["orientation"].startswith("orthogonal_display_matrix_rotation_v1")
        assert event["source_provenance"]["front_sha256"]
        assert event["source_provenance"]["back_sha256"]
        assert event["sync"]["verdict"] == "CALIBRATION_SUPPORTED"
        assert event["fsm"]["reopen_completed"] is False


def test_nearest_prediction_and_bbox_transform() -> None:
    rows = [{"timestamp_s": 0.0, "value": 1}, {"timestamp_s": 0.2, "value": 2}]
    assert nearest(rows, 0.19)["value"] == 1
    assert nearest(rows, 0.2)["value"] == 2
    assert transform_bbox([10, 20, 110, 220], (200, 400), (100, 200)) == (5, 10, 55, 110)


def test_event_switch_changes_prediction_streams() -> None:
    first = load_event(EVENTS[0])
    second = load_event(EVENTS[1])
    assert first["event_id"] != second["event_id"]
    assert first["predictions"]["audio"][0]["horn_confidence"] != second["predictions"]["audio"][0]["horn_confidence"]
    assert first["sync"]["back_offset_s"] != second["sync"]["back_offset_s"]


def test_manifest_source_files_and_predictions_exist() -> None:
    for event_id in EVENTS:
        event = load_event(event_id)
        assert (Path(__file__).parents[1] / event["source_provenance"]["front"]).is_file()
        assert event["predictions"]["front"]
        assert event["predictions"]["back"]
        assert event["predictions"]["audio"]