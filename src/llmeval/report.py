"""Static, self-contained HTML report. No JavaScript, no external requests."""

from __future__ import annotations

from html import escape

from .compare import Comparison, wilson
from .models import CaseResult
from .store import RunInfo

CSS = """
:root{color-scheme:light dark;--bg:#fff;--fg:#1c1f24;--mut:#667;--line:#dde1e6;--ok:#137a3b;--bad:#b3261e;
--card:#f6f7f9;--acc:#2b5fd9}
@media(prefers-color-scheme:dark){:root{--bg:#14161a;--fg:#e6e8eb;--mut:#9aa3ad;--line:#2d3138;
--ok:#4cc27a;--bad:#ff7b72;--card:#1c1f24;--acc:#7aa2ff}}
body{font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--fg);
max-width:980px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:26px;margin:.2em 0}h2{font-size:19px;margin:2em 0 .5em;border-bottom:1px solid var(--line);
padding-bottom:.3em}h3{font-size:16px;margin:1.4em 0 .4em}
.mut{color:var(--mut)}table{border-collapse:collapse;width:100%;margin:.5em 0 1em}
th,td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut)}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
.ok{color:var(--ok);font-weight:600}.bad{color:var(--bad);font-weight:600}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin:12px 0}
.verdict{font-size:18px;font-weight:700}
pre{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:8px 10px;margin:4px 0;
white-space:pre-wrap;word-break:break-word;font-size:13px}
.bar{display:inline-block;height:8px;border-radius:4px;background:var(--acc);vertical-align:middle}
.tag{display:inline-block;font-size:11px;border:1px solid var(--line);border-radius:10px;padding:0 7px;
margin-right:4px;color:var(--mut)}
code{font-size:13px}
"""


MAX_CHANGES = 8


def pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def _summary_row(info: RunInfo, results: list[CaseResult]) -> str:
    n = len(results)
    ok = sum(r.passed for r in results)
    lo, hi = wilson(ok, n)
    mean = sum(r.score for r in results) / n if n else 0.0
    lat = sorted(r.latency_ms for r in results if r.latency_ms) or [0]
    toks = sum((r.input_tokens or 0) + (r.output_tokens or 0) for r in results)
    errs = sum(1 for r in results if r.error)
    return (
        f"<tr><td>{escape(info.label)}</td><td>{escape(info.suite)}</td>"
        f"<td><code>{escape(info.model)}</code></td><td><code>{escape(info.prompt_file)}</code></td>"
        f"<td class='n'>{n}</td><td class='n'><span class='bar' style='width:{int(ok / n * 80) if n else 0}px'>"
        f"</span> {pct(ok / n if n else 0)}</td><td class='n mut'>{pct(lo)}–{pct(hi)}</td>"
        f"<td class='n'>{mean:.2f}</td><td class='n'>{lat[len(lat) // 2]} ms</td>"
        f"<td class='n'>{toks}</td><td class='n'>{errs}</td></tr>")


def _by_tag(results: list[CaseResult]) -> str:
    tags: dict[str, list[CaseResult]] = {}
    for r in results:
        for t in r.tags:
            tags.setdefault(t, []).append(r)
    if not tags:
        return ""
    rows = "".join(
        f"<tr><td><span class='tag'>{escape(t)}</span></td><td class='n'>{len(rs)}</td>"
        f"<td class='n'>{pct(sum(x.passed for x in rs) / len(rs))}</td></tr>"
        for t, rs in sorted(tags.items()))
    return ("<table><tr><th>Tag</th><th class='n'>Cases</th><th class='n'>Pass</th></tr>"
            f"{rows}</table>")


