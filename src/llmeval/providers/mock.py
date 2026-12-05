from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..models import Completion
from .base import Provider


class MockProvider(Provider):
    """Scripted answers for tests and demos. `script` maps prompt -> text, or is a function."""

    name = "mock"

    def __init__(self, script: dict[str, str] | Callable[[str], str], model: str = "mock",
                 params: dict[str, Any] | None = None):
        super().__init__(model, params)
        self._script = script
        self.calls = 0

    def complete(self, prompt: str) -> Completion:
        self.calls += 1
        text = self._script(prompt) if callable(self._script) else self._script[prompt]
        return Completion(text=text, input_tokens=len(prompt.split()), output_tokens=len(text.split()),
                          latency_ms=1)
