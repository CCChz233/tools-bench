#!/usr/bin/env zsh
set -euo pipefail

IMAGE="docker.io/swebench/sweb.eval.x86_64.astropy_1776_astropy-14369:latest"
PULL_RETRIES="${PULL_RETRIES:-8}"

for attempt in $(seq 1 "$PULL_RETRIES"); do
  echo "docker pull attempt $attempt/$PULL_RETRIES: $IMAGE"
  if docker pull "$IMAGE"; then
    echo "pulled: $IMAGE"
    exit 0
  fi
  echo "docker pull failed; retrying in 5s"
  sleep 5
done

echo "failed to pull after $PULL_RETRIES attempts: $IMAGE" >&2
exit 1
