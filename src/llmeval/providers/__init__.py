from __future__ import annotations

from typing import Any

from .base import Provider, ProviderError
from .gemini import GeminiProvider
from .mock import MockProvider
from .openai_compat import OpenAICompatProvider

__all__ = ["GeminiProvider", "MockProvider", "OpenAICompatProvider", "Provider", "ProviderError",
           "make_provider"]


def make_provider(kind: str, model: str, params: dict[str, Any] | None = None, **kw: Any) -> Provider:
    if kind == "gemini":
        return GeminiProvider(model, params, **kw)
    if kind in {"openai", "openai-compat"}:
        return OpenAICompatProvider(model, params, **kw)
    raise ProviderError(f"unknown provider {kind!r} (use gemini or openai-compat)")
