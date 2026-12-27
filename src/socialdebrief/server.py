"""Show the metrics page on this computer only.

This is the one file allowed to use networking code. It listens on 127.0.0.1 and never connects out.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from socketserver import TCPServer
from threading import Lock
from urllib.parse import parse_qsl, urlencode, urlsplit

from .core.errors import SocialDebriefError

HOST = "127.0.0.1"
IDLE_SECONDS = 2 * 60 * 60
WEB = Path(__file__).parent / "web"
FILES = {"index.html": "text/html", "app.js": "text/javascript", "style.css": "text/css"}
POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; "
          "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


class PageServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, base: str, views: tuple[str, ...], source: Callable[[], bytes],
                 build: Callable[[bytes], dict], port: int = 0):
        super().__init__((HOST, port), Handler)
        self.base, self.views = base, views
        self.source, self.build = source, build
        self.token: str | None = secrets.token_urlsafe(32)
        self.session = secrets.token_urlsafe(32)
        self.lock = Lock()
        self.cached: tuple[str, bytes] | None = None
        self.last_used = time.monotonic()

    def server_bind(self) -> None:
        """Skip the usual step that looks up this computer's name, which can reach the network."""
        TCPServer.server_bind(self)
        self.server_name, self.server_port = HOST, self.server_address[1]

    @property
    def port(self) -> int:
        return self.server_address[1]

    def address(self, view: str, query: dict[str, str]) -> str:
        return f"http://{HOST}:{self.port}{self.base}/{view}?{urlencode({'token': self.token, **query})}"

    def use_token(self, given: str) -> bool:
        """The token works once."""
        with self.lock:
            if self.token is None or not hmac.compare_digest(given.encode(), self.token.encode()):
                return False
            self.token = None
            return True

    def data(self) -> bytes:
        """Work the numbers out again only when the saved files have changed."""
        with self.lock:
            source = self.source()
            key = hashlib.sha256(source).hexdigest()
            if self.cached is None or self.cached[0] != key:
                self.cached = key, json.dumps(self.build(source), ensure_ascii=False).encode()
            return self.cached[1]

    def run(self, idle: float = IDLE_SECONDS) -> None:
        self.timeout = 5
        while time.monotonic() - self.last_used < idle:
            self.handle_request()


class Handler(BaseHTTPRequestHandler):
    server: PageServer
    timeout = 30
    server_version, sys_version = "SocialDebrief", ""

    def log_message(self, *args) -> None:
        """Keep addresses, which can hold the token, out of the terminal."""

    def do_GET(self) -> None:
        port = self.server.port
        if self.headers.get("Host") not in (f"{HOST}:{port}", f"localhost:{port}"):
            return self._send(403, "text/plain", b"This page only opens on this computer.")
        parts = urlsplit(self.path)
        query = parse_qsl(parts.query)
        given = dict(query).get("token")
        if given is not None and self.server.use_token(given):
            rest = urlencode([(k, v) for k, v in query if k != "token"])
            return self._redirect(self._local(parts.path) + (f"?{rest}" if rest else ""))
        if not self._signed_in():
            return self._send(403, "text/plain", b"This link has been used or has expired. "
                                                 b"Run socialdebrief page to get a new one.")
        if given is not None:  # a used link, opened again in the same browser
            rest = urlencode([(k, v) for k, v in query if k != "token"])
            return self._redirect(self._local(parts.path) + (f"?{rest}" if rest else ""))
        self.server.last_used = time.monotonic()
        return self._route(parts.path)

    def _local(self, path: str) -> str:
        known = [f"{self.server.base}/{v}" for v in self.server.views]
        return path if path in known else known[0]

    def _route(self, path: str) -> None:
        base = self.server.base
        if path == f"{base}/data.json":
            try:
                return self._send(200, "application/json", self.server.data())
            except SocialDebriefError as error:
                return self._send(500, "application/json", json.dumps({"error": str(error)}).encode())
        name = path.removeprefix("/assets/")
        if path.startswith("/assets/") and name in FILES:
            return self._send(200, FILES[name], (WEB / name).read_bytes())
        if path in [f"{base}/{v}" for v in self.server.views]:
            return self._send(200, FILES["index.html"], (WEB / "index.html").read_bytes())
        if path in ("/", base, f"{base}/"):
            return self._redirect(f"{base}/{self.server.views[0]}")
        return self._send(404, "text/plain", b"There is no page here.")

    def _cookie(self) -> str:
        # Cookies are shared between ports, so the name includes this one.
        return f"socialdebrief_{self.server.port}"

    def _signed_in(self) -> bool:
        # Read by hand: other programs on this computer share the cookie list, and Python's own
        # reader gives up on all of it when one of theirs has an unusual value.
        pairs = (c.strip().partition("=") for c in self.headers.get("Cookie", "").split(";"))
        return any(name == self._cookie() and hmac.compare_digest(value.encode(), self.server.session.encode())
                   for name, _, value in pairs)

    def _redirect(self, to: str) -> None:
        self.send_response(303)
        self.send_header("Location", to)
        self.send_header("Set-Cookie", f"{self._cookie()}={self.server.session}; Path=/; HttpOnly; SameSite=Lax")
        self._finish(b"")

    def _send(self, status: int, kind: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self._finish(body)

    def _finish(self, body: bytes) -> None:
        for name, value in (
                ("Content-Length", str(len(body))), ("Content-Security-Policy", POLICY),
                ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"),
                ("Cache-Control", "no-store"), ("Cross-Origin-Resource-Policy", "same-origin"),
                ("Cross-Origin-Opener-Policy", "same-origin"), ("X-Frame-Options", "DENY")):
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)
