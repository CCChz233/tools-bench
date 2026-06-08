#!/usr/bin/env zsh
set -euo pipefail

export BENCH_HOME="${BENCH_HOME:-$HOME/bench}"
export TOOLS="${TOOLS:-loc_agent}"
export TOOL_MODE="${TOOL_MODE:-available_cli}"

IDS_FILE="${1:-$BENCH_HOME/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt}"
MODEL="${2:-${MSWEA_MODEL:-openai/DeepSeek-V4-Flash}}"
IDS_BASENAME="${IDS_FILE:t:r}"
MODEL_SLUG="$(printf '%s' "$MODEL" | LC_ALL=C tr -c 'A-Za-z0-9_.-' '_' | sed 's/_$//')"

export RUN_ID="${RUN_ID:-mini_swe_agent_locagent__swebench_verified__ids-${IDS_BASENAME}__model-${MODEL_SLUG}}"
export OUT_DIR="${OUT_DIR:-$BENCH_HOME/experiments/swebench_verified/mini_swe_agent_locagent/$MODEL_SLUG/$RUN_ID}"
export EVAL_DIR="${EVAL_DIR:-$BENCH_HOME/evals/swebench_verified/mini_swe_agent_locagent/$MODEL_SLUG/$RUN_ID}"

exec "$BENCH_HOME/adapters/mini_swe_agent/bin/run-mini-verified-ids-with-tools.sh" "$IDS_FILE" "$MODEL"
