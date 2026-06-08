#!/usr/bin/env zsh
set -euo pipefail

export BENCH_HOME="${BENCH_HOME:-$HOME/bench}"

CONFIG="$BENCH_HOME/evals/multi_swe_mini/mini_swe_agent/smoke_1/config.json"
DATASET="$BENCH_HOME/datasets/benchmarks/multi_swe_mini/subsets/multi_swe_mini_smoke_1/train.jsonl"
PREDICTIONS="$BENCH_HOME/evals/multi_swe_mini/mini_swe_agent/smoke_1/gold_predictions.jsonl"
LOG_DIR="$BENCH_HOME/evals/multi_swe_mini/mini_swe_agent/smoke_1/logs"
CONSOLE_LOG="$LOG_DIR/console.log"

if [[ ! -f "$DATASET" ]]; then
  echo "missing smoke dataset: $DATASET" >&2
  exit 1
fi

if [[ ! -f "$PREDICTIONS" ]]; then
  echo "missing smoke gold prediction: $PREDICTIONS" >&2
  exit 1
fi

mkdir -p "$LOG_DIR"

if command -v conda >/dev/null 2>&1; then
  eval "$(conda shell.zsh hook)"
  conda activate repomem
fi

echo "Multi-SWE-bench mini gold smoke"
echo "config: $CONFIG"
echo "dataset: $DATASET"
echo "prediction: $PREDICTIONS"
echo "console log: $CONSOLE_LOG"
echo

python -u -m multi_swe_bench.harness.run_evaluation \
  --config "$CONFIG" 2>&1 | tee "$CONSOLE_LOG"
