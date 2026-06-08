#!/usr/bin/env zsh
set -euo pipefail

usage() {
  cat <<'EOF'
Usage:
  sync-bench-data-to-server.sh <user@server> [remote-bench-path] [options]

Options:
  --canonical-only   Do not upload datasets/benchmarks/cache/hf.
  --include-results  Also upload experiments and evals.
  --dry-run          Show what rsync would transfer.

The remote path must contain only letters, numbers, slash, dot, underscore, or dash.
Use an absolute path such as /data/bench, or a home-relative path such as bench.
EOF
}

if [[ $# -lt 1 ]]; then
  usage
  exit 2
fi

TARGET="$1"
shift

REMOTE_HOME="bench"
if [[ $# -gt 0 && "$1" != --* ]]; then
  REMOTE_HOME="$1"
  shift
fi

INCLUDE_HF_CACHE=1
INCLUDE_RESULTS=0
DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --canonical-only) INCLUDE_HF_CACHE=0 ;;
    --include-results) INCLUDE_RESULTS=1 ;;
    --dry-run) DRY_RUN=1 ;;
    *)
      echo "Unknown option: $1" >&2
      usage
      exit 2
      ;;
  esac
  shift
done

if [[ ! "$REMOTE_HOME" =~ '^[A-Za-z0-9_./-]+$' ]]; then
  echo "Unsafe remote path: $REMOTE_HOME" >&2
  exit 2
fi

export BENCH_HOME="${BENCH_HOME:-$HOME/bench}"
AGENT_HOME="$BENCH_HOME/adapters/mini_swe_agent"

python "$AGENT_HOME/internal/docker/prepare_server_transfer.py"

ssh "$TARGET" "mkdir -p -- $REMOTE_HOME/agents $REMOTE_HOME/adapters $REMOTE_HOME/docker $REMOTE_HOME/experiments"

RSYNC_ARGS=(
  -a
  --human-readable
  --progress
  --exclude=.git
  --exclude=.DS_Store
  --exclude=__pycache__
  --exclude='*.pyc'
  --exclude=.env
)
if [[ "$DRY_RUN" == "1" ]]; then
  RSYNC_ARGS+=(--dry-run)
fi

ROOT_ITEMS=(datasets agents adapters docs docker)
if [[ -d "$BENCH_HOME/experiments/specs/templates" ]]; then
  ROOT_ITEMS+=(experiments/specs/templates)
fi
if [[ "$INCLUDE_HF_CACHE" == "1" ]]; then
  ROOT_ITEMS+=(datasets/benchmarks/cache/hf)
fi
if [[ "$INCLUDE_RESULTS" == "1" ]]; then
  ROOT_ITEMS+=(experiments evals)
fi

for item in "${ROOT_ITEMS[@]}"; do
  echo
  echo "Syncing $item"
  rsync "${RSYNC_ARGS[@]}" "$BENCH_HOME/$item" "$TARGET:$REMOTE_HOME/${item:h}/"
done

echo
echo "Syncing Docker image manifests"
rsync "${RSYNC_ARGS[@]}" \
  "$BENCH_HOME/docker/manifests" \
  "$TARGET:$REMOTE_HOME/docker/"

echo
echo "Data sync complete."
echo "remote: $TARGET:$REMOTE_HOME"
echo "datasets/benchmarks/cache/hf included: $INCLUDE_HF_CACHE"
echo "results included: $INCLUDE_RESULTS"
