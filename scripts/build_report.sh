#!/usr/bin/env bash
# Builds docs/index.html (the public report) from llmeval.db. Run scripts/run_matrix.sh first.
set -eu
cd "$(dirname "$0")/.."
M=3.5-flash-lite
args=()
for s in triage:v1,v2,v3 math:v1,v2 instructions:v1,v2 summaries:v1,v2; do
  suite=${s%%:*}
  for v in $(echo "${s##*:}" | tr ',' ' '); do args+=(--run "$M/$suite/$v"); done
done
for s in triage math instructions; do args+=(--run "3.1-flash-lite/$s/v1"); done
llmeval --db "${DB:-llmeval.db}" report "${args[@]}" \
  --compare "$M/triage/v1:$M/triage/v2" --compare "$M/triage/v1:$M/triage/v3" \
  --compare "$M/math/v1:$M/math/v2" --compare "$M/instructions/v1:$M/instructions/v2" \
  --compare "$M/summaries/v1:$M/summaries/v2" --compare "$M/triage/v1:3.1-flash-lite/triage/v1" \
  --title "LLM evaluation report" \
  --notes "Real runs on the Gemini free tier, temperature 0. Answers are recorded in the repository, so every number can be reproduced offline. Prompt v3 and the summaries v2 prompt are deliberately worse, to show the gate catching a regression. Summaries are graded by a judge model (gemini-3.5-flash); its free quota ended before the second model could be graded, so that suite covers one model." \
  --out docs/index.html
