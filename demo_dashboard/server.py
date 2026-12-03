"""Localhost-only server for the Mission 14 recorded replay dashboard."""

from __future__ import annotations

import json
import mimetypes
import sys
from functools import lru_cache
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .core import EVENTS, ROOT, load_catalog

sys.path.insert(0, str(ROOT / "src"))
from railway_detection.safety.media_guard import require_media_authorization  # noqa: E402

WEB = Path(__file__).resolve().parent / "web"
EXPORTS = Path(__file__).resolve().parent / "exports"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:
        return

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; media-src 'self'; object-src 'none'; frame-ancestors 'none'")
        super().end_headers()

    def _authorize(self, event_ids: tuple[str, ...] = EVENTS) -> None:
        for event_id in event_ids:
            for camera in ("front", "back"):
                source = ROOT / "data/raw/layer_b/v2" / event_id / f"camera_{camera}.mov"
                require_media_authorization(source, "READ_RAW_MEDIA", event_id=event_id, declared_media=True)

    def _json(self, payload: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        host = self.headers.get("Host", "").split(":")[0]
        if host not in {"127.0.0.1", "localhost"}:
            self.send_error(HTTPStatus.FORBIDDEN)
            return
        path = urlparse(self.path).path
        if path == "/api/health":
            self._json({"status": "ok", "dashboard": "mission14"})
            return
        if path == "/api/events":
            try:
                self._authorize()
                self._json(catalog())
            except Exception as exc:
                self._json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)
            return
        if path.startswith("/media/"):
            name = path.removeprefix("/media/")
            allowed = {f"{event.replace('/', '_')}{suffix}.mp4" for event in EVENTS for suffix in ("", "_front", "_back")}
            allowed.add("two_event_synchronized_research_demo.mp4")
            if name not in allowed:
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            file_path = (EXPORTS / name).resolve()
            if file_path.parent != EXPORTS.resolve() or not file_path.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "Export not generated yet")
                return
            try:
                self._authorize()
            except Exception:
                self.send_error(HTTPStatus.FORBIDDEN, "Media authorization is no longer valid")
                return
            self._serve(file_path)
            return
        # Original MOV recordings are intentionally not browser-routable. The
        # private renderer reads them under authorization and emits allowlisted
        # H.264 derivatives for playback.
        asset = "index.html" if path in {"", "/"} else path.removeprefix("/")
        file_path = (WEB / asset).resolve()
        if WEB not in file_path.parents or not file_path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        self._serve(file_path)

    def _serve(self, path: Path) -> None:
        size = path.stat().st_size
        start, end = 0, size - 1
        requested = self.headers.get("Range", "")
        if requested.startswith("bytes="):
            try:
                left, right = requested.removeprefix("bytes=").split(",", 1)[0].split("-", 1)
                if left:
                    start = int(left)
                    end = int(right) if right else end
                else:
                    start = max(0, size - int(right))
                if start < 0 or start > end or end >= size:
                    raise ValueError
            except (ValueError, TypeError):
                self.send_error(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                return
        length = end - start + 1
        self.send_response(HTTPStatus.PARTIAL_CONTENT if requested.startswith("bytes=") else HTTPStatus.OK)
        self.send_header("Content-Type", mimetypes.guess_type(str(path))[0] or "application/octet-stream")
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        if requested.startswith("bytes="):
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with path.open("rb") as stream:
            stream.seek(start)
            remaining = length
            while remaining:
                chunk = stream.read(min(1024 * 1024, remaining))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    break
                remaining -= len(chunk)


@lru_cache(maxsize=1)
def catalog() -> dict:
    return load_catalog()


def run(host: str = "127.0.0.1", port: int = 8514) -> None:
    if host not in {"127.0.0.1", "localhost"}:
        raise ValueError("Private demonstration server only permits loopback binding")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Mission 14 dashboard: http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    run()
