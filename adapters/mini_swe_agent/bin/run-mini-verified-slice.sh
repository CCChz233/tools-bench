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

SLICE="${1:-0:5}"
WORKERS="${2:-1}"
MODEL="${3:-${MSWEA_MODEL:-openai/DeepSeek-V4-Flash}}"
SLICE_SLUG="${SLICE//:/_}"
MODEL_SLUG="$(printf '%s' "$MODEL" | LC_ALL=C tr -c 'A-Za-z0-9_.-' '_' | sed 's/_$//')"
RUN_ID="${RUN_ID:-mini_swe_agent__swebench_verified__slice-${SLICE_SLUG}__model-${MODEL_SLUG}}"
OUT_DIR="${OUT_DIR:-$BENCH_HOME/experiments/swebench_verified/mini_swe_agent/$MODEL_SLUG/$RUN_ID}"
mkdir -p "$OUT_DIR"
python - "$OUT_DIR/run_meta.json" "$RUN_ID" "$SLICE" "$MODEL" "$WORKERS" <<'PY'
import json
import sys
from datetime import datetime

path, run_id, slice_value, model, workers = sys.argv[1:]
metadata = {
    "run_id": run_id,
    "agent": "mini_swe_agent",
    "benchmark": "swebench_verified",
    "slice": slice_value,
    "dataset_dir": "datasets/benchmarks/swebench_verified/full",
    "model": model,
    "workers": int(workers),
    "created_at": datetime.now().isoformat(timespec="seconds"),
}
open(path, "w").write(json.dumps(metadata, indent=2) + "\n")
PY

echo "mini-SWE-agent Verified slice run"
echo "run id: $RUN_ID"
echo "slice: $SLICE"
echo "workers: $WORKERS"
echo "model: $MODEL"
echo "output: $OUT_DIR"
echo "mini log: $OUT_DIR/minisweagent.log"
echo "console log: $OUT_DIR/console.log"
echo

conda run --no-capture-output -n repomem mini-extra swebench \
  --subset "$BENCH_HOME/datasets/benchmarks/swebench_verified/full" \
  --split test \
  --slice "$SLICE" \
  --workers "$WORKERS" \
  -m "$MODEL" \
  -c swebench.yaml \
  --environment-class docker \
  -o "$OUT_DIR" 2>&1 | tee "$OUT_DIR/console.log"
