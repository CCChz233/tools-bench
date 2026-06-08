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
MODEL="${2:-${MSWEA_MODEL:-openai/DeepSeek-V4-Flash}}"
TOOLS="${TOOLS:-loc_agent}"
TOOL_MODE="${TOOL_MODE:-available_cli}"
TOOL_MODEL="${TOOL_MODEL:-${LOCAGENT_MODEL:-$MODEL}}"
LOCAGENT_CACHE_MODE="${LOCAGENT_CACHE_MODE:-readwrite}"
LOCAGENT_REFRESH="${LOCAGENT_REFRESH:-0}"
KEEP_IMAGES="${KEEP_IMAGES:-0}"
PULL_RETRIES="${PULL_RETRIES:-5}"
MODEL_TIMEOUT="${MODEL_TIMEOUT:-90}"
STEP_LIMIT="${STEP_LIMIT:-40}"
WALL_TIME_LIMIT_SECONDS="${WALL_TIME_LIMIT_SECONDS:-300}"

if [[ "$TOOL_MODE" != "available_cli" ]]; then
  echo "unsupported TOOL_MODE=$TOOL_MODE; this runner only supports available_cli" >&2
  exit 2
fi

IDS_BASENAME="${IDS_FILE:t:r}"
MODEL_SLUG="$(printf '%s' "$MODEL" | LC_ALL=C tr -c 'A-Za-z0-9_.-' '_' | sed 's/_$//')"
TOOLSET_SLUG="$(printf '%s' "$TOOLS" | LC_ALL=C tr ',/' '__' | tr -c 'A-Za-z0-9_.-' '_' | sed 's/_$//')"
RUN_ID="${RUN_ID:-mini_swe_agent__swebench_verified__tools-${TOOLSET_SLUG}__mode-${TOOL_MODE}__ids-${IDS_BASENAME}__model-${MODEL_SLUG}}"
OUT_DIR="${OUT_DIR:-$BENCH_HOME/experiments/swebench_verified/mini_swe_agent/$TOOL_MODE/$TOOLSET_SLUG/$MODEL_SLUG/$RUN_ID}"
EVAL_DIR="${EVAL_DIR:-$BENCH_HOME/evals/swebench_verified/mini_swe_agent/$TOOL_MODE/$TOOLSET_SLUG/$MODEL_SLUG/$RUN_ID}"
mkdir -p "$OUT_DIR/per-instance-logs" "$OUT_DIR/datasets" "$OUT_DIR/configs" "$OUT_DIR/tool_outputs" "$OUT_DIR/tool_runtime" "$OUT_DIR/tool_manifests" "$EVAL_DIR"

python - "$OUT_DIR/run_meta.json" "$RUN_ID" "$IDS_FILE" "$MODEL" "$TOOLS" "$TOOL_MODE" "$TOOL_MODEL" "$LOCAGENT_CACHE_MODE" "$LOCAGENT_REFRESH" "$KEEP_IMAGES" "$PULL_RETRIES" "$MODEL_TIMEOUT" "$STEP_LIMIT" "$WALL_TIME_LIMIT_SECONDS" <<'PY'
import json
import sys
from datetime import datetime

(
    path,
    run_id,
    ids_file,
    model,
    tools,
    tool_mode,
    tool_model,
    locagent_cache_mode,
    locagent_refresh,
    keep_images,
    pull_retries,
    model_timeout,
    step_limit,
    wall_time,
) = sys.argv[1:]
metadata = {
    "run_id": run_id,
    "agent": "mini_swe_agent",
    "benchmark": "swebench_verified",
    "tool_mode": tool_mode,
    "tools": [item.strip() for item in tools.split(",") if item.strip()],
    "id_list_path": ids_file,
    "model": model,
    "tool_model": tool_model,
    "locagent_cache_mode": locagent_cache_mode,
    "locagent_refresh": locagent_refresh == "1",
    "keep_images": keep_images,
    "pull_retries": int(pull_retries),
    "model_timeout": int(model_timeout),
    "step_limit": int(step_limit),
    "wall_time_limit_seconds": int(wall_time),
    "created_at": datetime.now().isoformat(timespec="seconds"),
}
open(path, "w").write(json.dumps(metadata, indent=2) + "\n")
PY

echo
echo "mini-SWE-agent + available CLI tools Verified sequential ids run"
echo "run id: $RUN_ID"
echo "ids: $IDS_FILE"
echo "mini model: $MODEL"
echo "tool mode: $TOOL_MODE"
echo "tools: $TOOLS"
echo "tool model: $TOOL_MODEL"
echo "output: $OUT_DIR"
echo "eval: $EVAL_DIR"
echo

