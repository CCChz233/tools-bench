#!/usr/bin/env zsh
set -euo pipefail

export BENCH_HOME="${BENCH_HOME:-$HOME/bench}"
export HF_HOME="${HF_HOME:-$BENCH_HOME/datasets/benchmarks/cache/hf}"
export HF_DATASETS_CACHE="${HF_DATASETS_CACHE:-$HF_HOME/datasets}"
export HUGGINGFACE_HUB_CACHE="${HUGGINGFACE_HUB_CACHE:-$HF_HOME/hub}"

AGENT_HOME="${AGENT_HOME:-$BENCH_HOME/adapters/mini_swe_agent}"
LOCAL_ENV="$AGENT_HOME/config/.env"
if [[ -f "$LOCAL_ENV" ]]; then
  source "$LOCAL_ENV"
fi

MODEL="${1:-${MSWEA_MODEL:-anthropic/claude-sonnet-4-5-20250929}}"
OUT_DIR="$BENCH_HOME/experiments/swebench_verified/mini_swe_agent/manual/mini-real"
mkdir -p "$OUT_DIR"

conda run --no-capture-output -n repomem mini-extra swebench-single \
  --subset "$BENCH_HOME/datasets/benchmarks/swebench_verified/subsets/verified_astropy_12907" \
  --split test \
  -i astropy__astropy-12907 \
  -m "$MODEL" \
  -c swebench.yaml \
  --environment-class docker \
  -y \
  --exit-immediately \
  -o "$OUT_DIR/astropy__astropy-12907.traj.json"
