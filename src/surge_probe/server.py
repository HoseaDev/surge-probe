"""HTTP server that answers every request with an empty response.

Proxy clients such as Surge measure a policy's latency by requesting its
``test-url`` and expect a well-formed, bodyless reply. Many embedded web
servers (router admin pages, NAS panels) send a body even for ``HEAD`` and fail
that check. This server always replies ``204 No Content`` with no body.
"""

from __future__ import annotations

import logging
import os
import signal
import sys
import threading
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import __version__

log = logging.getLogger("surge_probe")

_TRUE = {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Config:
    host: str = "0.0.0.0"
    port: int = 8080
    access_log: bool = False

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> Config:
        env = os.environ if env is None else env
        port = int(env.get("PROBE_PORT", cls.port))
        if not 0 <= port <= 65535:
            raise ValueError(f"PROBE_PORT out of range: {port}")
        return cls(
            host=env.get("PROBE_HOST", cls.host),
            port=port,
            access_log=env.get("PROBE_ACCESS_LOG", "").strip().lower() in _TRUE,
        )


class ProbeHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def version_string(self) -> str:
        return f"surge-probe/{__version__}"

    def _reply(self) -> None:
        self.send_response(204)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

    do_GET = _reply
    do_HEAD = _reply

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        if getattr(self.server, "access_log", False):
            log.info("%s %s", self.address_string(), format % args)


def create_server(config: Config) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((config.host, config.port), ProbeHandler)
    server.daemon_threads = True
    server.access_log = config.access_log  # type: ignore[attr-defined]
    return server


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        stream=sys.stdout,
    )
    try:
        config = Config.from_env()
    except ValueError as exc:
        log.error("invalid configuration: %s", exc)
        return 2

    server = create_server(config)

    def _shutdown(signum: int, _frame: object) -> None:
        log.info("received %s, shutting down", signal.Signals(signum).name)
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    host, port = server.server_address[:2]
    log.info("surge-probe %s listening on %s:%s", __version__, host, port)
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return 0
