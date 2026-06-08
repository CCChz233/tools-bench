#!/usr/bin/env zsh
set -euo pipefail

export BENCH_HOME="${BENCH_HOME:-$HOME/bench}"

CONFIG="$BENCH_HOME/evals/multi_swe_mini/mini_swe_agent/default/config.json"
DATASET="$BENCH_HOME/datasets/benchmarks/multi_swe_mini/full/train.jsonl"
PREDICTIONS="$BENCH_HOME/evals/multi_swe_mini/mini_swe_agent/default/predictions.jsonl"
LOG_DIR="$BENCH_HOME/evals/multi_swe_mini/mini_swe_agent/default/logs"
CONSOLE_LOG="$LOG_DIR/console.log"

if [[ ! -f "$DATASET" ]]; then
  echo "missing dataset: $DATASET" >&2
  echo "run: $BENCH_HOME/adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini.sh" >&2
  exit 1
fi

if [[ ! -f "$PREDICTIONS" ]]; then
  echo "missing predictions: $PREDICTIONS" >&2
  echo "write or convert predictions before running evaluation." >&2
  exit 1
fi

mkdir -p "$LOG_DIR"

if command -v conda >/dev/null 2>&1; then
  eval "$(conda shell.zsh hook)"
  conda activate repomem
fi

echo "Multi-SWE-bench mini evaluation"
echo "config: $CONFIG"
echo "dataset: $DATASET"
echo "predictions: $PREDICTIONS"
echo "console log: $CONSOLE_LOG"
echo

python -u -m multi_swe_bench.harness.run_evaluation \
  --config "$CONFIG" 2>&1 | tee "$CONSOLE_LOG"
