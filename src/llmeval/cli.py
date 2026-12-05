"""Command line: run, compare, report, list."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .cache import CachedProvider
from .compare import Comparison, compare
from .models import CaseResult
from .providers import ProviderError, make_provider
from .report import render_report
from .runner import run_suite
from .store import Store
from .suite import SuiteError, load_suite, prompt_hash


def load_dotenv(path: str | Path = ".env") -> None:
    """Read KEY=value lines from a local .env into the environment (never overrides a set variable)."""
    f = Path(path)
    if not f.exists():
        return
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        v = v.strip().strip("'\"")
        if v:
            os.environ.setdefault(k.strip(), v)


def _params(items: list[str]) -> dict:
    out: dict = {}
    for it in items:
        k, _, v = it.partition("=")
        try:
            out[k] = json.loads(v)
        except json.JSONDecodeError:
            out[k] = v
    return out


def _provider(args: argparse.Namespace, kind: str, model: str, replay: bool):
    kw: dict = {}
    if args.min_interval is not None:
        kw["min_interval"] = args.min_interval
    if kind.startswith("openai") and args.base_url:
        kw["base_url"] = args.base_url
    if replay and kind == "gemini":
        kw["api_key"] = "replay"  # the model is never called in replay mode, so no key is needed
    inner = make_provider(kind, model, _params(args.param), **kw)
    return CachedProvider(inner, cache_dir=args.cache_dir, recordings_dir=args.recordings,
                          replay=replay, write_dir=args.recordings if args.record else None)


def cmd_run(args: argparse.Namespace) -> int:
    suite = load_suite(args.suite)
    template = Path(args.prompt).read_text(encoding="utf-8")
    replay = args.replay or None
    model = _provider(args, args.provider, args.model, bool(replay))
    judge = None
    if args.judge_model:
        judge = _provider(args, args.judge_provider or args.provider, args.judge_model, bool(replay))
    done = 0

    def progress(r: CaseResult) -> None:
        nonlocal done
        done += 1
        mark = "ok " if r.passed else ("ERR" if r.error else "bad")
        print(f"  [{done:>3}/{len(suite.cases)}] {mark} {r.case_id}{' (cached)' if r.cached else ''}",
              file=sys.stderr, flush=True)

    results = run_suite(suite, template, model, judge=judge, workers=args.workers, on_result=progress)
    store = Store(args.db)
    run_id = store.add_run(label=args.label, suite=suite.name, prompt_file=args.prompt,
                           prompt_hash=prompt_hash(template), provider=args.provider,
                           model=args.model, params=model.identity()["params"], results=results)
    store.close()
    n = len(results)
    ok = sum(r.passed for r in results)
    errs = sum(1 for r in results if r.error)
    print(f"run {run_id} '{args.label}': {ok}/{n} passed ({100 * ok / n:.0f}%), "
          f"mean score {sum(r.score for r in results) / n:.2f}, {errs} errors")
    return 1 if errs and not args.allow_errors else 0


def _load(store: Store, ref: str):
    info = store.find_run(ref)
    return info, store.results(info.id)


def _print_comparison(la: str, lb: str, c: Comparison) -> None:
    print(f"{la} -> {lb}: {c.verdict.upper()}")
    print(f"  pass rate {100 * c.pass_a:.0f}% -> {100 * c.pass_b:.0f}% on {c.n} paired cases")
    print(f"  worse in {c.only_a}, better in {c.only_b}, McNemar exact p = {c.p_value:.3f}")
    print(f"  mean score change {c.score_b - c.score_a:+.3f} "
          f"(95% bootstrap {c.ci[0]:+.3f} to {c.ci[1]:+.3f})")
    if c.critical_regressions:
        print(f"  critical cases that regressed: {', '.join(c.critical_regressions)}")
    if c.skipped:
        print(f"  left out (error or missing): {', '.join(c.skipped)}")
    for ch in c.changes:
        print(f"  {ch.kind:<11} {ch.case_id}")


def cmd_compare(args: argparse.Namespace) -> int:
    store = Store(args.db)
    ia, ra = _load(store, args.baseline)
    ib, rb = _load(store, args.candidate)
    store.close()
    if ia.suite != ib.suite:
        print(f"error: suites differ ({ia.suite} vs {ib.suite})", file=sys.stderr)
        return 2
    c = compare(ra, rb, alpha=args.alpha, allow_errors=args.allow_errors)
    _print_comparison(ia.label, ib.label, c)
    return 1 if c.gate_failed else 0


def cmd_report(args: argparse.Namespace) -> int:
    store = Store(args.db)
    runs = [_load(store, ref) for ref in args.run]
    comps = []
    for pair in args.compare:
        a, _, b = pair.partition(":")
        (ia, ra), (ib, rb) = _load(store, a), _load(store, b)
        comps.append((ia.label, ib.label, compare(ra, rb, allow_errors=True)))
    store.close()
    html = render_report(args.title, runs, comps, notes=args.notes)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(html) // 1024} KB)")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    store = Store(args.db)
    for r in store.runs():
        res = store.results(r.id)
        ok = sum(x.passed for x in res)
        print(f"{r.id:>3}  {r.label:<24} {r.suite:<14} {r.model:<26} {ok}/{len(res)}")
    store.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="llmeval", description=__doc__)
    p.add_argument("--db", default="llmeval.db", help="SQLite file with runs (default: llmeval.db)")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run a suite with a prompt against a model and store the result")
    r.add_argument("--suite", required=True)
    r.add_argument("--prompt", required=True)
    r.add_argument("--provider", default="gemini", choices=["gemini", "openai-compat"])
    r.add_argument("--model", required=True)
    r.add_argument("--label", required=True)
    r.add_argument("--param", action="append", default=[], help="key=value, e.g. temperature=0")
    r.add_argument("--base-url", help="for openai-compat (Groq, Ollama, ...)")
    r.add_argument("--min-interval", type=float, help="seconds between calls (free-tier rate limits)")
    r.add_argument("--workers", type=int, default=1)
    r.add_argument("--judge-provider", choices=["gemini", "openai-compat"])
    r.add_argument("--judge-model", help="model that grades llm_judge cases")
    r.add_argument("--cache-dir", default=".cache")
    r.add_argument("--recordings", default="recordings", help="committed responses, read first")
    r.add_argument("--record", action="store_true", help="write new answers into the recordings dir")
    r.add_argument("--replay", action="store_true", help="never call a model; a miss is an error")
    r.add_argument("--allow-errors", action="store_true")
    r.set_defaults(fn=cmd_run)

    c = sub.add_parser("compare", help="compare two runs; exit 1 if the candidate regressed")
    c.add_argument("baseline", help="run id or label")
    c.add_argument("candidate", help="run id or label")
    c.add_argument("--alpha", type=float, default=0.05)
    c.add_argument("--allow-errors", action="store_true")
    c.set_defaults(fn=cmd_compare)

    g = sub.add_parser("report", help="write a static HTML report")
    g.add_argument("--run", action="append", required=True, help="run id or label (repeatable)")
    g.add_argument("--compare", action="append", default=[], help="BASELINE:CANDIDATE (repeatable)")
    g.add_argument("--title", default="LLM evaluation report")
    g.add_argument("--notes", default="")
    g.add_argument("--out", default="out/report.html")
    g.set_defaults(fn=cmd_report)

    li = sub.add_parser("list", help="list stored runs")
    li.set_defaults(fn=cmd_list)
    return p


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except (SuiteError, ProviderError, KeyError, ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
