"""Dependency-free HTTP API and static dashboard server."""

from __future__ import annotations

import json
import logging
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
from typing import Any

from . import MODEL_VERSION, __version__
from .engine import simulate
from .validation import InputValidationError

LOGGER = logging.getLogger("nest.server")
MAX_REQUEST_BYTES = 65_536
WEB_ROOT = Path(__file__).resolve().parent.parent / "web"


class NestHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def make_handler(web_root: Path = WEB_ROOT) -> type[BaseHTTPRequestHandler]:
    root = web_root.resolve()

    class RequestHandler(BaseHTTPRequestHandler):
        server_version = "NEST"
        sys_version = ""

        def _headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self'; style-src 'self'; "
                "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
                "base-uri 'none'; frame-ancestors 'none'",
            )

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
            self.send_response(status)
            self._headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_error(self, status: int, message: str) -> None:
            self._send_json(status, {"error": message})

        def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            path = unquote(urlsplit(self.path).path)
            if path == "/api/health":
                self._send_json(200, {"status": "ok", "version": __version__, "model_version": MODEL_VERSION})
                return
            if path == "/api/model-info":
                self._send_json(
                    200,
                    {
                        "name": "National Economic Scenario Simulation Engine",
                        "version": __version__,
                        "model_version": MODEL_VERSION,
                        "max_horizon_years": 20,
                        "simulation_runs": {"min": 100, "max": 5000},
                        "data_policy": "No external data sources; requests are processed in memory.",
                        "analysis_features": ["deterministic projections", "seeded Monte Carlo uncertainty bands", "one-at-a-time policy sensitivity analysis", "debt-stabilizing fiscal balance diagnostic"],
                    },
                )
                return
            if path.startswith("/api/"):
                self._send_error(404, "API endpoint not found.")
                return

            relative = "index.html" if path == "/" else path.lstrip("/")
            candidate = (root / relative).resolve()
            if candidate != root and root not in candidate.parents:
                self._send_error(400, "Invalid file path.")
                return
            if not candidate.is_file():
                self._send_error(404, "Resource not found.")
                return
            try:
                body = candidate.read_bytes()
            except OSError:
                LOGGER.exception("Unable to read static resource")
                self._send_error(500, "Unable to read resource.")
                return
            content_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
            self.send_response(200)
            self._headers()
            self.send_header("Content-Type", f"{content_type}; charset=utf-8" if content_type.startswith("text/") or content_type in {"application/javascript", "application/json"} else content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache" if candidate.name == "index.html" else "public, max-age=300")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            path = urlsplit(self.path).path
            if path != "/api/simulate":
                self._send_error(404, "API endpoint not found.")
                return
            content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if content_type != "application/json":
                self._send_error(415, "Content-Type must be application/json.")
                return
            raw_length = self.headers.get("Content-Length")
            try:
                length = int(raw_length or "-1")
            except ValueError:
                length = -1
            if length < 0:
                self._send_error(411, "A valid Content-Length header is required.")
                return
            if length > MAX_REQUEST_BYTES:
                self._send_error(413, "Request body exceeds the 64 KiB limit.")
                return
            try:
                raw_body = self.rfile.read(length)
                payload = json.loads(raw_body.decode("utf-8"))
                result = simulate(payload)
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_error(400, "Request body must contain valid UTF-8 JSON.")
                return
            except InputValidationError as exc:
                self._send_error(400, str(exc))
                return
            except (ArithmeticError, OverflowError, ValueError):
                LOGGER.exception("Simulation failed due to invalid numerical state")
                self._send_error(422, "The supplied assumptions could not produce a stable projection.")
                return
            except Exception:
                LOGGER.exception("Unexpected simulation failure")
                self._send_error(500, "Simulation failed unexpectedly.")
                return
            self._send_json(200, result)

        def log_message(self, format_string: str, *args: Any) -> None:
            if os.environ.get("NEST_ACCESS_LOG", "0").lower() in {"1", "true", "yes"}:
                LOGGER.info("%s - %s", self.address_string(), format_string % args)

    return RequestHandler


def create_server(host: str = "127.0.0.1", port: int = 8000) -> NestHTTPServer:
    if not 0 <= port <= 65535:
        raise ValueError("Port must be between 0 and 65535.")
    return NestHTTPServer((host, port), make_handler())


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = create_server(host, port)
    LOGGER.info("NEST dashboard available at http://%s:%s", *server.server_address[:2])
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        LOGGER.info("Shutdown requested")
    finally:
        server.server_close()
