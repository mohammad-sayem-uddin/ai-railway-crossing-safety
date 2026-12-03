"""Read-only, hash-checked upright evidence and Mission 11 F6 engine replay.

This is a presentation adapter, not a replacement fusion implementation. The
collector, decision engine, clock alignment and physical gate runner are the
same ones used by the authoritative upright evaluation producer.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from bisect import bisect_right
from dataclasses import replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
F6_KWARGS = {
    "allow_any_front_camera_label": True,
    "enable_back_side_rear_approach_backup": True,
    "enable_audio_hysteresis_wakeup": True,
}


def causal_row(rows: list[dict[str, Any]], timestamp: float, key: str = "timestamp_s") -> dict[str, Any] | None:
    """Latest completed observation, never the first future observation."""
    if not math.isfinite(timestamp):
        return None
    index = bisect_right([float(row[key]) for row in rows], timestamp) - 1
    return rows[index] if index >= 0 else None


def camera_time(event: dict[str, Any], camera: str, timestamp: float) -> float | None:
    """Master clock -> source PTS, or None outside this camera's half-open span."""
    spec = event["cameras"][camera]
    local = float(timestamp) - float(spec["offset_s"])
    end = round(float(spec["offset_s"]) + float(spec["duration_s"]), 6)
    if not math.isfinite(local) or timestamp < spec["offset_s"] or timestamp >= end:
        return None
    return float(spec["pts_origin_s"]) + local


def camera_status(spec: dict[str, Any], timestamp: float) -> str:
    end = round(spec["offset_s"] + spec["duration_s"], 6)
    return "NOT_STARTED" if timestamp < spec["offset_s"] else "ENDED" if timestamp >= end else "ACTIVE"


def sample_at(event: dict[str, Any], timestamp: float) -> dict[str, Any] | None:
    """Causal tick status with exact media lifetime masking between engine ticks."""
    row = causal_row(event["samples"], timestamp)
    if row is None:
        return None
    out = dict(row)
    audio = causal_row(event["predictions"]["audio"], timestamp, "end_sec")
    out.update({
        "horn_probability": float(audio["horn_confidence"]) if audio else None,
        "horn_window_start": audio["start_sec"] if audio else None,
        "horn_window_end": audio["end_sec"] if audio else None,
        "audio_detected": audio is not None and float(audio["horn_confidence"]) >= 0.37,
    })
    for camera in ("front", "back"):
        out[f"{camera}_status"] = camera_status(event["cameras"][camera], timestamp)
        if out[f"{camera}_status"] != "ACTIVE":
            out[f"{camera}_detected"] = False
    return out


