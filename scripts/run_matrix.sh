#!/usr/bin/env bash
# Runs every suite x prompt version x model and records the answers in recordings/.
# Needs GOOGLE_API_KEY in .env. With LLMEVAL_REPLAY=1 it only replays recordings (no key, no network).
set -u
cd "$(dirname "$0")/.."
DB=${DB:-llmeval.db}
rm -f "$DB"
MODELS=${MODELS:-"gemini-3.5-flash-lite gemini-3.1-flash-lite"}
JUDGE=${JUDGE:-gemini-3.5-flash}
FLAGS="--min-interval 2 --allow-errors"
[ "${LLMEVAL_REPLAY:-0}" = "1" ] && FLAGS="--replay --allow-errors" || FLAGS="$FLAGS --record"
first=1
for model in $MODELS; do
  short=${model#gemini-}
  for pair in triage:v1 triage:v2 triage:v3 math:v1 math:v2 instructions:v1 instructions:v2 summaries:v1 summaries:v2; do
    suite=${pair%%:*}; ver=${pair##*:}
    # The judge's free daily quota ran out before the second model was graded, so summaries
    # (the only judged suite) are reported for the first model only.
    [ "$suite" = summaries ] && [ $first = 0 ] && continue
    extra="--param max_tokens=512"
    [ "$suite" = math ] && extra="--param max_tokens=1024"
    [ "$suite" = summaries ] && extra="$extra --judge-model $JUDGE"
    llmeval --db "$DB" run --suite suites/$suite.yaml --prompt prompts/$suite.$ver.txt \
      --model "$model" --label "$short/$suite/$ver" $extra $FLAGS 2>/dev/null | tail -1
  done
  first=0
done
