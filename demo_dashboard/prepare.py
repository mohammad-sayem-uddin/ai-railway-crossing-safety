"""Authorized, private, upright browser derivatives (never the individual exports).

``prepare_media()`` is the launcher entry point. Returned values are /media URLs,
keyed by event id and camera. Video PTS intervals are retained, not resampled;
the first native PTS is recorded so source_pts = browser_time + pts_origin_s.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from .core import EVENTS, ROOT, PREDICTIONS, INVENTORY_PATH, key_for

sys.path.insert(0, str(ROOT / "src"))
from railway_detection.safety.media_guard import require_media_authorization, require_unprotected_output

EXPORT_DIR = ROOT / "demo_dashboard/exports"
VERSION = "mission14.1-browser-v3"


def authorize(source: Path, event_id: str, operation: str = "READ_RAW_MEDIA") -> None:
    """Re-read the real authorization at every original/cached-media boundary."""
    require_media_authorization(source, operation, event_id=event_id, declared_media=True)


def run_media(command: list[str], sources: list[tuple[Path, str]], *, operation: str = "READ_RAW_MEDIA") -> bytes:
    """Guard each original opener, and recheck during and after a long subprocess.

    Cached derivatives inherit the checks of their original lineage: the current
    authorization scopes raw paths, not exports, so never fabricate broader scope.
    """
    for source, event_id in sources:
        authorize(source, event_id, operation)
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        while True:
            try:
                stdout, stderr = process.communicate(timeout=2)
                break
            except subprocess.TimeoutExpired:
                for source, event_id in sources:
                    authorize(source, event_id, operation)
        for source, event_id in sources:
            authorize(source, event_id, operation)
        if process.returncode:
            raise RuntimeError(stderr.decode(errors="replace")[-6000:])
        return stdout
    except BaseException:
        process.kill()
        process.communicate()
        raise


def probe(path: Path, sources: list[tuple[Path, str]], *, frames: bool = False) -> dict[str, Any]:
    command = [shutil.which("ffprobe") or "ffprobe", "-v", "error", "-of", "json"]
    command += (["-select_streams", "v:0", "-show_frames", "-show_entries",
                 "frame=best_effort_timestamp_time,pkt_duration_time"] if frames else ["-show_streams", "-show_format"])
    command.append(str(path))
    return json.loads(run_media(command, sources, operation="MEDIA_PROBE"))


def _hash_source(path: Path, event_id: str) -> str:
    authorize(path, event_id, "HASH_RAW_MEDIA")
    digest = hashlib.sha256()
    checked = time.monotonic()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
            if time.monotonic() - checked > 2:
                authorize(path, event_id, "HASH_RAW_MEDIA")
                checked = time.monotonic()
    authorize(path, event_id, "HASH_RAW_MEDIA")
    return digest.hexdigest()


def _first_frame(path: Path, event_id: str) -> dict[str, Any]:
    import av

    authorize(path, event_id)
    with av.open(str(path)) as container:
        stream = container.streams.video[0]
        frame = next(container.decode(stream))
        result = {"pts_origin_s": float(frame.pts * frame.time_base),
                  "source_time_base": str(frame.time_base), "source_first_pts": frame.pts,
                  "rotation_deg": int(frame.rotation or 0), "coded_size": [frame.width, frame.height]}
    authorize(path, event_id)
    return result


def _prepare_camera(event_id: str, camera: str, *, force: bool) -> dict[str, Any]:
    inventory = json.loads(INVENTORY_PATH.read_text())[event_id][camera]
    manifest_path = PREDICTIONS / f"{key_for(event_id)}_event_manifest.json"
    manifest = json.loads(manifest_path.read_text())
    orientation = manifest[f"{camera}_orientation"]
    if not orientation["orientation_verified"] or orientation["input_image_sizes_observed"] != [[1080, 1920]]:
        raise ValueError("Mission 11 upright dimensions/orientation were not verified")
    source = ROOT / inventory["path"]
    sources = [(source, event_id)]
    authorize(source, event_id)
    source_hash = _hash_source(source, event_id)
    if source_hash != inventory["sha256"] or source_hash != manifest["source_media"][f"{camera}_sha256"]:
        raise ValueError(f"Source hash mismatch: {event_id}/{camera}")
    metadata = _first_frame(source, event_id)
    rotation = metadata["rotation_deg"]
    if rotation != orientation["expected_quicktime_rotation_deg"]:
        raise ValueError("Decoder rotation disagrees with authoritative inference manifest")
    coded = metadata["coded_size"]
    upright = coded[::-1] if rotation % 180 else coded
    if upright != [1080, 1920]:
        raise ValueError(f"Unexpected upright source size: {upright}")
    output = EXPORT_DIR / f"{key_for(event_id)}_{camera}.mp4"
    sidecar = output.with_suffix(".provenance.json")
    binding = {"version": VERSION, "source_sha256": source_hash, "audio": camera == "front",
               "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
               "size": [360, 640], **metadata}
    cached = None
    if output.exists() and sidecar.exists() and not force:
        cached = json.loads(sidecar.read_text())
        if cached.get("binding") == binding:
            authorize(source, event_id)
            return cached
        previous = {k: v for k, v in cached.get("binding", {}).items() if k not in {"version", "audio"}}
        expected = {k: v for k, v in binding.items() if k not in {"version", "audio"}}
        if camera == "back" and previous == expected and not any(s["codec_type"] == "audio" for s in cached["probe"]["streams"]):
            cached["binding"] = binding
            sidecar.write_text(json.dumps(cached, indent=2) + "\n")
            return cached
    require_unprotected_output(output)
    tmp = output.with_suffix(".preparing.mp4")
    filters = {0: [], 90: ["transpose=cclock"], 180: ["hflip", "vflip"], 270: ["transpose=clock"]}[rotation % 360]
    filters += ["scale=360:640:flags=lanczos", "setsar=1", "setpts=PTS-STARTPTS"]
    command = [shutil.which("ffmpeg") or "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
               "-noautorotate", "-i", str(source), "-map", "0:v:0", "-vf", ",".join(filters),
               "-fps_mode", "passthrough", "-enc_time_base", "1:60000", "-video_track_timescale", "60000",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
               "-metadata:s:v:0", "rotate=0", "-movflags", "+faststart", str(tmp)]
    if camera == "front":
        command[-1:-1] = ["-map", "0:a:0", "-c:a", "copy"]
        # Upgrade an already verified silent derivative by stream-copy muxing;
        # no additional video generation and no timestamp/cadence change.
        previous_binding = dict(cached.get("binding", {})) if cached else {}
        previous_binding.pop("version", None)
        previous_binding.pop("audio", None)
        expected_binding = {k: v for k, v in binding.items() if k not in {"version", "audio"}}
        if previous_binding == expected_binding and metadata["pts_origin_s"] == 0:
            command = [shutil.which("ffmpeg") or "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                       "-i", str(output), "-noautorotate", "-i", str(source), "-map", "0:v:0", "-map", "1:a:0",
                       "-c", "copy", "-movflags", "+faststart", str(tmp)]
    else:
        command[-1:-1] = ["-an"]
    try:
        run_media(command, sources)
        info = probe(tmp, sources)
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        if [video["width"], video["height"]] != [360, 640] or any(s.get("rotation", 0) for s in video.get("side_data_list", [])):
            raise ValueError("Derivative orientation or aspect ratio is incorrect")
        if len([s for s in info["streams"] if s["codec_type"] == "audio"]) != int(camera == "front"):
            raise ValueError("Front derivative must have original audio; back must be silent")
        native_pts = [float(f["best_effort_timestamp_time"]) for f in probe(source, sources, frames=True)["frames"]]
        encoded_pts = [float(f["best_effort_timestamp_time"]) for f in probe(tmp, sources, frames=True)["frames"]]
        errors = [abs((a - native_pts[0]) - b) for a, b in zip(native_pts, encoded_pts)]
        if len(native_pts) != len(encoded_pts) or max(errors) > 0.000025:
            raise ValueError("Derivative changed source frame count or PTS intervals")
        result = {"binding": binding, "event_id": event_id, "camera": camera,
                  "source_path": str(source.relative_to(ROOT)), "output_path": str(output.relative_to(ROOT)),
                  "url": f"/media/{output.name}", "pts_origin_s": metadata["pts_origin_s"],
                  "duration_s": float(video["duration"]), "frame_count": len(encoded_pts),
                  "max_pts_error_s": max(errors), "orientation": "-noautorotate; explicit display rotation exactly once",
                  "upright_source_size": upright, "probe": info, "command": command,
                  "authorization_id": json.loads((ROOT / "data/governance/AUTH-MEDIA-ACCESS.json").read_text())["authorization_id"]}
        authorize(source, event_id)
        tmp.replace(output)
        sidecar.write_text(json.dumps(result, indent=2) + "\n")
        return result
    finally:
        tmp.unlink(missing_ok=True)


def prepare_media(*, force: bool = False) -> dict[str, dict[str, str]]:
    """Prepare four browser MP4s; return {event_id: {camera: '/media/name'}}."""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    return {event_id: {camera: _prepare_camera(event_id, camera, force=force)["url"]
                       for camera in ("front", "back")} for event_id in EVENTS}


if __name__ == "__main__":
    print(json.dumps(prepare_media(force="--force" in sys.argv), indent=2))