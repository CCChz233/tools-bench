#!/usr/bin/env zsh
set -euo pipefail

export BENCH_HOME="${BENCH_HOME:-$HOME/bench}"
export HF_HOME="${HF_HOME:-$BENCH_HOME/datasets/benchmarks/cache/hf}"
export HF_DATASETS_CACHE="${HF_DATASETS_CACHE:-$HF_HOME/datasets}"
export HUGGINGFACE_HUB_CACHE="${HUGGINGFACE_HUB_CACHE:-$HF_HOME/hub}"

AGENT_HOME="${AGENT_HOME:-$BENCH_HOME/adapters/mini_swe_agent}"
ID_LIST="${1:-}"
PREFETCH_JOBS="${PREFETCH_JOBS:-4}"
PULL_IMAGES="${PULL_IMAGES:-0}"
PULL_RETRIES="${PULL_RETRIES:-5}"

conda run --no-capture-output -n repomem python "$AGENT_HOME/internal/multi_swe/download_multi_swe_mini.py"
conda run --no-capture-output -n repomem python "$AGENT_HOME/internal/multi_swe/index_multi_swe_mini.py"

if [[ -n "$ID_LIST" ]]; then
  conda run --no-capture-output -n repomem python \
    "$AGENT_HOME/internal/multi_swe/prefetch_multi_swe_repos.py" \
    --id-list "$ID_LIST" \
    --jobs "$PREFETCH_JOBS"
  conda run --no-capture-output -n repomem python \
    "$AGENT_HOME/internal/docker/generate_docker_image_list.py" \
    multi_swe_mini \
    --id-list "$ID_LIST"
else
  conda run --no-capture-output -n repomem python \
    "$AGENT_HOME/internal/multi_swe/prefetch_multi_swe_repos.py" \
    --jobs "$PREFETCH_JOBS"
  conda run --no-capture-output -n repomem python \
    "$AGENT_HOME/internal/docker/generate_docker_image_list.py" \
    multi_swe_mini
fi

export MULTI_SWE_NEED_CLONE=0
conda run --no-capture-output -n repomem python "$AGENT_HOME/internal/multi_swe/write_multi_swe_eval_config.py"
python "$AGENT_HOME/internal/docker/prepare_server_transfer.py"

if [[ "$PULL_IMAGES" == "1" ]]; then
  if [[ -n "$ID_LIST" ]]; then
    LIST_NAME="$(basename "$ID_LIST" .txt)"
  else
    LIST_NAME="all"
  fi
  PULL_RETRIES="$PULL_RETRIES" "$AGENT_HOME/bin/docker/pull-docker-images-from-list.sh" \
    "$BENCH_HOME/docker/manifests/multi_swe_mini__${LIST_NAME}.images.txt"
fi

echo
echo "Multi-SWE-bench mini offline assets prepared."
echo "dataset: $BENCH_HOME/datasets/benchmarks/multi_swe_mini/full/train.jsonl"
echo "repo cache: $BENCH_HOME/datasets/repos/cache/repos/multi-swe"
echo "config: $BENCH_HOME/evals/multi_swe_mini/mini_swe_agent/default/config.json"
echo "need_clone: 0"
if [[ -n "$ID_LIST" ]]; then
  echo "image list: $BENCH_HOME/docker/manifests/multi_swe_mini__$(basename "$ID_LIST" .txt).images.txt"
else
  echo "image list: $BENCH_HOME/docker/manifests/multi_swe_mini__all.images.txt"
fi
