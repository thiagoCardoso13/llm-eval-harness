"""Paired comparison of two runs on the same cases, and the regression gate."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from math import comb

from .models import CaseResult

CRITICAL_TAG = "critical"


def mcnemar_exact(only_a: int, only_b: int) -> float:
    """Two-sided exact McNemar test (binomial on the discordant pairs). 1.0 when nothing differs."""
    n = only_a + only_b
    if n == 0:
        return 1.0
    k = min(only_a, only_b)
    tail = sum(comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * tail)


def bootstrap_ci(diffs: list[float], *, resamples: int = 10_000, level: float = 0.95,
                 seed: int = 7) -> tuple[float, float]:
    """Percentile bootstrap interval for the mean of paired differences."""
    if not diffs:
        return (0.0, 0.0)
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(resamples))
    lo = means[int((1 - level) / 2 * resamples)]
    hi = means[min(resamples - 1, int((1 + level) / 2 * resamples))]
    return (lo, hi)


@dataclass
class Change:
    case_id: str
    kind: str  # "regression" | "improvement"
    tags: tuple[str, ...]
    output_a: str
    output_b: str
    score_a: float
    score_b: float


@dataclass
class Comparison:
    n: int
    skipped: list[str]
    pass_a: float
    pass_b: float
    score_a: float
    score_b: float
    only_a: int  # pass in A, fail in B
    only_b: int
    p_value: float
    ci: tuple[float, float]  # on the mean score difference B - A
    verdict: str  # "regression" | "improvement" | "no significant change" | "invalid"
    critical_regressions: list[str] = field(default_factory=list)
    changes: list[Change] = field(default_factory=list)
    alpha: float = 0.05

    @property
    def gate_failed(self) -> bool:
        return self.verdict in {"regression", "invalid"}


def compare(a: list[CaseResult], b: list[CaseResult], *, alpha: float = 0.05,
            allow_errors: bool = False) -> Comparison:
    by_a = {r.case_id: r for r in a}
    by_b = {r.case_id: r for r in b}
    ids = sorted(set(by_a) & set(by_b))
    if not ids:
        raise ValueError("the two runs share no case ids; compare runs of the same suite")
    skipped = sorted((set(by_a) ^ set(by_b)) | {i for i in ids if by_a[i].error or by_b[i].error})
    used = [i for i in ids if not (by_a[i].error or by_b[i].error)]
    only_a = only_b = 0
    diffs: list[float] = []
    changes: list[Change] = []
    critical: list[str] = []
    for i in used:
        ra, rb = by_a[i], by_b[i]
        diffs.append(rb.score - ra.score)
        if ra.passed and not rb.passed:
            only_a += 1
            changes.append(Change(i, "regression", ra.tags, ra.output, rb.output, ra.score, rb.score))
            if CRITICAL_TAG in ra.tags:
                critical.append(i)
        elif rb.passed and not ra.passed:
            only_b += 1
            changes.append(Change(i, "improvement", rb.tags, ra.output, rb.output, ra.score, rb.score))
    n = len(used)
    p = mcnemar_exact(only_a, only_b)
    if skipped and not allow_errors:
        verdict = "invalid"
    elif critical:
        verdict = "regression"
    elif p < alpha and only_a > only_b:
        verdict = "regression"
    elif p < alpha and only_b > only_a:
        verdict = "improvement"
    else:
        verdict = "no significant change"
    return Comparison(
        n=n, skipped=skipped,
        pass_a=sum(by_a[i].passed for i in used) / n if n else 0.0,
        pass_b=sum(by_b[i].passed for i in used) / n if n else 0.0,
        score_a=sum(by_a[i].score for i in used) / n if n else 0.0,
        score_b=sum(by_b[i].score for i in used) / n if n else 0.0,
        only_a=only_a, only_b=only_b, p_value=p, ci=bootstrap_ci(diffs), verdict=verdict,
        critical_regressions=critical, changes=changes, alpha=alpha)


def wilson(passed: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a pass rate."""
    if n == 0:
        return (0.0, 0.0)
    p = passed / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (max(0.0, centre - half), min(1.0, centre + half))
