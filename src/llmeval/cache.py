"""Response cache and replay. One JSON file per (provider, model, params, prompt)."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import replace
from pathlib import Path

from .models import Completion
from .providers.base import Provider, ProviderError


def cache_key(provider: Provider, prompt: str) -> str:
    blob = json.dumps({"id": provider.identity(), "prompt": prompt}, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class CachedProvider:
    """Wraps a provider. Looks in the read-only recordings, then in the cache; calls the model last.

    replay=True (or LLMEVAL_REPLAY=1) turns a miss into an error: CI never reaches a network.
    """

    def __init__(self, inner: Provider, cache_dir: str | Path = ".cache",
                 recordings_dir: str | Path | None = "recordings", replay: bool | None = None,
                 write_dir: str | Path | None = None):
        self.inner = inner
        self.cache_dir = Path(cache_dir)
        self.recordings_dir = Path(recordings_dir) if recordings_dir else None
        self.replay = replay if replay is not None else os.environ.get("LLMEVAL_REPLAY") == "1"
        self.write_dir = Path(write_dir) if write_dir else self.cache_dir

    @property
    def model(self) -> str:
        return self.inner.model

    def identity(self) -> dict:
        return self.inner.identity()

    def _read(self, key: str) -> Completion | None:
        for d in (self.recordings_dir, self.cache_dir):
            if d is None:
                continue
            f = d / f"{key}.json"
            if f.exists():
                raw = json.loads(f.read_text(encoding="utf-8"))
                return Completion(raw["text"], raw.get("input_tokens"), raw.get("output_tokens"),
                                  raw.get("latency_ms", 0), cached=True)
        return None

    def complete(self, prompt: str) -> Completion:
        key = cache_key(self.inner, prompt)
        hit = self._read(key)
        if hit is not None:
            return hit
        if self.replay:
            raise ProviderError(f"replay mode: no recorded answer for {key[:12]} "
                                f"({self.inner.name}/{self.inner.model})")
        done = self.inner.complete(prompt)
        self.write_dir.mkdir(parents=True, exist_ok=True)
        (self.write_dir / f"{key}.json").write_text(
            json.dumps({"provider": self.inner.name, "model": self.inner.model, "text": done.text,
                        "input_tokens": done.input_tokens, "output_tokens": done.output_tokens,
                        "latency_ms": done.latency_ms}, ensure_ascii=False, indent=1),
            encoding="utf-8")
        return replace(done, cached=False)