while IFS= read -r INSTANCE_ID; do
  [[ -z "$INSTANCE_ID" || "$INSTANCE_ID" == \#* ]] && continue

  IMAGE_ID="${INSTANCE_ID/__/_1776_}"
  IMAGE="docker.io/swebench/sweb.eval.x86_64.${IMAGE_ID}:latest"
  TRAJ="$OUT_DIR/$INSTANCE_ID/$INSTANCE_ID.traj.json"
  INSTANCE_LOG="$OUT_DIR/per-instance-logs/$INSTANCE_ID.console.log"
  DATASET_DIR="$OUT_DIR/datasets/$INSTANCE_ID"
  TOOL_RUNTIME_DIR="$OUT_DIR/tool_runtime/$INSTANCE_ID"
  TOOL_CONFIG="$OUT_DIR/configs/$INSTANCE_ID.tools.yaml"
  TOOL_MANIFEST="$OUT_DIR/tool_manifests/$INSTANCE_ID.json"
  TOOL_INSTRUCTIONS="$OUT_DIR/tool_manifests/$INSTANCE_ID.instructions.txt"

  if [[ -f "$TRAJ" ]] && python - "$TRAJ" <<'PY'
import json
import sys

traj = json.load(open(sys.argv[1]))
raise SystemExit(0 if traj.get("info", {}).get("exit_status") == "Submitted" else 1)
PY
  then
    echo "SKIP Submitted: $INSTANCE_ID"
    continue
  fi

  echo
  echo "=== TOOLS $INSTANCE_ID ==="
  materialize_args=(
    --instance-id "$INSTANCE_ID"
    --tools "$TOOLS"
    --tool-model "$TOOL_MODEL"
    --dataset SWE-bench/SWE-bench_Verified
    --split test
    --tool-output-root "$OUT_DIR/tool_outputs"
    --runtime-dir "$TOOL_RUNTIME_DIR"
    --config-path "$TOOL_CONFIG"
    --manifest-path "$TOOL_MANIFEST"
    --instructions-path "$TOOL_INSTRUCTIONS"
    --locagent-cache-mode "$LOCAGENT_CACHE_MODE"
  )
  if [[ "$LOCAGENT_REFRESH" == "1" ]]; then
    materialize_args+=(--locagent-refresh)
  fi
  python "$AGENT_HOME/bin/materialize_available_cli_tools.py" "${materialize_args[@]}"

  python "$AGENT_HOME/bin/make_verified_dataset_with_available_cli_tools.py" \
    "$INSTANCE_ID" \
    "$DATASET_DIR" \
    --instructions-path "$TOOL_INSTRUCTIONS"

  echo
  echo "=== RUN $INSTANCE_ID ==="
  echo "image: $IMAGE"
  echo "dataset: $DATASET_DIR"
  echo "tool runtime: $TOOL_RUNTIME_DIR"
  echo "log: $INSTANCE_LOG"

  PULL_OK=0
  if (( PULL_RETRIES <= 0 )); then
    echo "SKIP docker pull disabled by PULL_RETRIES=$PULL_RETRIES: $INSTANCE_ID"
    continue
  fi

  for attempt in $(seq 1 "$PULL_RETRIES"); do
    echo "docker pull attempt $attempt/$PULL_RETRIES: $IMAGE"
    if docker pull "$IMAGE"; then
      PULL_OK=1
      break
    fi
    echo "docker pull failed for $INSTANCE_ID"
    sleep 5
  done

  if [[ "$PULL_OK" != "1" ]]; then
    echo "SKIP pull failed after $PULL_RETRIES attempts: $INSTANCE_ID"
    continue
  fi

  set +e
  conda run --no-capture-output -n repomem mini-extra swebench \
    --subset "$DATASET_DIR" \
    --split test \
    --filter "^${INSTANCE_ID}$" \
    --redo-existing \
    --workers 1 \
    -m "$MODEL" \
    -c swebench.yaml \
    -c "$TOOL_CONFIG" \
    -c "model.model_kwargs.timeout=$MODEL_TIMEOUT" \
    -c "agent.step_limit=$STEP_LIMIT" \
    -c "agent.wall_time_limit_seconds=$WALL_TIME_LIMIT_SECONDS" \
    --environment-class docker \
    -o "$OUT_DIR" 2>&1 | tee "$INSTANCE_LOG"
  RUN_STATUS=${pipestatus[1]}
  set -e

  python - "$INSTANCE_ID" "$TRAJ" "$OUT_DIR/preds.json" <<'PY'
import json
import sys
from pathlib import Path

instance_id, traj_path, preds_path = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
if traj_path.exists():
    traj = json.loads(traj_path.read_text())
    info = traj.get("info", {})
    print("exit_status:", info.get("exit_status"))
    print("submission chars:", len(info.get("submission") or ""))
else:
    print("exit_status: no trajectory")

if preds_path.exists():
    preds = json.loads(preds_path.read_text())
    patch = preds.get(instance_id, {}).get("model_patch") or ""
    print("pred patch chars:", len(patch))
PY

  if [[ "$KEEP_IMAGES" != "1" ]]; then
    echo "removing image tag: $IMAGE"
    docker rmi "$IMAGE" || true
  fi

  if [[ "$RUN_STATUS" -ne 0 ]]; then
    echo "mini command returned status $RUN_STATUS for $INSTANCE_ID"
  fi
done < "$IDS_FILE"

if [[ -f "$OUT_DIR/preds.json" ]]; then
  python "$AGENT_HOME/swebench_verified/normalize_predictions.py" \
    "$OUT_DIR/preds.json" \
    "$EVAL_DIR/predictions.jsonl"
fi

echo
echo "Done. Summary:"
python - "$OUT_DIR" "$IDS_FILE" "$EVAL_DIR" <<'PY'
import json
import sys
from collections import Counter
from pathlib import Path

out_dir, ids_file, eval_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
ids = [line.strip() for line in ids_file.read_text().splitlines() if line.strip()]
statuses = Counter()
for iid in ids:
    traj = out_dir / iid / f"{iid}.traj.json"
    if traj.exists():
        status = json.loads(traj.read_text()).get("info", {}).get("exit_status") or "Unknown"
    else:
        status = "NoTrajectory"
    statuses[status] += 1
print(dict(statuses))
print(f"output: {out_dir}")
print(f"eval: {eval_dir}")
PY
