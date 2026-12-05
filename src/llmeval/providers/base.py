from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from typing import Any

from ..models import Completion


class ProviderError(RuntimeError):
    """The model could not be reached or answered with an error."""


class Provider(ABC):
    name: str = "provider"

    def __init__(self, model: str, params: dict[str, Any] | None = None, min_interval: float = 0.0):
        self.model = model
        self.params = {"temperature": 0.0, "max_tokens": 512, **(params or {})}
        self._min_interval = min_interval
        self._lock = threading.Lock()
        self._last = 0.0

    def identity(self) -> dict[str, Any]:
        """Everything that changes the answer. Part of the cache key."""
        return {"provider": self.name, "model": self.model, "params": self.params}

    def _throttle(self) -> None:
        with self._lock:
            wait = self._last + self._min_interval - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()

    @abstractmethod
    def complete(self, prompt: str) -> Completion: ...
