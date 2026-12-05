"""Scorers turn (model output, expected) into a Score. All deterministic except the judge,
which receives a callable so it stays testable without a network."""

from __future__ import annotations

import json
import math
import re
from collections.abc import Callable
from typing import Any

from .models import Score

Judge = Callable[[str], str]  # prompt -> raw judge answer


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def extract_json(text: str) -> Any:
    """Parse the first JSON object in the text; tolerate a markdown fence around it."""
    t = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", t, re.DOTALL)
    if fence:
        t = fence.group(1).strip()
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    start = t.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(t)):
            if t[i] == "{":
                depth += 1
            elif t[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(t[start : i + 1])
                    except json.JSONDecodeError:
                        break
        start = t.find("{", start + 1)
    raise ValueError("no JSON object found")


def exact(output: str, expect: Any, spec: dict[str, Any]) -> Score:
    ok = _norm(output) == _norm(str(expect))
    return Score(1.0 if ok else 0.0, ok, {"expected": expect})


def contains(output: str, expect: Any, spec: dict[str, Any]) -> Score:
    items = expect if isinstance(expect, list) else [expect]
    low = output.lower()
    missing = [x for x in items if str(x).lower() not in low]
    found = len(items) - len(missing)
    value = found / len(items) if items else 1.0
    return Score(value, not missing, {"missing": missing})


def regex(output: str, expect: Any, spec: dict[str, Any]) -> Score:
    ok = re.search(str(expect), output, re.IGNORECASE | re.DOTALL) is not None
    return Score(1.0 if ok else 0.0, ok, {"pattern": expect})


_NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def last_number(text: str) -> float | None:
    """The last number in the text (models state the final answer last). Thousands commas are removed."""
    found = _NUM.findall(text)
    if not found:
        return None
    try:
        return float(found[-1].replace(",", ""))
    except ValueError:
        return None


def numeric(output: str, expect: Any, spec: dict[str, Any]) -> Score:
    tol = float(spec.get("tolerance", 0.01))
    got = last_number(output)
    if got is None:
        return Score(0.0, False, {"error": "no number in the answer", "expected": expect})
    want = float(expect)
    ok = math.isclose(got, want, rel_tol=0, abs_tol=tol)
    return Score(1.0 if ok else 0.0, ok, {"got": got, "expected": want})


def json_fields(output: str, expect: Any, spec: dict[str, Any]) -> Score:
    """Every expected key must match (case-insensitive for strings). Score = share of keys right."""
    try:
        data = extract_json(output)
    except ValueError as e:
        return Score(0.0, False, {"error": str(e)})
    if not isinstance(data, dict):
        return Score(0.0, False, {"error": "JSON is not an object"})
    wrong: dict[str, Any] = {}
    for key, want in expect.items():
        got = data.get(key)
        same = _norm(str(got)) == _norm(str(want)) if got is not None else False
        if not same:
            wrong[key] = {"expected": want, "got": got}
    right = len(expect) - len(wrong)
    return Score(right / len(expect), not wrong, {"wrong": wrong})


def _count_words(text: str) -> int:
    return len(re.findall(r"\b[\w'’-]+\b", text))


def constraints(output: str, expect: Any, spec: dict[str, Any]) -> Score:
    """Verifiable instructions, IFEval style. `expect` is a list of {check: ..., value: ...}."""
    failed: list[str] = []
    for item in expect:
        kind = item["check"]
        value = item.get("value")
        if kind == "max_words" and _count_words(output) > value:
            failed.append(f"max_words {value} (got {_count_words(output)})")
        elif kind == "min_words" and _count_words(output) < value:
            failed.append(f"min_words {value} (got {_count_words(output)})")
        elif kind == "exact_words" and _count_words(output) != value:
            failed.append(f"exact_words {value} (got {_count_words(output)})")
        elif kind == "contains" and str(value).lower() not in output.lower():
            failed.append(f"contains {value!r}")
        elif kind == "not_contains" and str(value).lower() in output.lower():
            failed.append(f"not_contains {value!r}")
        elif kind == "lowercase" and output != output.lower():
            failed.append("lowercase")
        elif kind == "uppercase" and output != output.upper():
            failed.append("uppercase")
        elif kind == "starts_with" and not output.strip().lower().startswith(str(value).lower()):
            failed.append(f"starts_with {value!r}")
        elif kind == "ends_with" and not output.strip().lower().endswith(str(value).lower()):
            failed.append(f"ends_with {value!r}")
        elif kind == "lines" and len([ln for ln in output.strip().splitlines() if ln.strip()]) != value:
            failed.append(f"lines {value}")
        elif kind == "bullets":
            n = len(re.findall(r"^\s*[-*•]\s+", output, re.MULTILINE))
            if n != value:
                failed.append(f"bullets {value} (got {n})")
        elif kind == "valid_json":
            try:
                extract_json(output)
            except ValueError:
                failed.append("valid_json")
        elif kind == "json_keys":
            try:
                data = extract_json(output)
                missing = [k for k in value if k not in data]
                if missing:
                    failed.append(f"json_keys missing {missing}")
            except (ValueError, TypeError):
                failed.append("json_keys (not JSON)")
        elif kind == "no_commas" and "," in output:
            failed.append("no_commas")
        elif kind not in {
            "max_words", "min_words", "exact_words", "contains", "not_contains", "lowercase",
            "uppercase", "starts_with", "ends_with", "lines", "bullets", "valid_json",
            "json_keys", "no_commas",
        }:
            raise ValueError(f"unknown constraint {kind!r}")
    total = len(expect)
    return Score((total - len(failed)) / total, not failed, {"failed": failed})


JUDGE_TEMPLATE = """You are a strict grader. Grade the ANSWER against the RUBRIC.

TASK GIVEN TO THE MODEL:
{task}

RUBRIC:
{rubric}

ANSWER:
{answer}

Reply with one JSON object and nothing else: {{"score": <integer 1-5>, "reason": "<one short sentence>"}}
1 = fails the rubric, 3 = partly meets it, 5 = fully meets it."""


def llm_judge(output: str, expect: Any, spec: dict[str, Any], *, judge: Judge | None,
              task: str = "") -> Score:
    if judge is None:
        raise RuntimeError("the llm_judge scorer needs a judge provider (--judge-provider)")
    prompt = JUDGE_TEMPLATE.format(task=task, rubric=expect, answer=output)
    raw = judge(prompt)
    try:
        data = extract_json(raw)
        points = int(data["score"])
        reason = str(data.get("reason", ""))
    except (ValueError, KeyError, TypeError):
        return Score(0.0, False, {"error": "judge answer not parseable", "raw": raw[:200]})
    points = max(1, min(5, points))
    threshold = int(spec.get("pass_at", 4))
    return Score((points - 1) / 4, points >= threshold, {"points": points, "reason": reason})


SIMPLE: dict[str, Callable[[str, Any, dict[str, Any]], Score]] = {
    "exact": exact,
    "contains": contains,
    "regex": regex,
    "numeric": numeric,
    "json_fields": json_fields,
    "constraints": constraints,
}


def score(output: str, expect: Any, spec: dict[str, Any], *, judge: Judge | None = None,
          task: str = "") -> Score:
    kind = spec["type"]
    if kind == "llm_judge":
        return llm_judge(output, expect, spec, judge=judge, task=task)
    if kind not in SIMPLE:
        raise ValueError(f"unknown scorer {kind!r}")
    return SIMPLE[kind](output, expect, spec)
