#!/usr/bin/env python3
"""
BountyPulse Web & API Server.

Serves the static SaaS frontend (`bountypulse/public/`) and handles:
- POST /api/subscribe — persists Pro Sniper leads to `bountypulse/data/subscribers.jsonl`
  and optionally redirects to STRIPE_CHECKOUT_URL if configured in env.
- GET  /api/health    — service health & subscriber count.
"""

from __future__ import annotations

import json
import os
import re
import time
from collections import defaultdict
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = BASE_DIR / "public"
DATA_DIR = BASE_DIR / "data"
SUBSCRIBERS_FILE = DATA_DIR / "subscribers.jsonl"

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
RATE_LIMIT_WINDOW_S = 60.0
RATE_LIMIT_MAX_REQ = 10
_ip_hits: dict[str, list[float]] = defaultdict(list)


def _load_existing_emails() -> set[str]:
    if not SUBSCRIBERS_FILE.exists():
        return set()
    emails: set[str] = set()
    for line in SUBSCRIBERS_FILE.open("r", encoding="utf-8"):
        try:
            emails.add(json.loads(line).get("email", "").lower())
        except json.JSONDecodeError:
            continue
    return emails


class BountyPulseHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC_DIR), **kwargs)

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        super().end_headers()

    def _send_json(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        if self.path == "/api/health":
            count = 0
            if SUBSCRIBERS_FILE.exists():
                count = sum(1 for _ in SUBSCRIBERS_FILE.open("r", encoding="utf-8"))
            self._send_json(200, {"ok": True, "subscribers": count})
            return
        super().do_GET()

    def do_POST(self) -> None:
        if self.path != "/api/subscribe":
            self._send_json(404, {"error": "Not found"})
            return

        ip = self.client_address[0] if self.client_address else "unknown"
        now = time.monotonic()
        _ip_hits[ip] = [t for t in _ip_hits[ip] if now - t < RATE_LIMIT_WINDOW_S]
        if len(_ip_hits[ip]) >= RATE_LIMIT_MAX_REQ:
            self._send_json(429, {"error": "Too many requests. Please try again in a minute."})
            return
        _ip_hits[ip].append(now)

        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 8192:
            self._send_json(400, {"error": "Invalid request body"})
            return

        try:
            body = json.loads(self.rfile.read(length).decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Malformed JSON"})
            return

        email = str(body.get("email") or "").strip().lower()
        stack = str(body.get("stack") or "").strip()[:120]
        if not EMAIL_RE.match(email):
            self._send_json(400, {"error": "Please enter a valid email address."})
            return

        checkout_url = (
            os.environ.get("CHECKOUT_URL")
            or os.environ.get("PAYPAL_CHECKOUT_URL")
            or os.environ.get("STRIPE_CHECKOUT_URL")
            or ""
        ).strip() or None
        existing = _load_existing_emails()
        if email in existing:
            self._send_json(200, {"ok": True, "already_subscribed": True, "checkout_url": checkout_url})
            return

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        record = {
            "email": email,
            "stack": stack,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        with SUBSCRIBERS_FILE.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

        self._send_json(200, {"ok": True, "already_subscribed": False, "checkout_url": checkout_url})


def main() -> None:
    port = int(os.environ.get("PORT", "8787"))
    host = os.environ.get("HOST", "127.0.0.1")
    server = ThreadingHTTPServer((host, port), BountyPulseHandler)
    print(f"BountyPulse running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down BountyPulse.")


if __name__ == "__main__":
    main()
