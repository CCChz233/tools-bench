#!/usr/bin/env zsh
set -euo pipefail

export BENCH_HOME="${BENCH_HOME:-$HOME/bench}"
export HF_HOME="${HF_HOME:-$BENCH_HOME/datasets/benchmarks/cache/hf}"
export HF_DATASETS_CACHE="${HF_DATASETS_CACHE:-$HF_HOME/datasets}"
export HUGGINGFACE_HUB_CACHE="${HUGGINGFACE_HUB_CACHE:-$HF_HOME/hub}"

AGENT_HOME="${AGENT_HOME:-$BENCH_HOME/adapters/mini_swe_agent}"

conda run --no-capture-output -n repomem python "$AGENT_HOME/internal/multi_swe/download_multi_swe_mini.py"
conda run --no-capture-output -n repomem python "$AGENT_HOME/internal/multi_swe/index_multi_swe_mini.py"
conda run --no-capture-output -n repomem python "$AGENT_HOME/internal/multi_swe/write_multi_swe_eval_config.py"

echo
echo "Multi-SWE-bench mini prepared."
echo "dataset: $BENCH_HOME/datasets/benchmarks/multi_swe_mini/full/train.jsonl"
echo "ids: $BENCH_HOME/datasets/benchmarks/multi_swe_mini/ids/multi_swe_mini_all_ids.txt"
echo "config: $BENCH_HOME/evals/multi_swe_mini/mini_swe_agent/default/config.json"
