#!/usr/bin/env zsh
set -euo pipefail

export BENCH_HOME="${BENCH_HOME:-$HOME/bench}"
export HF_HOME="${HF_HOME:-$BENCH_HOME/datasets/benchmarks/cache/hf}"
export HF_DATASETS_CACHE="${HF_DATASETS_CACHE:-$HF_HOME/datasets}"
export HUGGINGFACE_HUB_CACHE="${HUGGINGFACE_HUB_CACHE:-$HF_HOME/hub}"
export MPLCONFIGDIR="${MPLCONFIGDIR:-$BENCH_HOME/datasets/repos/matplotlib}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export TOKENIZERS_PARALLELISM="${TOKENIZERS_PARALLELISM:-false}"

ADAPTER_HOME="$BENCH_HOME/adapters/tools/loc_agent"
AGENT_HOME="$BENCH_HOME/tools/loc_agent/source"
LOCAL_ENV="$ADAPTER_HOME/config/.env"
FALLBACK_ENV="$BENCH_HOME/adapters/mini_swe_agent/config/.env"
if [[ -f "$LOCAL_ENV" ]]; then
  source "$LOCAL_ENV"
elif [[ -f "$FALLBACK_ENV" ]]; then
  source "$FALLBACK_ENV"
fi

IDS_FILE="${1:-$BENCH_HOME/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt}"
MODEL="${2:-${LOCAGENT_MODEL:-${MSWEA_MODEL:-openai/DeepSeek-V4-Flash}}}"
DATASET="${LOCAGENT_DATASET:-SWE-bench/SWE-bench_Verified}"
SPLIT="${LOCAGENT_SPLIT:-test}"
CONDA_ENV="${LOCAGENT_CONDA_ENV:-locagent}"
NUM_PROCESSES="${LOCAGENT_NUM_PROCESSES:-1}"
NUM_SAMPLES="${LOCAGENT_NUM_SAMPLES:-2}"
TIMEOUT="${LOCAGENT_TIMEOUT:-900}"
USE_FUNCTION_CALLING="${LOCAGENT_USE_FUNCTION_CALLING:-1}"
SIMPLE_DESC="${LOCAGENT_SIMPLE_DESC:-1}"
INDEX_ROOT="${LOCAGENT_INDEX_ROOT:-$BENCH_HOME/datasets/repos/loc_agent/indexes}"

conda run --no-capture-output -n "$CONDA_ENV" python - <<'PY'
import httpx
from packaging.version import Version

if Version(httpx.__version__) >= Version("0.28"):
    raise SystemExit(
        f"LocAgent requires httpx<0.28 with its pinned OpenAI/LiteLLM stack; "
        f"current httpx={httpx.__version__}. Run: "
        "conda run --no-capture-output -n locagent python -m pip install 'httpx==0.27.2'"
    )
PY

IDS_BASENAME="${IDS_FILE:t:r}"
MODEL_SLUG="$(printf '%s' "$MODEL" | LC_ALL=C tr -c 'A-Za-z0-9_.-' '_' | sed 's/_$//')"
RUN_ID="${RUN_ID:-loc_agent__swebench_verified__ids-${IDS_BASENAME}__model-${MODEL_SLUG}}"
OUT_DIR="${OUT_DIR:-$BENCH_HOME/experiments/swebench_verified/loc_agent/$MODEL_SLUG/$RUN_ID}"
EVAL_DIR="${EVAL_DIR:-$BENCH_HOME/evals/swebench_verified/loc_agent/$MODEL_SLUG/$RUN_ID}"
USED_LIST="$OUT_DIR/selected_ids.toml"
mkdir -p "$MPLCONFIGDIR"

export PYTHONPATH="$AGENT_HOME:${PYTHONPATH:-}"
DATASET_NAME="${DATASET:t}"
export GRAPH_INDEX_DIR="${GRAPH_INDEX_DIR:-$INDEX_ROOT/$DATASET_NAME/graph_index_v2.3}"
export BM25_INDEX_DIR="${BM25_INDEX_DIR:-$INDEX_ROOT/$DATASET_NAME/BM25_index}"

