"""Private 2x2 Mission 14.1 replay: four real sources and causal Mission 11 state.

Run ``python -m demo_dashboard.combined_export`` after the evidence interface is
available. Does not call or replace the historical individual-event renderer.
"""
from __future__ import annotations

import bisect
import hashlib
import json
import math
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .core import EVENTS, ROOT, load_event, sample_at
from .prepare import EXPORT_DIR, authorize, prepare_media, probe, run_media

WIDTH, HEIGHT, FPS = 1280, 1200, 30
TTL = 0.25
COLORS = {"front": "#30dcff", "side": "#ffcf58", "rear": "#eb89ff", "other": "#a8bbc9"}
VERSION = "mission14.1-combined-v1"


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in ([f"/System/Library/Fonts/Supplemental/Arial{' Bold' if bold else ''}.ttf",
                  f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf"]):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


FONTS = {size: _font(size, size >= 20) for size in (14, 16, 18, 20, 22, 26)}


def _latest(rows: list[dict[str, Any]], t: float, key: str = "timestamp_s") -> dict[str, Any] | None:
    index = bisect.bisect_right([float(row[key]) for row in rows], t + 1e-9) - 1
    return rows[index] if index >= 0 else None


class CameraFrames:
    """Monotonic derivative decoder; source PTS reconstructed using stored anchor."""
    def __init__(self, event: dict[str, Any], camera: str):
        import av

        self.event, self.camera = event, camera
        self.meta = event["cameras"][camera]
        self.source = ROOT / self.meta["source_path"]
        derivative = EXPORT_DIR / f"{event['event_key']}_{camera}.mp4"
        self.provenance = json.loads(derivative.with_suffix(".provenance.json").read_text())
        self.origin = float(self.provenance["pts_origin_s"])
        authorize(self.source, event["event_id"])
        self.container = av.open(str(derivative))
        self.frames = iter(self.container.decode(video=0))
        self.current = None
        self.next = next(self.frames, None)

    def at(self, master: float) -> tuple[str, Image.Image | None, float]:
        # Offset acts on elapsed source time; restore the native PTS anchor.
        local = master - float(self.meta["offset_s"])
        source_pts = local + self.origin
        if local < -1e-9:
            return "WAITING", None, source_pts
        if local >= float(self.meta["duration_s"]) - 1e-9:
            return "ENDED", None, source_pts
        while self.next is not None and float(self.next.pts * self.next.time_base) <= local + 1e-9:
            self.current = self.next
            self.next = next(self.frames, None)
        if self.current is None:
            return "WAITING", None, source_pts
        return "PLAYING", self.current.to_image(), source_pts

    def close(self) -> None:
        self.container.close()


def _text(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, size: int = 18, color: str = "#edf5ff") -> None:
    draw.text(xy, text, fill=color, font=FONTS[size])


def _pane(canvas: Image.Image, event: dict[str, Any], decoder: CameraFrames, x: int, y: int, t: float) -> None:
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((x + 4, y, x + 635, y + 451), fill="#101e2c", outline="#304558", width=1)
    camera = decoder.camera
    state, image, source_pts = decoder.at(t)
    _text(draw, (x + 15, y + 6), f"{event['event_key'].split('_')[-1]} / {camera.upper()}  |  {state}", 20)
    _text(draw, (x + 15, y + 64), "SOURCE PTS", 16, "#95b5ce")
    _text(draw, (x + 15, y + 86), f"{source_pts:07.3f}s", 20)
    _text(draw, (x + 15, y + 124), "OFFSET", 16, "#95b5ce")
    _text(draw, (x + 15, y + 146), f"{float(decoder.meta['offset_s']):+.3f}s", 20)
    _text(draw, (x + 15, y + 191), "1080 x 1920", 16)
    _text(draw, (x + 15, y + 213), "UPRIGHT", 16)
    _text(draw, (x + 15, y + 244), "Native PTS", 16, "#95b5ce")
    _text(draw, (x + 15, y + 266), "no stretch", 16, "#95b5ce")
    image_x, image_y, image_w, image_h = x + 200, y + 27, 234, 416
    if image is None:
        draw.rectangle((image_x, image_y, image_x + image_w, image_y + image_h), fill="#050b12")
        _text(draw, (image_x + 50, image_y + 174), state, 22, "#91a8bd")
        _text(draw, (x + 452, y + 70), "No active", 16, "#91a8bd")
        _text(draw, (x + 452, y + 94), "camera frame", 16, "#91a8bd")
        return
    # The derivative is 9:16 and target is exactly 9:16 (234:416).
    canvas.paste(image.resize((image_w, image_h), Image.Resampling.LANCZOS), (image_x, image_y))
    row = _latest(event["predictions"][camera], source_pts)
    fresh = row is not None and 0 <= source_pts - float(row["timestamp_s"]) <= TTL + 1e-9
    detections = row.get("detections", []) if fresh else []
    _text(draw, (x + 450, y + 51), "PREDICTION PTS", 14, "#95b5ce")
    _text(draw, (x + 450, y + 75), f"{float(row['timestamp_s']):.3f}s" if fresh else "none / expired", 18)
    _text(draw, (x + 450, y + 107), "TTL <= 0.25s", 14, "#95b5ce")
    _text(draw, (x + 450, y + 132), f"{len(detections)} actual boxes", 16)
    for index, detection in enumerate(detections):
        label = str(detection["label"])
        color = COLORS.get(label, "#ffffff")
        box = detection["bbox_xyxy"]
        coords = (image_x + box[0] * image_w / 1080, image_y + box[1] * image_h / 1920,
                  image_x + box[2] * image_w / 1080, image_y + box[3] * image_h / 1920)
        draw.rectangle(coords, outline=color, width=2)
        label_text = f"TRAIN {label.upper()} {float(detection['confidence']):.2f}"
        _text(draw, (int(coords[0]) + 2, max(image_y, int(coords[1]) - 18)), label_text, 14, color)
        if index < 6:
            _text(draw, (x + 450, y + 175 + index * 26), label_text, 16, color)


def _status(canvas: Image.Image, event: dict[str, Any], t: float, y: int) -> dict[str, Any]:
    sample = sample_at(event, min(t, float(event["duration_s"]))) or {}
    draw = ImageDraw.Draw(canvas)
    ended = t >= float(event["duration_s"])
    draw.rectangle((4, y, WIDTH - 5, y + 66), fill="#162b3b")
    horn = sample.get("horn_probability")
    horn_text = "unavailable" if horn is None else f"{float(horn):.3f}"
    _text(draw, (16, y + 3), f"{event['event_id']}  {'ENDED / terminal state' if ended else 'CAUSAL F6 / FSM'}", 20)
    _text(draw, (575, y + 5), f"Gate: {sample.get('gate_state', 'WAITING')}   Crossing: {sample.get('crossing_state', 'WAITING')}", 18)
    decision = "TRAIN" if sample.get("fusion_decision") else "NO TRIGGER"
    _text(draw, (16, y + 27), f"F6: {decision} | Horn: {horn_text} | Audio detected (.37): {sample.get('audio_detected', False)} | F6 audio (.75,k2): {sample.get('audio_f6_confirmed', False)}", 14)
    _text(draw, (16, y + 47), f"Front detected/confirmed: {sample.get('front_detected', False)}/{sample.get('front_confirmed', False)} | Back: {sample.get('back_detected', False)}/{sample.get('back_confirmed', False)} | engine tick {float(sample.get('replay_tick_s', 0)):.3f}s | rule {str(sample.get('rule_id', '-'))[:65]}", 14)
    return sample


def render_combined(*, force: bool = False) -> Path:
    """Render full union, with only Event013 front original audio (then silence)."""
    prepare_media()
    events = [load_event(event_id) for event_id in EVENTS]
    if any(not event.get("samples") or not event.get("cameras") for event in events):
        raise RuntimeError("Enriched causal core.samples and core.cameras required")
    duration = max(float(event["duration_s"]) for event in events)
    output = EXPORT_DIR / "two_event_synchronized_research_demo.mp4"
    sidecar = output.with_suffix(".provenance.json")
    sources = [(ROOT / event["cameras"][camera]["source_path"], event["event_id"])
               for event in events for camera in ("front", "back")]
    binding = {"version": VERSION, "duration_s": duration, "fps": FPS,
               "evidence_sha256": hashlib.sha256(json.dumps(events, sort_keys=True).encode()).hexdigest(),
               "renderer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    if output.exists() and sidecar.exists() and not force and json.loads(sidecar.read_text()).get("binding") == binding:
        for source, event_id in sources:
            authorize(source, event_id)
        return output
    audio_event = events[1]
    audio_source = ROOT / audio_event["cameras"]["front"]["source_path"]
    tmp = output.with_suffix(".rendering.mp4")
    command = [shutil.which("ffmpeg") or "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "pipe:0",
               "-noautorotate", "-i", str(audio_source), "-map", "0:v:0", "-map", "1:a:0",
               "-af", "asetpts=PTS-STARTPTS,apad", "-t", f"{duration:.6f}",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(tmp)]
    decoders: list[CameraFrames] = []
    contact_times = [0.0, 7.0, 20.0, 34.0, 65.0, duration - .05]
    error_log = EXPORT_DIR / "mission14_1_render.stderr.log"
    process = None
    try:
        for event in events:
            decoders.extend(CameraFrames(event, camera) for camera in ("front", "back"))
        with error_log.open("wb") as errors:
            for source, event_id in sources:
                authorize(source, event_id)
            # Original audio opener is guarded immediately before Popen.
            authorize(audio_source, audio_event["event_id"])
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errors)
            checked = time.monotonic()
            for frame_index in range(math.ceil(duration * FPS)):
                t = frame_index / FPS
                if time.monotonic() - checked > 2:
                    for source, event_id in sources:
                        authorize(source, event_id)
                    checked = time.monotonic()
                canvas = Image.new("RGB", (WIDTH, HEIGHT), "#08121f")
                draw = ImageDraw.Draw(canvas)
                _text(draw, (18, 7), "MISSION 14.1 | RECORDED ORIGINAL-MEDIA INFERENCE REPLAY", 26)
                _text(draw, (18, 39), f"Master {t:06.3f} / {duration:.3f}s | 4 original cameras | upright Mission 11 predictions | NOT live inference", 18, "#95b5ce")
                for index, event in enumerate(events):
                    y = 70 + index * 520
                    for camera_index in range(2):
                        _pane(canvas, event, decoders[index * 2 + camera_index], camera_index * 640, y, t)
                    _status(canvas, event, t, y + 452)
                draw = ImageDraw.Draw(canvas)
                _text(draw, (18, 1110), "AUDIO: Event013 FRONT original recording only; other cameras muted; silence after selected audio ends.", 16)
                _text(draw, (18, 1134), "CLEARANCE NOT VERIFIED / NO AUTOMATIC REOPENING", 16, "#ffcf58")
                _text(draw, (18, 1157), "Boxes: latest recorded source-PTS sample only, age <= 0.25s. No synthetic boxes; no frozen ended-camera frame.", 14, "#95b5ce")
                _text(draw, (18, 1178), "RECORDED INFERENCE REPLAY — RESEARCH PROTOTYPE | calibrated t_master = source PTS + signed offset | full union clock", 14, "#95b5ce")
                process.stdin.write(canvas.tobytes())
                if frame_index % (FPS * 10) == 0:
                    print(f"combined {t:.1f}/{duration:.3f}s", flush=True)
            process.stdin.close()
            if process.wait() != 0:
                raise RuntimeError(error_log.read_text()[-6000:])
        for source, event_id in sources:
            authorize(source, event_id)
        info = probe(tmp, sources)
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        audios = [s for s in info["streams"] if s["codec_type"] == "audio"]
        if (video["width"], video["height"]) != (WIDTH, HEIGHT) or len(audios) != 1 or abs(float(info["format"]["duration"]) - duration) > 1 / FPS + .01:
            raise ValueError("Combined export dimensions, audio count, or union duration invalid")
        tmp.replace(output)
        # Verify actual encoded output frames, not merely pre-encode canvases.
        import av
        for source, event_id in sources:
            authorize(source, event_id)
        sheet = Image.new("RGB", (1920, 1200), "#000000")
        with av.open(str(output)) as container:
            stream = container.streams.video[0]
            for i, target in enumerate(contact_times):
                for source, event_id in sources:
                    authorize(source, event_id)
                container.seek(int(target / stream.time_base), stream=stream)
                frame = next(frame for frame in container.decode(stream)
                             if float(frame.pts * frame.time_base) >= target - 1 / FPS)
                sheet.paste(frame.to_image().resize((640, 600)), ((i % 3) * 640, (i // 3) * 600))
        sheet.save(EXPORT_DIR / "mission14_1_contact_sheet.png")
        sidecar.write_text(json.dumps({"binding": binding, "output": str(output.relative_to(ROOT)),
                                     "audio_selected": "train_events/event_013/front; original audio only, padded silence",
                                     "detection_ttl_s": TTL, "clock": "local = master - signed_offset; source_pts = local + pts_origin_s",
                                     "layout": "2x2; event002 top, event013 bottom; front left, back right; 9:16 portrait panes",
                                     "command": command, "probe": info, "contact_times_s": contact_times}, indent=2) + "\n")
        return output
    finally:
        if process is not None and process.poll() is None:
            process.kill()
            process.wait()
        for decoder in decoders:
            decoder.close()
        tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    print(render_combined())