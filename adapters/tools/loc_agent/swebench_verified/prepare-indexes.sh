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
DATASET="${LOCAGENT_DATASET:-SWE-bench/SWE-bench_Verified}"
SPLIT="${LOCAGENT_SPLIT:-test}"
CONDA_ENV="${LOCAGENT_CONDA_ENV:-locagent}"
NUM_PROCESSES="${LOCAGENT_INDEX_NUM_PROCESSES:-4}"
INDEX_ROOT="${LOCAGENT_INDEX_ROOT:-$BENCH_HOME/datasets/repos/loc_agent/indexes}"
REPO_CACHE="${LOCAGENT_REPO_CACHE:-$BENCH_HOME/datasets/repos/loc_agent/repos}"
DOWNLOAD_REPOS="${LOCAGENT_DOWNLOAD_REPOS:-1}"

IDS_BASENAME="${IDS_FILE:t:r}"
RUN_DIR="$BENCH_HOME/experiments/swebench_verified/loc_agent/index_prep/$IDS_BASENAME"
IDS_JSON="$RUN_DIR/ids.json"
mkdir -p "$RUN_DIR" "$INDEX_ROOT" "$REPO_CACHE" "$MPLCONFIGDIR"

python - "$IDS_FILE" "$IDS_JSON" <<'PY'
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
out_path.write_text(json.dumps(ids, indent=2) + "\n")
print("ids:", len(ids))
print("ids_json:", out_path)
PY

export PYTHONPATH="$AGENT_HOME:${PYTHONPATH:-}"
DATASET_NAME="${DATASET:t}"
export GRAPH_INDEX_DIR="$INDEX_ROOT/$DATASET_NAME/graph_index_v2.3"
export BM25_INDEX_DIR="$INDEX_ROOT/$DATASET_NAME/BM25_index"

echo
echo "LocAgent SWE-bench Verified index preparation"
echo "ids: $IDS_FILE"
echo "dataset: $DATASET"
echo "split: $SPLIT"
echo "graph index: $GRAPH_INDEX_DIR"
echo "bm25 index: $BM25_INDEX_DIR"
echo "repo cache: $REPO_CACHE"
echo

GRAPH_ARGS=(
  dependency_graph/batch_build_graph.py
  --dataset "$DATASET"
  --split "$SPLIT"
  --repo_path "$REPO_CACHE/graph"
  --index_dir "$INDEX_ROOT"
  --instance_id_path "$IDS_JSON"
  --num_processes "$NUM_PROCESSES"
)
BM25_ARGS=(
  build_bm25_index.py
  --dataset "$DATASET"
  --split "$SPLIT"
  --repo_path "$REPO_CACHE/bm25"
  --index_dir "$INDEX_ROOT"
  --instance_id_path "$IDS_JSON"
  --num_processes "$NUM_PROCESSES"
)
if [[ "$DOWNLOAD_REPOS" == "1" ]]; then
  GRAPH_ARGS+=(--download_repo)
  BM25_ARGS+=(--download_repo)
fi

MISSING_GRAPH=0
MISSING_BM25=0
while IFS= read -r INSTANCE_ID; do
  [[ -z "$INSTANCE_ID" || "$INSTANCE_ID" == \#* ]] && continue
  if [[ ! -f "$GRAPH_INDEX_DIR/$INSTANCE_ID.pkl" ]]; then
    MISSING_GRAPH=1
  fi
  if [[ ! -d "$BM25_INDEX_DIR/$INSTANCE_ID" ]]; then
    MISSING_BM25=1
  fi
done < "$IDS_FILE"

cd "$AGENT_HOME"
if [[ "$MISSING_GRAPH" == "1" ]]; then
  conda run --no-capture-output -n "$CONDA_ENV" python "${GRAPH_ARGS[@]}"
else
  echo "graph indexes already complete for ids"
fi

if [[ "$MISSING_BM25" == "1" ]]; then
  if [[ "${LOCAGENT_BM25_SINGLE_PROCESS:-1}" == "1" ]]; then
    conda run --no-capture-output -n "$CONDA_ENV" python \
      "$ADAPTER_HOME/swebench_verified/build_missing_bm25.py" \
      --dataset "$DATASET" \
      --split "$SPLIT" \
      --ids_path "$IDS_JSON" \
      --repo_path "$REPO_CACHE/bm25" \
      --bm25_dir "$BM25_INDEX_DIR"
  else
    conda run --no-capture-output -n "$CONDA_ENV" python "${BM25_ARGS[@]}"
  fi
else
  echo "BM25 indexes already complete for ids"
fi

echo
echo "index preparation complete"
