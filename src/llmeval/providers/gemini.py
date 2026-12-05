from __future__ import annotations

import os
import time
from typing import Any

from ..models import Completion
from .base import Provider, ProviderError
from .http import post_json

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiProvider(Provider):
    """Google Gemini through the REST API. The key is read from GOOGLE_API_KEY and never stored."""

    name = "gemini"

    def __init__(self, model: str, params: dict[str, Any] | None = None, min_interval: float = 4.0,
                 api_key: str | None = None):
        super().__init__(model, params, min_interval)
        self._key = api_key or os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
        if not self._key:
            raise ProviderError("set GOOGLE_API_KEY (a free key from Google AI Studio works)")

    def complete(self, prompt: str) -> Completion:
        self._throttle()
        config: dict[str, Any] = {
            "temperature": self.params["temperature"],
            "maxOutputTokens": self.params["max_tokens"],
        }
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": config}
        t0 = time.monotonic()
        data = post_json(ENDPOINT.format(model=self.model), body, {"x-goog-api-key": self._key})
        ms = int((time.monotonic() - t0) * 1000)
        cands = data.get("candidates") or []
        parts = (cands[0].get("content", {}).get("parts") if cands else None) or []
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        if not text and not cands:
            raise ProviderError(f"no candidates: {data.get('promptFeedback', data)}"[:300])
        usage = data.get("usageMetadata", {})
        return Completion(
            text=text,
            input_tokens=usage.get("promptTokenCount"),
            output_tokens=usage.get("candidatesTokenCount"),
            latency_ms=ms,
        )
