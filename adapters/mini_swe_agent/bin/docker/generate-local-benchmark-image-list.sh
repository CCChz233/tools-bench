#!/usr/bin/env bash
set -euo pipefail

BENCH_HOME="${BENCH_HOME:-$HOME/bench}"
OUTPUT="${1:-$BENCH_HOME/docker/manifests/local-benchmark-images.images.txt}"
mkdir -p "$(dirname "$OUTPUT")"

docker images --format '{{.Repository}}:{{.Tag}}' \
  | awk '/^(swebench\/sweb\.eval\.|mswebench\/)/' \
  | sort -u \
  > "$OUTPUT"

echo "wrote: $OUTPUT"
echo "images: $(awk 'NF {count++} END {print count+0}' "$OUTPUT")"
