import json
from pathlib import Path
from unittest.mock import patch

import pytest

from demo_dashboard.core import EVENTS, ROOT, camera_time, load_event, sample_at
from demo_dashboard.evidence import load_upright


@pytest.fixture(scope="module")
def events():
    return [load_event(event_id) for event_id in EVENTS]


def test_union_camera_coverage_and_signed_offset_direction(events):
    assert [event["duration_s"] for event in events] == [34.3887, 76.515]
    for event in events:
        offset = event["sync"]["back_offset_s"]
        assert camera_time(event, "back", offset - 0.0001) is None
        assert camera_time(event, "back", offset) == 0
        assert camera_time(event, "back", 10) == pytest.approx(10 - offset)
        assert camera_time(event, "back", event["duration_s"]) is None
        assert sample_at(event, event["duration_s"])["back_status"] == "ENDED"
    fake = {"cameras": {"back": {"offset_s": -2, "duration_s": 5, "pts_origin_s": 0}}}
    assert camera_time(fake, "back", -2) == 0
    assert camera_time(fake, "back", 0) == 2
    assert camera_time(fake, "back", 3) is None


def test_audio_never_appears_before_window_end(events):
    for event in events:
        assert sample_at(event, 0.999)["horn_probability"] is None
        assert sample_at(event, 1)["horn_window_end"] == 1
        assert sample_at(event, 1.5)["horn_window_end"] == 1.5
        assert all(row["horn_window_end"] is None or row["horn_window_end"] <= row["timestamp_s"] for row in event["samples"])


def test_replay_matches_actual_mission11_not_legacy_trace(events):
    for event in events:
        assert event["fsm"]["validation"]["status"] == "MATCHED_MISSION11"
        assert len(event["fsm"]["validation"]["checks"]) == 8
        assert all(check["matched"] for check in event["fsm"]["validation"]["checks"].values())
        assert event["fsm"]["reopen_completed"] is False
        assert event["fsm"]["final_gate_state"] == "CLOSED"
        assert event["fusion"]["selection_status"] == "EXPLORATORY_COHORT_SELECTED"
        assert event["fusion"]["checkpoint_status"] == "FROZEN"
    original = Path.read_text

    def no_legacy(path, *args, **kwargs):
        assert "exploratory_execution/replays/traces" not in str(path)
        return original(path, *args, **kwargs)

    with patch.object(Path, "read_text", no_legacy):
        assert load_event(EVENTS[0])["fsm"]["validation"]["status"] == "MATCHED_MISSION11"


def test_upright_payload_hash_tampering_fails_closed():
    inventory = json.loads((ROOT / "data/manifests/layer_b_v2_annotation_inventory.json").read_text())[EVENTS[0]]
    import yaml
    sync = yaml.safe_load((ROOT / "data/manifests/camera_sync_offsets_candidate.yaml").read_text())["events"][EVENTS[0]]
    original = Path.read_bytes

    def changed(path):
        payload = original(path)
        return payload + b" " if path.name == "train_events_event_002_front.jsonl" else payload

    with patch.object(Path, "read_bytes", changed), pytest.raises(ValueError, match="(?i)(sha|hash|integrity)"):
        load_upright(EVENTS[0], inventory, sync)