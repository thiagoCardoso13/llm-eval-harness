from __future__ import annotations

import os
import time
from typing import Any

from ..models import Completion
from .base import Provider
from .http import post_json


class OpenAICompatProvider(Provider):
    """Any server that speaks the Chat Completions API: OpenAI, Groq, Ollama, vLLM, LM Studio."""

    name = "openai-compat"

    def __init__(self, model: str, params: dict[str, Any] | None = None, min_interval: float = 0.0,
                 base_url: str | None = None, api_key: str | None = None):
        super().__init__(model, params, min_interval)
        self.base_url = (base_url or os.environ.get("OPENAI_BASE_URL")
                         or "https://api.openai.com/v1").rstrip("/")
        self._key = api_key or os.environ.get("OPENAI_API_KEY", "")

    def identity(self) -> dict[str, Any]:
        return {**super().identity(), "base_url": self.base_url}

    def complete(self, prompt: str) -> Completion:
        self._throttle()
        body = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": self.params["temperature"],
            "max_tokens": self.params["max_tokens"],
        }
        headers = {"Authorization": f"Bearer {self._key}"} if self._key else {}
        t0 = time.monotonic()
        data = post_json(f"{self.base_url}/chat/completions", body, headers)
        ms = int((time.monotonic() - t0) * 1000)
        text = (data.get("choices") or [{}])[0].get("message", {}).get("content") or ""
        usage = data.get("usage", {})
        return Completion(text=text, input_tokens=usage.get("prompt_tokens"),
                          output_tokens=usage.get("completion_tokens"), latency_ms=ms)
