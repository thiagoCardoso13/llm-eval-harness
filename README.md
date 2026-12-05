# LLM Evaluation Harness

[![CI](https://github.com/thiagoCardoso13/llm-eval-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/thiagoCardoso13/llm-eval-harness/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-blue)

A prompt is code, so it needs tests. This is a small framework that runs a prompt against a model on a
dataset with known answers, scores every answer, stores the runs, and **compares two runs with statistics
instead of eyeballing**, failing the build when quality drops.

**[Read the live report](https://thiagocardoso13.github.io/llm-eval-harness/)** (real Gemini runs, three prompt versions, four suites).

![A regression caught by the gate](docs/demo.gif)

## Why it exists

Changing a prompt or a model "feels" better until it silently breaks something. Two questions matter:
*did it get worse?* and *is that difference real or noise?* On 36 cases a 100% to 94% change is two
answers, and the report says plainly that it is not significant. Dropping from 100% to 0% is.

## Try it offline (no key, no network)

Every model answer from the real runs is committed in `recordings/`, so all numbers reproduce exactly.

```bash
pip install -e .
LLMEVAL_REPLAY=1 scripts/run_matrix.sh      # re-scores every recorded answer
llmeval compare 3.5-flash-lite/triage/v1 3.5-flash-lite/triage/v3   # exit code 1: regression
scripts/build_report.sh                     # writes docs/index.html
```

```
3.5-flash-lite/triage/v1 -> 3.5-flash-lite/triage/v3: REGRESSION
  pass rate 100% -> 0% on 36 paired cases
  worse in 36, better in 0, McNemar exact p = 0.000
  critical cases that regressed: t03, t05, t12, t23, t25, t32
```

## Evaluate your own prompt

1. Write a suite: a YAML file with cases and a scorer (see `suites/`).
2. Write a prompt template with `{{variables}}` (see `prompts/`).
3. Get a free key from Google AI Studio, put it in `.env` as `GOOGLE_API_KEY=` (see `.env.example`), then:

```bash
llmeval run --suite suites/triage.yaml --prompt prompts/triage.v1.txt \
  --model gemini-3.5-flash-lite --label v1 --min-interval 2
llmeval run --suite suites/triage.yaml --prompt prompts/triage.v2.txt \
  --model gemini-3.5-flash-lite --label v2 --min-interval 2
llmeval compare v1 v2        # exits 1 if v2 is a significant regression
llmeval report --run v1 --run v2 --compare v1:v2 --out out/report.html
```

Any OpenAI-compatible server works too (`--provider openai-compat --base-url ...`): Groq, Ollama, vLLM.

## How it works

```
suite.yaml + prompt + model -> runner -> (cache / recordings) -> provider
                                  |
                       scorers: score 0..1 and pass/fail per case
                                  |
                          SQLite run store
                                  |
        compare A vs B, paired by case id: McNemar exact + bootstrap -> verdict -> exit code
                                  |
                          static HTML report
```

| Scorer | Checks |
|---|---|
| `exact`, `contains`, `regex` | text answers |
| `numeric` | last number in the answer, with tolerance |
| `json_fields` | JSON keys match (tolerates a markdown fence), partial credit per key |
| `constraints` | word count, case, bullets, lines, keywords, valid JSON and keys (IFEval style) |
| `llm_judge` | a judge model grades against a per-case rubric, 1 to 5 |

## Design decisions

**1. Paired statistics, not averages.** Both runs answer the same cases, so only the cases where they
disagree carry information. The gate uses McNemar's exact test on those, plus a seeded bootstrap
interval on the score difference. One flipped case never fails the build; a real drop does.

**2. A case can be critical.** A case tagged `critical` that goes from pass to fail fails the gate even
when the overall change is not significant. The compromised-account message must stay urgent, whatever
the average does.

**3. Reproducible by construction.** The cache key is the hash of provider, model, parameters and the
rendered prompt. `recordings/` holds committed answers and `LLMEVAL_REPLAY=1` turns a missing one into an
error, so CI re-scores everything with no key and no network, and the committed report must match what
the replay produces.

**4. Errors are not failures.** A 503 or a quota error is recorded as an error, left out of the
statistics and makes the comparison `invalid`, instead of counting as a wrong answer. This happened for
real (below).

**5. The core is pure.** Scorers, comparison and report take plain data. Only providers touch the
network, and they are tested against a local fake server, including retries on 503.

## What the real runs showed

- A prompt that asks for no JSON (`triage.v3`) drops triage from 100% to 0%: caught, with the six critical
  cases listed.
- A few-shot prompt (`triage.v2`) did **not** beat the plain one: 100% to 94%, two cases, p = 0.5.
  The tool says "no significant change", not "worse".
- Asking for the answer only (`math.v2`) cost one problem out of 25 on a small model: not significant.
- Summaries with an eight-word limit fail the judge's rubric (0 of 10) where the plain prompt passes 9.
- The other model, `gemini-3.1-flash-lite`, is 89% on triage against 100%: four cases.

## Limits (said plainly)

- Small datasets: 10 to 36 cases per suite. The report prints Wilson and bootstrap intervals, and most
  prompt-to-prompt differences here are inside the noise. Prompt v3 and the short-summary prompt are
  deliberately bad, to show the gate working.
- The judge suite covers one model: the judge's free daily quota ran out before the second model could be
  graded, which is exactly the case the `invalid` verdict exists for. The judge is a single model and has
  its own biases; its verdicts are stored but not cross-checked.
- Temperature 0 is not perfectly deterministic on hosted models; the committed recordings are what makes
  the numbers reproducible, not the API.
- No cost tracking in money, only tokens and latency.

## Tech stack

Python 3.12 (standard library for HTTP and statistics) · PyYAML · SQLite · pytest · ruff · GitHub Actions ·
GitHub Pages · Gemini free tier

## Project layout

```
src/llmeval/    scorers, suite loader, runner, cache, store, compare, report, CLI, providers/
suites/         YAML datasets (generated by scripts/make_*.py from hand-labelled tables)
prompts/        prompt templates, versioned by file name
recordings/     committed model answers (the offline proof)
scripts/        run_matrix.sh, build_report.sh, dataset generators
docs/           PLAN.md and the published report (index.html)
```