def load_upright(event_id: str, inventory: dict[str, Any], sync: dict[str, Any]) -> dict[str, Any]:
    """Bind the per-event manifest to the authoritative manifest and its hashes.

    Only derived text is opened here. Source media/checkpoint hashes are checked
    for agreement between provenance records, not rehashed without authorization.
    """
    root_manifest_path = ROOT / "results/upright_inference_v2/UPRIGHT_INFERENCE_MANIFEST.json"
    manifest_bytes = root_manifest_path.read_bytes()
    root_manifest = json.loads(manifest_bytes)
    if (root_manifest["execution_status"] != "SUCCESS" or root_manifest["errors"]
            or not root_manifest["apply_display_rotation"] or root_manifest["timestamp_basis"] != "source_pts"):
        raise ValueError("Invalid authoritative upright manifest")
    import yaml
    config_bytes = (ROOT / "configs/frozen_experiment_v1.yaml").read_bytes()
    if hashlib.sha256(config_bytes).hexdigest() != root_manifest["frozen_config_sha256"]:
        raise ValueError("Upright frozen configuration hash mismatch")
    config = yaml.safe_load(config_bytes)
    for model, frozen_name in (("vision", "vision"), ("audio", "audio_v3")):
        frozen = config["checkpoints"][frozen_name]
        if (root_manifest["checkpoints"][f"{model}_path"] != frozen["path"]
                or root_manifest["checkpoints"][f"{model}_sha256"] != frozen["expected_sha256"]):
            raise ValueError(f"Frozen checkpoint provenance disagreement: {model}")
    entry = next(e for e in root_manifest["events"] if e["event_id"] == event_id)
    path = ROOT / "results/upright_inference_v2/predictions" / f"{event_id.replace('/', '_')}_event_manifest.json"
    event_bytes = path.read_bytes()
    if json.loads(event_bytes) != entry:
        raise ValueError(f"Upright event/root manifest disagreement: {event_id}")
    if entry["execution_status"] != "SUCCESS" or entry["errors"] or entry["timestamp_basis"] != "source_pts":
        raise ValueError(f"Invalid upright execution: {event_id}")
    if sync["calibration_verdict"] != "CALIBRATION_SUPPORTED":
        raise ValueError(f"Unsupported dual-camera synchronization: {event_id}")
    predictions: dict[str, Any] = {}
    verified_hashes = {}
    for stream in ("front", "back", "audio", "audio_raw"):
        target = (ROOT / entry[f"{stream}_path"]).resolve()
        if not target.is_relative_to((ROOT / "results/upright_inference_v2/predictions").resolve()):
            raise ValueError(f"Invalid upright prediction path: {target}")
        body = target.read_bytes()
        digest = hashlib.sha256(body).hexdigest()
        if digest != entry[f"{stream}_sha256"]:
            raise ValueError(f"SHA-256 mismatch: {target}")
        verified_hashes[entry[f"{stream}_path"]] = digest
        rows = [json.loads(line) for line in body.decode("utf-8").splitlines() if line.strip()]
        key = "end_sec" if stream == "audio" else "timestamp_s"
        times = [float(row[key]) for row in rows]
        if not times or any(not math.isfinite(t) for t in times) or any(b <= a for a, b in zip(times, times[1:])):
            raise ValueError(f"Nonmonotonic or invalid evidence PTS: {target}")
        predictions[stream] = rows
    cameras = {}
    for camera in ("front", "back"):
        source = entry["source_media"]
        calibration = sync[f"camera_{camera}"]
        if not (source[f"{camera}_path"] == inventory[camera]["path"] == calibration["relative_path"]
                and source[f"{camera}_sha256"] == inventory[camera]["sha256"] == calibration["sha256"]
                and source[f"{camera}_sha256_verified_against_inventory"]):
            raise ValueError(f"Source provenance disagreement: {event_id}/{camera}")
        orientation = entry[f"{camera}_orientation"]
        if not orientation["orientation_verified"] or orientation["image_coordinate_basis"] != ["orthogonal_display_matrix_rotation_v1"]:
            raise ValueError(f"Unverified upright coordinates: {event_id}/{camera}")
        offset, duration = float(calibration["offset_s"]), float(inventory[camera]["meta"]["duration_s"])
        if not math.isfinite(offset) or not math.isfinite(duration) or duration <= 0:
            raise ValueError(f"Invalid camera interval: {event_id}/{camera}")
        rows = predictions[camera]
        if len(rows) != entry[f"{camera}_frames"]:
            raise ValueError(f"Prediction frame count mismatch: {event_id}/{camera}")
        if rows[0]["timestamp_s"] != 0.0 or rows[-1]["timestamp_s"] >= duration:
            raise ValueError(f"Invalid camera PTS span: {event_id}/{camera}")
        for row in rows:
            meta = row["metadata"]
            if (meta.get("timestamp_basis") != "source_pts"
                    or meta.get("image_coordinate_basis") != "orthogonal_display_matrix_rotation_v1"
                    or meta.get("input_image_size") not in orientation["input_image_sizes_observed"]
                    or meta.get("display_rotation_degrees") not in orientation["display_rotation_degrees_observed"]
                    or meta.get("stream_start_pts") != 0):
                raise ValueError(f"Prediction orientation/PTS mismatch: {event_id}/{camera}")
        cameras[camera] = {
            "duration_s": duration, "pts_origin_s": 0.0, "offset_s": offset,
            "source_path": inventory[camera]["path"], "source_sha256": inventory[camera]["sha256"],
            "rotation_deg": orientation["expected_quicktime_rotation_deg"],
            "input_image_size": orientation["input_image_sizes_observed"][0],
        }
    if cameras["front"]["offset_s"] != 0.0:
        raise ValueError("Front camera must be the master clock reference")
    if len(predictions["audio"]) != entry["audio_windows"] or len(predictions["audio_raw"]) != entry["audio_windows"]:
        raise ValueError("Audio window count mismatch")
    for row, raw in zip(predictions["audio"], predictions["audio_raw"]):
        score = float(row["horn_confidence"])
        if not 0 <= score <= 1 or not 0 <= float(row["start_sec"]) < float(row["end_sec"]):
            raise ValueError("Invalid audio window")
        if bool(row["is_horn_detected"]) != (score >= 0.37):
            raise ValueError("Audio frozen threshold mismatch")
        meta = raw["metadata"]
        if (raw["timestamp_s"] != row["end_sec"] or meta["window_start_s"] != row["start_sec"]
                or meta["window_end_s"] != row["end_sec"] or meta["probability"] != score):
            raise ValueError("Raw/descriptive audio disagreement")
    return {
        "manifest": entry, "root_manifest": root_manifest, "predictions": predictions,
        "cameras": cameras,
        "integrity": {"status": "VERIFIED", "source_hash_check": "manifest/inventory/sync agreement; no raw media opened",
                      "root_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                      "event_manifest_sha256": hashlib.sha256(event_bytes).hexdigest(), "prediction_sha256": verified_hashes},
    }


def replay_f6(event_id: str, evidence: dict[str, Any], summary: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Replay exact producer F6, recording counters without changing its decisions."""
    for path in (ROOT / "src", ROOT / "scripts"):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    from exploratory_common import load_verified_context, load_event_evidence_records, serialize_simulation_result
    from run_complete_27_event_multimodal_evaluation import _build_upright_context
    from railway_detection.fusion.collector import MultimodalEvidenceCollector
    from railway_detection.fusion.decision_engine_v3_four_layer import MultimodalDecisionEngineV3FourLayer
    from railway_detection.fusion.rules_v3_four_layer import extract_layer1_front_evidence, extract_layer4_departure_evidence
    from railway_detection.simulation.runner import EventSimulationRunner

    # The producer's context loader checks scope, policies, references and hashes.
    ctx = _build_upright_context(load_verified_context(ROOT), evidence["root_manifest"])
    records, aligner, _ = load_event_evidence_records(ctx, event_id, "DUAL_VISION_AUDIO")
    collector = MultimodalEvidenceCollector(sync_aligner=aligner, window_tolerance_s=0.5,
                                            event_id=event_id, allow_stale_detection_backfill=False)
    collector.add_evidence_batch(records, preserve_arrival_order=False)
    times = [aligner.to_master(r.source_id, r.timestamp_s) if r.source_id in aligner.offsets_s else r.timestamp_s for r in records]
    frames = collector.generate_frames_from_history(min(times), max(times), stride_s=0.2)
    snapshots = []

    class ObservedF6(MultimodalDecisionEngineV3FourLayer):
        def evaluate_frame(self, frame, scenario_run_id="v3_run"):
            decision = super().evaluate_frame(frame, scenario_run_id=scenario_run_id)
            front = extract_layer1_front_evidence(frame, threshold=self.approach_threshold,
                                                  allow_any_front_camera_label=self.allow_any_front_camera_label)
            # Back detection status uses exactly the engine's side/rear qualifying labels.
            back_frame = replace(frame, vision_records=tuple(r for r in frame.vision_records if r.source_id == "camera_2"))
            back = extract_layer4_departure_evidence(back_frame, rear_threshold=self.departure_threshold,
                                                     back_sources=["camera_2"]).back_present
            snapshots.append({
                "front_detected": front.detected, "back_detected": back,
                "front_confirmed": self.consecutive_approach_count >= self.confirm_frames,
                "back_confirmed": self.consecutive_back_side_rear_count >= self.back_backup_confirm_frames,
                "audio_f6_confirmed": self.consecutive_hysteresis_audio_windows >= self.audio_hysteresis_confirm_windows,
                "front_confirmation_count": self.consecutive_approach_count,
                "back_confirmation_count": self.consecutive_back_side_rear_count,
                "audio_f6_window_count": self.consecutive_hysteresis_audio_windows,
                "fusion_decision": self.timing_trace["engine_trigger_s"] is not None,
            })
            return decision

    engine = ObservedF6(**F6_KWARGS)
    result = EventSimulationRunner(decision_engine=engine, config=ctx.frozen_config).run_frames(
        frames, event_id=event_id, scenario_name="FSM_F6_Full_MM_Sync11")
    ref = ctx.references[event_id]
    trace = serialize_simulation_result(result, event_id=event_id, condition="DUAL_VISION_AUDIO",
                                        policy="F6_EXPLORATORY_COHORT_SELECTED", clock_mode="master", ref=ref,
                                        mapped_bounds=ref.boundaries_for_clock("master"), window_tolerance_s=0.5, stride_s=0.2)
    actual = {
        "f6_fsm_trigger_s": engine.timing_trace["engine_trigger_s"],
        "f6_fsm_trigger_rule": engine.engine_trigger_rule,
        "f6_fsm_t_warning_s": next((s.timestamp_s for s in result.steps if s.crossing_state == "WARNING"), None),
        "f6_fsm_t_close_cmd_s": next((s.timestamp_s for s in result.steps if s.gate_state in ("CLOSING", "CLOSED")), None),
        "f6_fsm_t_fully_closed_s": next((s.timestamp_s for s in result.steps if s.gate_angle_deg <= 1e-6), None),
        "f6_fsm_reopen_completed": trace["reached_gate_opening"],
        "f6_fsm_final_state": trace["final_crossing_state"],
        "f6_fsm_final_gate_state": trace["final_gate_state"],
    }
    checks = {}
    for key, value in actual.items():
        if key not in summary:
            raise ValueError(f"Missing stored Mission11 F6 summary field: {key}")
        expected = summary[key]
        matched = math.isclose(value, expected, abs_tol=1e-4) if isinstance(value, float) and isinstance(expected, (float, int)) else value == expected
        checks[key] = {"actual": value, "stored": expected, "matched": matched}
        if not matched:
            raise ValueError(f"Mission11 F6 replay mismatch {event_id}: {key}: {value!r} != {expected!r}")
    trace["validation"] = {"status": "MATCHED_MISSION11", "checks": checks}
    trace["timing_trace"] = dict(engine.timing_trace)
    trace["engine_kwargs"] = dict(F6_KWARGS)
    samples = []
    for step, snapshot in zip(result.steps, snapshots):
        t = round(step.timestamp_s, 6)
        audio = causal_row(evidence["predictions"]["audio"], t, "end_sec")
        score = float(audio["horn_confidence"]) if audio else None
        sample = {"timestamp_s": t, **snapshot,
                  "horn_probability": score, "horn_window_start": audio["start_sec"] if audio else None,
                  "horn_window_end": audio["end_sec"] if audio else None,
                  "audio_detected": score is not None and score >= 0.37,
                  "vision_decision": snapshot["front_confirmed"] or snapshot["back_confirmed"],
                  "gate_state": step.gate_state, "crossing_state": step.crossing_state,
                  "gate_angle_deg": round(step.gate_angle_deg, 4), "rule_id": step.decision.rule_id,
                  "replay_tick_s": t}
        for camera in ("front", "back"):
            sample[f"{camera}_status"] = camera_status(evidence["cameras"][camera], t)
            if sample[f"{camera}_status"] != "ACTIVE":
                sample[f"{camera}_detected"] = False
        samples.append(sample)
    # Presentation change points include completed audio windows and media ends
    # between simulation ticks. Hold the last simulated state at these points;
    # never evaluate an extra engine frame (which would change temporal counters).
    cameras = evidence["cameras"]
    start = min(c["offset_s"] for c in cameras.values())
    end = max(c["offset_s"] + c["duration_s"] for c in cameras.values())
    change_times = {s["timestamp_s"] for s in samples}
    change_times.update(row["end_sec"] for row in evidence["predictions"]["audio"])
    change_times.update(c["offset_s"] for c in cameras.values())
    change_times.update(round(c["offset_s"] + c["duration_s"], 6) for c in cameras.values())
    event = {"samples": samples, "cameras": cameras, "predictions": evidence["predictions"]}
    enriched = []
    for t in sorted(change_times):
        if start <= t <= end:
            sample = sample_at(event, t)
            if sample is not None:
                sample["timestamp_s"] = t
                sample["replay_state_held"] = t != sample["replay_tick_s"]
                enriched.append(sample)
    return trace, enriched