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

IDS_FILE="${1:-$BENCH_HOME/datasets/benchmarks/swebench_verified/ids/verified_mini_50_ids.txt}"
MODEL="${2:-${MSWEA_MODEL:-openai/DeepSeek-V4-Flash}}"
KEEP_IMAGES="${KEEP_IMAGES:-0}"
PULL_RETRIES="${PULL_RETRIES:-5}"
MODEL_TIMEOUT="${MODEL_TIMEOUT:-90}"
STEP_LIMIT="${STEP_LIMIT:-40}"
WALL_TIME_LIMIT_SECONDS="${WALL_TIME_LIMIT_SECONDS:-300}"

IDS_BASENAME="${IDS_FILE:t:r}"
MODEL_SLUG="$(printf '%s' "$MODEL" | LC_ALL=C tr -c 'A-Za-z0-9_.-' '_' | sed 's/_$//')"
RUN_ID="${RUN_ID:-mini_swe_agent__swebench_verified__ids-${IDS_BASENAME}__model-${MODEL_SLUG}}"
DATASET_DIR="$BENCH_HOME/datasets/benchmarks/swebench_verified/subsets/${IDS_BASENAME}"
OUT_DIR="${OUT_DIR:-$BENCH_HOME/experiments/swebench_verified/mini_swe_agent/$MODEL_SLUG/$RUN_ID}"
mkdir -p "$OUT_DIR/per-instance-logs"

python "$AGENT_HOME/bin/make_verified_dataset_from_ids.py" "$IDS_FILE" "$DATASET_DIR"
python - "$OUT_DIR/run_meta.json" "$RUN_ID" "$IDS_FILE" "$DATASET_DIR" "$MODEL" "$KEEP_IMAGES" "$PULL_RETRIES" "$MODEL_TIMEOUT" "$STEP_LIMIT" "$WALL_TIME_LIMIT_SECONDS" <<'PY'
import json
import sys
from datetime import datetime

path, run_id, ids_file, dataset_dir, model, keep_images, pull_retries, model_timeout, step_limit, wall_time = sys.argv[1:]
metadata = {
    "run_id": run_id,
    "agent": "mini_swe_agent",
    "benchmark": "swebench_verified",
    "id_list_path": ids_file,
    "dataset_dir": dataset_dir,
    "model": model,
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
echo "mini-SWE-agent Verified sequential ids run"
echo "run id: $RUN_ID"
echo "ids: $IDS_FILE"
echo "dataset: $DATASET_DIR"
echo "model: $MODEL"
echo "output: $OUT_DIR"
echo "keep images: $KEEP_IMAGES"
echo "pull retries: $PULL_RETRIES"
echo "model timeout: $MODEL_TIMEOUT"
echo "step limit: $STEP_LIMIT"
echo "wall time limit seconds: $WALL_TIME_LIMIT_SECONDS"
echo

while IFS= read -r INSTANCE_ID; do
  [[ -z "$INSTANCE_ID" ]] && continue

  IMAGE_ID="${INSTANCE_ID/__/_1776_}"
  IMAGE="docker.io/swebench/sweb.eval.x86_64.${IMAGE_ID}:latest"
  TRAJ="$OUT_DIR/$INSTANCE_ID/$INSTANCE_ID.traj.json"
  INSTANCE_LOG="$OUT_DIR/per-instance-logs/$INSTANCE_ID.console.log"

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
  echo "=== RUN $INSTANCE_ID ==="
  echo "image: $IMAGE"
  echo "log: $INSTANCE_LOG"

  PULL_OK=0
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

echo
echo "Done. Summary:"
python - "$OUT_DIR" "$IDS_FILE" <<'PY'
import json
import sys
from collections import Counter
from pathlib import Path

out_dir, ids_file = Path(sys.argv[1]), Path(sys.argv[2])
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
PY
