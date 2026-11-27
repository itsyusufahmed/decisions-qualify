"""Thin client for POST https://api.parallel.ai/v1/decisions.

One function does the network call. It retries on 429 (15 s, 30 s, 45 s: the limit is a rolling minute) and 5xx with backoff, stops at once on
HTTP 402 (the account is prepaid; a 402 means the balance is gone), and raises on other 4xx.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

API_URL = "https://api.parallel.ai/v1/decisions"
PRICE_PER_REQUEST_USD = 0.001  # $1 per 1,000 requests, up to 100 questions each (pricing page, read 2026-11-24)
RETRY_STATUSES = {429, 500, 502, 503, 504}


class PaymentRequired(Exception):
    """HTTP 402: the prepaid balance is exhausted. Nothing is retried."""


class DecisionsError(Exception):
    def __init__(self, status: int, body: str):
        super().__init__(f"HTTP {status}: {body[:400]}")
        self.status = status
        self.body = body


def load_api_key(env_path: str = ".env") -> str:
    """PARALLEL_API_KEY from the environment, else from a .env file in the working directory."""
    key = os.environ.get("PARALLEL_API_KEY")
    if key:
        return key
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8"):
            line = line.strip()
            if line.startswith("PARALLEL_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("PARALLEL_API_KEY is not set (environment or .env)")


@dataclass
class DecisionResult:
    response: dict
    http_status: int
    latency_s: float
    attempts: int


def decide(api_key: str, state: dict, questions: dict, advanced_settings: dict | None = None,
           timeout: int = 60, retries: int = 3) -> DecisionResult:
    body: dict = {"state": state, "questions": questions}
    if advanced_settings:
        body["advanced_settings"] = advanced_settings
    data = json.dumps(body).encode()
    attempt = 0
    while True:
        attempt += 1
        req = urllib.request.Request(API_URL, data=data, method="POST", headers={
            "x-api-key": api_key, "Content-Type": "application/json"})
        t0 = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                return DecisionResult(json.loads(raw), resp.status, time.monotonic() - t0, attempt)
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")
            if e.code == 402:
                raise PaymentRequired(text)
            if e.code in RETRY_STATUSES and attempt <= retries:
                # The rate limit is a rolling one-minute window, so a 429 waits tens of seconds, not seconds.
                retry_after = float(e.headers.get("Retry-After") or 0)
                wait = retry_after or (15.0 * attempt if e.code == 429 else 2.0 ** (attempt - 1))
                time.sleep(min(wait, 60))
                continue
            raise DecisionsError(e.code, text)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt <= retries:
                time.sleep(2.0 ** (attempt - 1))
                continue
            raise DecisionsError(0, f"network error: {e}")
