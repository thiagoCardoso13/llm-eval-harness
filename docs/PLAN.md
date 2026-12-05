# LLM Evaluation Harness: Project Plan

Working name: `llm-eval-harness` (CLI: `llmeval`).

## 1. Problem

Changing a prompt or a model "feels" better until it silently breaks something. A prompt is code, so it
needs tests: a dataset with known answers, a score, and a gate that fails when quality drops. This
project is a small framework for that: run a prompt against a model on a dataset, score every answer,
store the results, and compare two runs with statistics instead of eyeballing.

## 2. What a visitor can do

1. Read a public report (GitHub Pages) from real runs: two Gemini models, three prompt versions, three suites.
2. See a regression caught: a worse prompt makes the gate fail, with the exact cases that changed.
3. Run it offline: recorded model responses are committed, so every number can be reproduced without a key.
4. Evaluate their own prompt: one YAML suite, one prompt file, one command.

## 3. Scope

**In:** suites (YAML), prompt templates, providers (Gemini, any OpenAI-compatible API, a scripted mock),
scorers (exact, contains, regex, numeric, JSON fields, constraints, LLM judge), SQLite run store, response
cache and replay, paired comparison (McNemar exact test, bootstrap interval), regression gate with exit
code, static HTML report, CI.

**Out:** a hosted service, a UI with login, fine-tuning, agent/tool-use evals, paid providers (everything
here runs on free tiers; no key is committed).

## 4. Design

```
suite.yaml + prompt.vN.txt + provider/model
        |
     runner  --(cache / replay)-->  provider  ->  answer, tokens, latency
        |
     scorers  ->  score 0..1 + pass/fail + details per case
        |
     SQLite store (runs, results)
        |
  compare A vs B (paired by case id) -> McNemar + bootstrap -> verdict -> exit code
        |
  static HTML report
```

- **Pure core.** Scorers, comparison and report take plain data, no network. Providers are the only
  part that talks to a model.
- **Cache key** = hash of provider, model, parameters and the rendered prompt. Same input, same answer, free rerun.
  `recordings/` holds committed cache entries; `LLMEVAL_REPLAY=1` makes a missing entry an error, so CI never calls a model.
- **Pairing.** Both runs answer the same cases, so the comparison is paired: only cases where the two
  runs disagree carry information. McNemar's exact test on those, a seeded bootstrap for the score difference.
- **Gate.** Fails when the drop is statistically significant, or when any case tagged `critical` went from pass to fail.
- **Honest numbers.** A small dataset has wide intervals; the report prints them and the README says so.

## 5. Stack

Python 3.12, standard library for HTTP and statistics, PyYAML, SQLite, pytest, ruff, GitHub Actions, GitHub Pages.

## 6. Datasets

| Suite | Cases | Scorer | Tests |
|---|---|---|---|
| `triage` | support messages in English and Spanish | JSON fields (category, urgency) | classification, structured output |
| `math` | word problems | numeric with tolerance | reasoning |
| `instructions` | verifiable constraints (word count, case, keywords, JSON) | constraints | instruction following |
| `summaries` | short texts | LLM judge with a rubric | open-ended quality |

Labels are written by hand; computed answers are checked by a script.

## 7. Milestones

1. Core: models, suites, scorers, store, runner, cache. Tests.
2. Providers: mock, Gemini, OpenAI-compatible (tested against a local fake server).
3. Compare, gate, report. Tests, including the statistics against known values.
4. Suites and prompt versions; real runs recorded.
5. CI, README with GIF, GitHub Pages report, portfolio, LinkedIn.

## 8. Risks

- Free-tier quota and 503s: throttling, retries, cache, fallback model.
- A tiny dataset overstating differences: report intervals, state limits.
- Judge bias: the judge is a different, fixed model and its verdicts are stored; it is used for one suite only.
