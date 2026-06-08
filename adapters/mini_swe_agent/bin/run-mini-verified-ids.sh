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

IDS_FILE="${1:-$BENCH_HOME/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt}"
WORKERS="${2:-1}"
MODEL="${3:-${MSWEA_MODEL:-openai/DeepSeek-V4-Flash}}"

IDS_BASENAME="${IDS_FILE:t:r}"
MODEL_SLUG="$(printf '%s' "$MODEL" | LC_ALL=C tr -c 'A-Za-z0-9_.-' '_' | sed 's/_$//')"
RUN_ID="${RUN_ID:-mini_swe_agent__swebench_verified__ids-${IDS_BASENAME}__model-${MODEL_SLUG}}"
DATASET_DIR="$BENCH_HOME/datasets/benchmarks/swebench_verified/subsets/${IDS_BASENAME}"
OUT_DIR="${OUT_DIR:-$BENCH_HOME/experiments/swebench_verified/mini_swe_agent/$MODEL_SLUG/$RUN_ID}"
mkdir -p "$OUT_DIR"

python "$AGENT_HOME/bin/make_verified_dataset_from_ids.py" "$IDS_FILE" "$DATASET_DIR"
python - "$OUT_DIR/run_meta.json" "$RUN_ID" "$IDS_FILE" "$DATASET_DIR" "$MODEL" "$WORKERS" <<'PY'
import json
import sys
from datetime import datetime

path, run_id, ids_file, dataset_dir, model, workers = sys.argv[1:]
metadata = {
    "run_id": run_id,
    "agent": "mini_swe_agent",
    "benchmark": "swebench_verified",
    "id_list_path": ids_file,
    "dataset_dir": dataset_dir,
    "model": model,
    "workers": int(workers),
    "created_at": datetime.now().isoformat(timespec="seconds"),
}
open(path, "w").write(json.dumps(metadata, indent=2) + "\n")
PY

echo
echo "mini-SWE-agent Verified ids run"
echo "run id: $RUN_ID"
echo "ids: $IDS_FILE"
echo "dataset: $DATASET_DIR"
echo "workers: $WORKERS"
echo "model: $MODEL"
echo "output: $OUT_DIR"
echo "mini log: $OUT_DIR/minisweagent.log"
echo "console log: $OUT_DIR/console.log"
echo

conda run --no-capture-output -n repomem mini-extra swebench \
  --subset "$DATASET_DIR" \
  --split test \
  --workers "$WORKERS" \
  -m "$MODEL" \
  -c swebench.yaml \
  --environment-class docker \
  -o "$OUT_DIR" 2>&1 | tee "$OUT_DIR/console.log"
