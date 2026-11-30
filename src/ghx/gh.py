"""Minimal GitHub GraphQL client with rate-limit awareness."""

from __future__ import annotations

import os
import subprocess
import threading
import time
from datetime import datetime, timezone

import httpx

URL = "https://api.github.com/graphql"


def token() -> str:
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if t:
        return t
    return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


class GraphQL:
    def __init__(self, min_remaining: int | None = None):
        self.client = httpx.Client(
            headers={"Authorization": f"bearer {token()}", "User-Agent": "ghx-research"},
            timeout=httpx.Timeout(90.0),
        )
        # Points left untouched for other use of the token (GHX_RESERVE, default 100).
        self.min_remaining = min_remaining if min_remaining is not None else int(os.environ.get("GHX_RESERVE", 100))
        self.lock = threading.Lock()
        self.remaining: int | None = None
        self.reset_at: datetime | None = None
        self.points_used = 0

    def _wait_for_budget(self) -> None:
        with self.lock:
            if self.remaining is not None and self.remaining < self.min_remaining and self.reset_at:
                wait = (self.reset_at - datetime.now(timezone.utc)).total_seconds() + 5
                if wait > 0:
                    print(f"[rate] {self.remaining} points left; sleeping {wait:.0f}s until reset", flush=True)
                    time.sleep(wait)
                self.remaining = None

    def query(self, q: str, variables: dict | None = None, retries: int = 6) -> dict:
        """Run a query. Returns `data`; partial alias errors are returned in `_errors`."""
        q = q.replace("{RATE}", "rateLimit { cost remaining resetAt }")
        delay = 5.0
        for attempt in range(retries):
            self._wait_for_budget()
            try:
                r = self.client.post(URL, json={"query": q, "variables": variables or {}})
            except httpx.TransportError as e:
                print(f"[net] {e!r}; retry in {delay:.0f}s", flush=True)
                time.sleep(delay); delay *= 2
                continue
            if r.status_code in (403, 429):
                ra = float(r.headers.get("retry-after", delay))
                print(f"[rate] secondary limit ({r.status_code}); sleeping {ra:.0f}s", flush=True)
                time.sleep(ra); delay *= 2
                continue
            if r.status_code >= 500:
                print(f"[http] {r.status_code}; retry in {delay:.0f}s", flush=True)
                time.sleep(delay); delay *= 2
                continue
            r.raise_for_status()
            try:
                body = r.json()
            except ValueError:
                print(f"[http] non-JSON response; retry in {delay:.0f}s", flush=True)
                time.sleep(delay); delay *= 2
                continue
            data = body.get("data") or {}
            rl = data.get("rateLimit")
            if rl:
                with self.lock:
                    self.remaining = rl["remaining"]
                    self.reset_at = datetime.fromisoformat(rl["resetAt"].replace("Z", "+00:00"))
                    self.points_used += rl["cost"]
            errs = body.get("errors")
            if errs and not any(v for k, v in data.items() if k != "rateLimit"):
                msg = errs[0].get("message", "")
                if "rate limit" in msg.lower():
                    time.sleep(60); continue
                raise RuntimeError(f"GraphQL error: {errs[:2]}")
            data["_errors"] = errs or []
            return data
        raise RuntimeError("GraphQL query failed after retries")
