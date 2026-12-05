"""Run one suite with one prompt template against one provider."""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Protocol

from .models import Case, CaseResult, Completion, Suite
from .providers.base import ProviderError
from .scorers import score
from .suite import render


class Completer(Protocol):
    def complete(self, prompt: str) -> Completion: ...


def run_suite(suite: Suite, template: str, model: Completer, *, judge: Completer | None = None,
              workers: int = 1, on_result: Callable[[CaseResult], None] | None = None
              ) -> list[CaseResult]:
    judge_fn = (lambda p: judge.complete(p).text) if judge else None

    def one(case: Case) -> CaseResult:
        prompt = render(template, case.vars)
        try:
            done = model.complete(prompt)
        except ProviderError as e:
            return CaseResult(case.id, "", 0.0, False, {}, case.tags, error=str(e)[:300])
        try:
            s = score(done.text, case.expect, case.scorer, judge=judge_fn, task=prompt)
        except ProviderError as e:  # the judge failed, not the model
            return CaseResult(case.id, done.text, 0.0, False, {}, case.tags, done.latency_ms,
                              done.input_tokens, done.output_tokens, done.cached,
                              error=f"judge: {e}"[:300])
        return CaseResult(case.id, done.text, s.value, s.passed, s.details, case.tags, done.latency_ms,
                          done.input_tokens, done.output_tokens, done.cached)

    results: list[CaseResult] = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for r in pool.map(one, suite.cases):
            results.append(r)
            if on_result:
                on_result(r)
    return results