def render_report(title: str, runs: list[tuple[RunInfo, list[CaseResult]]],
                  comparisons: list[tuple[str, str, Comparison]], notes: str = "") -> str:
    head = ("<tr><th>Run</th><th>Suite</th><th>Model</th><th>Prompt</th><th class='n'>Cases</th>"
            "<th class='n'>Pass rate</th><th class='n'>95% CI</th><th class='n'>Mean score</th>"
            "<th class='n'>Median latency</th><th class='n'>Tokens</th><th class='n'>Errors</th></tr>")
    body = "".join(_summary_row(i, r) for i, r in runs)
    parts = [f"<!doctype html><html lang='en'><meta charset='utf-8'><title>{escape(title)}</title>"
             f"<meta name='viewport' content='width=device-width,initial-scale=1'><style>{CSS}</style>"
             f"<body><h1>{escape(title)}</h1>"]
    if notes:
        parts.append(f"<p class='mut'>{notes}</p>")
    parts.append(f"<h2>Runs</h2><table>{head}{body}</table>")
    parts.append("<p class='mut'>The 95% interval is a Wilson interval on the pass rate: with few cases it "
                 "is wide, and two runs whose intervals overlap are not clearly different.</p>")
    for info, results in runs:
        tagtab = _by_tag(results)
        if tagtab:
            parts.append(f"<h3>{escape(info.label)}: by tag</h3>{tagtab}")
    if comparisons:
        parts.append("<h2>Comparisons</h2>")
    for la, lb, c in comparisons:
        cls = "bad" if c.verdict in {"regression", "invalid"} else "ok"
        parts.append(
            f"<div class='card'><div class='verdict {cls}'>{escape(la)} → {escape(lb)}: "
            f"{escape(c.verdict)}</div>"
            f"<div>Pass rate {pct(c.pass_a)} → {pct(c.pass_b)} on {c.n} paired cases. "
            f"Worse in {c.only_a}, better in {c.only_b}. McNemar exact p = {c.p_value:.3f}. "
            f"Mean score change {c.score_b - c.score_a:+.3f} "
            f"(95% bootstrap interval {c.ci[0]:+.3f} to {c.ci[1]:+.3f}).</div>")
        if c.critical_regressions:
            parts.append(f"<div class='bad'>Critical cases that regressed: "
                         f"{escape(', '.join(c.critical_regressions))}</div>")
        if c.skipped:
            parts.append(f"<div class='mut'>Left out (error or missing in one run): "
                         f"{escape(', '.join(c.skipped))}</div>")
        shown = c.changes[:MAX_CHANGES]
        for ch in shown:
            mark = "bad" if ch.kind == "regression" else "ok"
            tags = "".join(f"<span class='tag'>{escape(t)}</span>" for t in ch.tags)
            parts.append(
                f"<h3><span class='{mark}'>{escape(ch.kind)}</span> {escape(ch.case_id)} {tags}</h3>"
                f"<table><tr><th>{escape(la)}</th><th>{escape(lb)}</th></tr><tr>"
                f"<td><pre>{escape(ch.output_a[:600])}</pre></td>"
                f"<td><pre>{escape(ch.output_b[:600])}</pre></td></tr></table>")
        if len(c.changes) > len(shown):
            parts.append(f"<p class='mut'>… and {len(c.changes) - len(shown)} more changed cases.</p>")
        parts.append("</div>")
    parts.append("<h2>Failed cases</h2>")
    for info, results in runs:
        bad = [r for r in results if not r.passed]
        if not bad:
            continue
        parts.append(f"<h3>{escape(info.label)}: {len(bad)} of {len(results)}</h3><table>"
                     "<tr><th>Case</th><th>Answer</th><th>Why</th></tr>")
        for r in bad:
            why = r.error or "; ".join(f"{k}: {v}" for k, v in r.details.items() if v)
            parts.append(f"<tr><td>{escape(r.case_id)}</td><td><pre>{escape(r.output[:300])}</pre></td>"
                         f"<td class='mut'>{escape(str(why)[:300])}</td></tr>")
        parts.append("</table>")
    parts.append("</body></html>")
    return "".join(parts)