MISSING_INDEXES=0
while IFS= read -r INSTANCE_ID; do
  [[ -z "$INSTANCE_ID" || "$INSTANCE_ID" == \#* ]] && continue
  if [[ ! -f "$GRAPH_INDEX_DIR/$INSTANCE_ID.pkl" ]]; then
    echo "missing graph index: $GRAPH_INDEX_DIR/$INSTANCE_ID.pkl"
    MISSING_INDEXES=1
  fi
  if [[ ! -d "$BM25_INDEX_DIR/$INSTANCE_ID" ]]; then
    echo "missing BM25 index: $BM25_INDEX_DIR/$INSTANCE_ID"
    MISSING_INDEXES=1
  fi
done < "$IDS_FILE"

if [[ "$MISSING_INDEXES" != "0" ]]; then
  echo
  echo "Prepare LocAgent indexes first:"
  echo "$ADAPTER_HOME/swebench_verified/prepare-indexes.sh $IDS_FILE"
  exit 2
fi

mkdir -p "$OUT_DIR" "$EVAL_DIR"
python - "$IDS_FILE" "$USED_LIST" <<'PY'
import json
import sys
from pathlib import Path

ids_path = Path(sys.argv[1]).expanduser().resolve()
out_path = Path(sys.argv[2]).expanduser().resolve()
ids = [
    line.strip()
    for line in ids_path.read_text().splitlines()
    if line.strip() and not line.strip().startswith("#")
]
if not ids:
    raise SystemExit(f"no ids found in {ids_path}")
body = "selected_ids = [\n" + "".join(f"  {json.dumps(item)},\n" for item in ids) + "]\n"
out_path.write_text(body)
print("ids:", len(ids))
print("used_list:", out_path)
PY

python - "$OUT_DIR/run_meta.json" "$RUN_ID" "$IDS_FILE" "$MODEL" "$DATASET" "$SPLIT" "$GRAPH_INDEX_DIR" "$BM25_INDEX_DIR" <<'PY'
import json
import sys
from datetime import datetime

path, run_id, ids_file, model, dataset, split, graph_index_dir, bm25_index_dir = sys.argv[1:]
metadata = {
    "run_id": run_id,
    "agent": "loc_agent",
    "benchmark": "swebench_verified",
    "id_list_path": ids_file,
    "model": model,
    "dataset": dataset,
    "split": split,
    "graph_index_dir": graph_index_dir,
    "bm25_index_dir": bm25_index_dir,
    "output_type": "localization",
    "created_at": datetime.now().isoformat(timespec="seconds"),
}
open(path, "w").write(json.dumps(metadata, indent=2) + "\n")
PY

echo
echo "LocAgent SWE-bench Verified run"
echo "run id: $RUN_ID"
echo "ids: $IDS_FILE"
echo "dataset: $DATASET"
echo "model: $MODEL"
echo "output: $OUT_DIR"
echo "eval: $EVAL_DIR"
echo

ARGS=(
  auto_search_main.py
  --dataset "$DATASET"
  --split "$SPLIT"
  --model "$MODEL"
  --localize
  --merge
  --output_folder "$OUT_DIR/location"
  --used_list "$USED_LIST"
  --num_processes "$NUM_PROCESSES"
  --num_samples "$NUM_SAMPLES"
  --timeout "$TIMEOUT"
)
if [[ "$USE_FUNCTION_CALLING" == "1" ]]; then
  ARGS+=(--use_function_calling)
fi
if [[ "$SIMPLE_DESC" == "1" ]]; then
  ARGS+=(--simple_desc)
fi

cd "$AGENT_HOME"
conda run --no-capture-output -n "$CONDA_ENV" python "${ARGS[@]}"

MERGED="$OUT_DIR/location/merged_loc_outputs_mrr.jsonl"
RAW="$OUT_DIR/location/loc_outputs.jsonl"
if [[ -f "$MERGED" ]]; then
  NORMALIZE_INPUT="$MERGED"
else
  NORMALIZE_INPUT="$RAW"
fi

python "$ADAPTER_HOME/swebench_verified/normalize_predictions.py" \
  "$NORMALIZE_INPUT" \
  "$EVAL_DIR/localization_predictions.jsonl" \
  "$MODEL"

echo
echo "normalized localization predictions: $EVAL_DIR/localization_predictions.jsonl"
