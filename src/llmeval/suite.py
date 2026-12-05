"""Load a suite from YAML and render prompt templates."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

import yaml

from .models import Case, Suite

_VAR = re.compile(r"\{\{\s*(\w+)\s*\}\}")


class SuiteError(ValueError):
    pass


def _scorer(spec: Any, where: str) -> dict[str, Any]:
    if isinstance(spec, str):
        spec = {"type": spec}
    if not isinstance(spec, dict) or "type" not in spec:
        raise SuiteError(f"{where}: scorer must be a name or a mapping with 'type'")
    return dict(spec)


def load_suite(path: str | Path) -> Suite:
    path = Path(path)
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or "cases" not in raw:
        raise SuiteError(f"{path}: expected a mapping with a 'cases' list")
    default = raw.get("scorer")
    cases: list[Case] = []
    seen: set[str] = set()
    for i, c in enumerate(raw["cases"]):
        cid = str(c.get("id", ""))
        if not cid:
            raise SuiteError(f"{path}: case #{i + 1} has no id")
        if cid in seen:
            raise SuiteError(f"{path}: duplicate case id {cid!r}")
        seen.add(cid)
        spec = c.get("scorer", default)
        if spec is None:
            raise SuiteError(f"{path}: case {cid!r} has no scorer and the suite has no default")
        cases.append(
            Case(
                id=cid,
                vars=dict(c.get("vars", {})),
                expect=c.get("expect"),
                scorer=_scorer(spec, f"{path}:{cid}"),
                tags=tuple(c.get("tags", [])),
            )
        )
    if not cases:
        raise SuiteError(f"{path}: no cases")
    return Suite(
        name=str(raw.get("name", path.stem)),
        description=str(raw.get("description", "")),
        cases=tuple(cases),
        path=str(path),
    )


def render(template: str, variables: dict[str, Any]) -> str:
    """Replace {{name}} with the case variable. A missing variable is an error, not an empty string."""

    def sub(m: re.Match[str]) -> str:
        key = m.group(1)
        if key not in variables:
            raise SuiteError(f"template uses {{{{{key}}}}} but the case has no such variable")
        return str(variables[key])

    return _VAR.sub(sub, template)


def prompt_hash(template: str) -> str:
    return hashlib.sha256(template.encode("utf-8")).hexdigest()[:12]
