"""Plain data types shared by every module. No behaviour, no I/O."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Case:
    id: str
    vars: dict[str, Any]
    expect: Any
    scorer: dict[str, Any]
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class Suite:
    name: str
    description: str
    cases: tuple[Case, ...]
    path: str = ""


@dataclass(frozen=True)
class Completion:
    """What a provider returns for one prompt."""

    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: int = 0
    cached: bool = False


@dataclass(frozen=True)
class Score:
    value: float  # 0..1
    passed: bool
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    output: str
    score: float
    passed: bool
    details: dict[str, Any]
    tags: tuple[str, ...] = ()
    latency_ms: int = 0
    input_tokens: int | None = None
    output_tokens: int | None = None
    cached: bool = False
    error: str | None = None
