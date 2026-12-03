"""Cached, authorized renderer for two-camera recorded inference replay exports."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Iterator
import sys

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from railway_detection.safety.media_guard import require_media_authorization
from railway_detection.vision.video import apply_display_rotation

from .core import load_event, nearest, transform_bbox

EXPORT_DIR = ROOT / "demo_dashboard" / "exports"

COLORS = {"front": (32, 166, 255), "side": (255, 184, 60), "rear": (215, 90, 240)}


def _frames(path: Path) -> Iterator[tuple[float, np.ndarray]]:
    """Decode upright frames with original PTS and apply the display matrix once."""
    import av

    require_media_authorization(path, "READ_RAW_MEDIA", declared_media=True)
    with av.open(str(path)) as container:
        stream = next(stream for stream in container.streams if stream.type == "video")
        for frame in container.decode(stream):
            timestamp = float(frame.pts * frame.time_base)
            image = frame.to_ndarray(format="bgr24")
            rotation = int(getattr(frame, "rotation", 0) or 0)
            yield timestamp, apply_display_rotation(image, rotation)


def _annotate(image: np.ndarray, row: dict[str, Any] | None, pane_size: tuple[int, int], title: str) -> np.ndarray:
    out = cv2.resize(image, pane_size, interpolation=cv2.INTER_AREA)
    source_size = (image.shape[1], image.shape[0])
    for detection in (row or {}).get("detections", []):
        label = str(detection.get("label", "other"))
        if label not in COLORS:
            continue
        box = transform_bbox(detection["bbox_xyxy"], source_size, pane_size)
        color = COLORS[label]
        cv2.rectangle(out, box[:2], box[2:], color, 3)
        text = f"TRAIN {label.upper()}  {float(detection['confidence']):.2f}"
        cv2.rectangle(out, (box[0], max(0, box[1] - 30)), (min(pane_size[0], box[0] + 260), box[1]), color, -1)
        cv2.putText(out, text, (box[0] + 6, max(20, box[1] - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (10, 18, 26), 2, cv2.LINE_AA)
    cv2.rectangle(out, (0, 0), (pane_size[0] - 1, 42), (12, 22, 34), -1)
    cv2.putText(out, title, (16, 29), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (235, 244, 255), 2, cv2.LINE_AA)
    return out


def render_event(event_id: str, *, force: bool = False) -> Path:
    event = load_event(event_id)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    output = EXPORT_DIR / f"{event['event_key']}.mp4"
    if output.exists() and not force:
        return output
    front_path = ROOT / event["source_provenance"]["front"]
    back_path = ROOT / event["source_provenance"]["back"]
    require_media_authorization(front_path, "READ_RAW_MEDIA", event_id=event_id, declared_media=True)
    require_media_authorization(back_path, "READ_RAW_MEDIA", event_id=event_id, declared_media=True)
    front_iter, back_iter = iter(_frames(front_path)), iter(_frames(back_path))
    front_next, back_next = next(front_iter, None), next(back_iter, None)
    front_current = back_current = None
    width, height, fps = 1280, 360, 30.0
    tmp = Path(tempfile.mkstemp(prefix=f"{event['event_key']}_", suffix=".mp4", dir=EXPORT_DIR)[1])
    writer = cv2.VideoWriter(str(tmp), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height + 92))
    if not writer.isOpened():
        tmp.unlink(missing_ok=True)
        raise RuntimeError("OpenCV could not create the local MP4 export")
    try:
        duration = float(event["duration_s"])
        front_rows = event["predictions"]["front"]
        back_rows = event["predictions"]["back"]
        audio_rows = event["predictions"]["audio"]
        for index in range(int(duration * fps) + 1):
            t = index / fps
            while front_next is not None and front_next[0] <= t:
                front_current, front_next = front_next, next(front_iter, None)
            back_time = t - float(event["sync"]["back_offset_s"])
            while back_next is not None and back_next[0] <= back_time:
                back_current, back_next = back_next, next(back_iter, None)
            # Preserve the master event clock from t=0. Before the calibrated back
            # stream begins, retain a black back pane rather than dropping output
            # frames (which would silently shorten the scientific replay).
            if front_current is None:
                continue
            front_row = nearest(front_rows, t)
            back_row = nearest(back_rows, max(0.0, back_time))
            audio = nearest(audio_rows, t, "start_sec") or {}
            horn = float(audio.get("horn_confidence", 0.0))
            fusion = bool((front_row or {}).get("detections")) or any(d.get("label") in {"side", "rear"} for d in (back_row or {}).get("detections", [])) or horn >= 0.75
            pane_front = _annotate(front_current[1], front_row, (width // 2, height), "FRONT CAMERA · UPRIGHT PTS REPLAY")
            if back_current is None:
                pane_back = np.zeros((height, width // 2, 3), dtype=np.uint8)
                cv2.putText(pane_back, "BACK CAMERA · WAITING FOR CALIBRATED CLOCK", (16, 29), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (130, 170, 188), 2, cv2.LINE_AA)
            else:
                pane_back = _annotate(back_current[1], back_row, (width // 2, height), "BACK CAMERA · UPRIGHT PTS REPLAY")
            canvas = np.zeros((height + 92, width, 3), dtype=np.uint8)
            canvas[:height, :width // 2] = pane_front
            canvas[:height, width // 2:] = pane_back
            cv2.putText(canvas, f"{event_id}   t={t:06.2f}s   HORN={horn:.2f}   F6={'TRAIN' if fusion else 'NO TRAIN'}", (18, height + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (235, 244, 255), 2, cv2.LINE_AA)
            cv2.putText(canvas, "RECORDED ORIGINAL-MEDIA INFERENCE REPLAY · NOT REAL-TIME INFERENCE", (18, height + 65), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (130, 170, 188), 1, cv2.LINE_AA)
            writer.write(canvas)
    finally:
        writer.release()
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        muxed = output.with_suffix(".mux.mp4")
        cmd = [ffmpeg, "-y", "-i", str(tmp), "-i", str(front_path), "-map", "0:v:0", "-map", "1:a:0?", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-t", str(duration), str(muxed)]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        muxed.replace(output)
        tmp.unlink(missing_ok=True)
    else:
        tmp.replace(output)
    return output
