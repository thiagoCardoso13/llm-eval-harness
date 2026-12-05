"""Tiny JSON-over-HTTP helper with retries. Standard library only."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

from .base import ProviderError

RETRY_STATUS = {408, 429, 500, 502, 503, 504}


def post_json(url: str, body: dict[str, Any], headers: dict[str, str], *, retries: int = 5,
              timeout: float = 90.0, backoff: float = 2.0) -> dict[str, Any]:
    data = json.dumps(body).encode("utf-8")
    req_headers = {"Content-Type": "application/json", **headers}
    last = ""
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=req_headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            last = f"HTTP {e.code}: {detail}"
            if e.code not in RETRY_STATUS:
                raise ProviderError(last) from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = f"network error: {e}"
        if attempt < retries:
            time.sleep(min(backoff * (2**attempt), 60.0))
    raise ProviderError(f"gave up after {retries + 1} attempts: {last}")
