"""Provenance-first data loading and timeline helpers for the Mission 14 demo."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from demo_dashboard.evidence import camera_time, load_upright, replay_f6, sample_at

ROOT = Path(__file__).resolve().parents[1]
EVENTS = ("train_events/event_002", "train_events/event_013")
UPRIGHT = ROOT / "results/upright_inference_v2"
PREDICTIONS = UPRIGHT / "predictions"
INVENTORY_PATH = ROOT / "data/manifests/layer_b_v2_annotation_inventory.json"
AUTH_PATH = ROOT / "data/governance/AUTH-MEDIA-ACCESS.json"
SYNC_PATH = ROOT / "data/manifests/camera_sync_offsets_candidate.yaml"
EVAL_PATH = ROOT / "results/upright_27_event_evaluation/authoritative_27_event_results_table.json"


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def key_for(event_id: str) -> str:
    return event_id.replace("/", "_")


def nearest(rows: list[dict[str, Any]], timestamp: float, key: str = "timestamp_s") -> dict[str, Any] | None:
    """Return the latest evidence row not later than timestamp; never future data."""
    if not rows:
        return None
    # Prediction streams are monotonically ordered by source PTS.
    candidate = None
    for row in rows:
        # Audio is unavailable until its complete window has been observed,
        # including callers left over from the old start_sec-based renderer.
        value = float(row["end_sec"] if "end_sec" in row else row.get(key, 0.0))
        if value > timestamp:
            break
        candidate = row
    return candidate


def transform_bbox(
    bbox: list[float] | tuple[float, float, float, float],
    source_size: tuple[int, int],
    display_size: tuple[int, int],
) -> tuple[int, int, int, int]:
    """Scale an upright prediction box to a display pane without changing coordinates."""
    sx = display_size[0] / source_size[0]
    sy = display_size[1] / source_size[1]
    x1, y1, x2, y2 = bbox
    return (round(x1 * sx), round(y1 * sy), round(x2 * sx), round(y2 * sy))


def _load_sync() -> dict[str, Any]:
    import yaml

    return yaml.safe_load(SYNC_PATH.read_text(encoding="utf-8"))


def _event_row(event_id: str) -> dict[str, Any]:
    rows = _read_json(EVAL_PATH)["events"]
    return next(row for row in rows if row["event_id"] == event_id)


def load_event(event_id: str) -> dict[str, Any]:
    if event_id not in EVENTS:
        raise KeyError(f"unsupported event: {event_id}")
    inventory = _read_json(INVENTORY_PATH)[event_id]
    sync = _load_sync()["events"][event_id]
    evidence = load_upright(event_id, inventory, sync)
    front, back, audio = (evidence["predictions"][stream] for stream in ("front", "back", "audio"))
    summary = _event_row(event_id)
    trace, samples = replay_f6(event_id, evidence, summary)
    cameras = evidence["cameras"]
    master_start = min(c["offset_s"] for c in cameras.values())
    master_end = max(c["offset_s"] + c["duration_s"] for c in cameras.values())
    duration = round(master_end - master_start, 6)
    markers = [
        {"label": "First vision", "time": float(summary["front_first_det_s"]), "kind": "recorded"},
        {"label": "First F6 audio confirmation", "time": next((s["timestamp_s"] for s in samples if s["audio_f6_confirmed"]), None), "kind": "recorded"},
        {"label": "Fusion trigger", "time": summary["f6_fsm_trigger_s"], "kind": "simulated"},
        {"label": "T0", "time": 0.0, "kind": "reference"},
        {"label": "T2", "time": summary["gt_T2_s"], "kind": "reference"},
        {"label": "Warning", "time": summary["f6_fsm_t_warning_s"], "kind": "simulated"},
        {"label": "Closing command", "time": summary["f6_fsm_t_close_cmd_s"], "kind": "simulated"},
        {"label": "Full closure", "time": summary["f6_fsm_t_fully_closed_s"], "kind": "simulated"},
        {"label": "End of event", "time": duration, "kind": "recorded"},
    ]
    return {
        "event_id": event_id,
        "event_key": key_for(event_id),
        "category": inventory["category"],
        "event_type": inventory["event_type"],
        "recording_session": summary["recording_session"],
        "conditions": {"lighting": summary["lighting"], "weather": summary["weather"]},
        "duration_s": duration,
        "master_start_s": master_start,
        "master_end_s": round(master_end, 6),
        "cameras": cameras,
        "samples": samples,
        "camera_availability": {"front": True, "back": True, "physical_side_camera": False},
        "audio_available": True,
        "sync": {
            "verdict": sync["calibration_verdict"],
            "back_offset_s": sync["camera_back"]["offset_s"],
            "uncertainty_s": sync["camera_back"].get("uncertainty_s"),
            "basis": "t_master = t_back + offset_s; source PTS within each stream",
        },
        "source_provenance": {
            "front": inventory["front"]["path"],
            "back": inventory["back"]["path"],
            "front_sha256": inventory["front"]["sha256"],
            "back_sha256": inventory["back"]["sha256"],
        },
        "videos": {
            "combined": f"/media/{key_for(event_id)}.mp4",
            "front": f"/media/{key_for(event_id)}_front.mp4",
            "back": f"/media/{key_for(event_id)}_back.mp4",
        },
        "predictions": {"front": front, "back": back, "audio": audio},
        "fusion": {
            "configuration": "F6 — Full Multimodal (EXPLORATORY_COHORT_SELECTED)",
            "selection_status": "EXPLORATORY_COHORT_SELECTED",
            "checkpoint_status": "FROZEN",
            "rule": "Front L1 OR Back side/rear L1 OR Audio hysteresis (0.75, k=2)",
            "threshold": 0.75,
            "audio_frozen_detection_threshold": 0.37,
            "audio_confirm_windows": 2,
            "vision_threshold": 0.35,
            "vision_confirm_frames": 2,
        },
        "summary": summary,
        "fsm": {
            "trace_condition": trace["condition"],
            "policy": trace["policy"],
            "steps": trace["steps"],
            "final_gate_state": trace["final_gate_state"],
            "final_crossing_state": trace["final_crossing_state"],
            "reopen_completed": trace["reached_gate_opening"],
            "validation": trace["validation"],
            "timing_trace": trace["timing_trace"],
            "engine_kwargs": trace["engine_kwargs"],
            "convention_note": trace["convention_note"],
            "trace_end_s": trace["steps"][-1]["t"],
        },
        "timeline": markers,
        "provenance": {
            "label": "Recorded Original-Media Inference Replay",
            "manifest": "results/upright_inference_v2/UPRIGHT_INFERENCE_MANIFEST.json",
            "orientation": "orthogonal_display_matrix_rotation_v1; verified; applied once in export",
            "timestamp_basis": "source_pts",
            "integrity": evidence["integrity"],
            "trace_source": "upright prediction replay through Mission11 F6 collector/V3 engine/PhysicalGateModel; not legacy unrotated replay",
            "sample_semantics": {
                "audio": "Latest completed window end <= master timestamp; null before first window. audio_detected uses frozen 0.37, audio_f6_confirmed uses engine distinct-window 0.75/k2 counter.",
                "vision": "Detected=fresh collector evidence; front_confirmed=F6 L1 confirmation counter, back_confirmed=deduplicated back side/rear counter. No per-class consecutive-box shortcut.",
                "decisions": "vision_decision=front_confirmed OR back_confirmed; fusion_decision=actual perception-trigger latch; neither implies clearance or authorizes opening.",
                "tail": "Status after trace_end_s holds last simulated state, not a new inference or invented safe reopening.",
                "change_points": "Samples include engine ticks, completed audio ends and camera boundaries. replay_tick_s identifies the causal engine tick; replay_state_held marks a display-only held state.",
                "time": "All sample timestamps are front-reference master seconds; camera source PTS = master - offset + pts_origin_s. Out-of-range cameras have no frame.",
            },
            "qualification": "Exploratory evaluation against researcher-adopted AI-assisted reference annotations.",
        },
    }


def load_catalog() -> dict[str, Any]:
    auth = _read_json(AUTH_PATH)
    return {
        "events": [load_event(event_id) for event_id in EVENTS],
        "authorization": {
            "id": auth["authorization_id"],
            "status": auth["status"],
            "expires_at_utc": auth["expires_at_utc"],
        },
        "models": {
            "vision": "experiments/vision/39f402dfe460/checkpoints/weights/best.pt",
            "audio": "experiments/audio/RUN_20261008_AUDIO_V3_ESC50/checkpoints/best.pt",
        },
        "research_goal": "Detect approaching and passing trains using two camera viewpoints, a train-horn classifier and multimodal fusion to support railway level-crossing automation research.",
        "performance": {
            "scope": "Mission 11 upright 27-event evaluation; event-level results only",
            "f6_upright_train_tp": "23/23",
            "f6_upright_no_train_fp": "1/3",
            "f6_upright_f1": "97.9%",
            "warning": "Do not treat post-hoc F10/F11 scores as independently validated accuracy; image-level mAP is not mixed with event-level metrics.",
        },
    }
