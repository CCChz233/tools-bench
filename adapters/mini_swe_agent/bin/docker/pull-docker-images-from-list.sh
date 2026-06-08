#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: pull-docker-images-from-list.sh <image-list-file>" >&2
  exit 2
fi

LIST_FILE="$1"
if [[ ! -f "$LIST_FILE" ]]; then
  echo "Image list not found: $LIST_FILE" >&2
  exit 2
fi

BENCH_HOME="${BENCH_HOME:-$HOME/bench}"
PULL_RETRIES="${PULL_RETRIES:-5}"
SLEEP_SECONDS="${SLEEP_SECONDS:-5}"
FORCE_PULL="${FORCE_PULL:-0}"
LIST_NAME="$(basename "$LIST_FILE" .images.txt)"
LOG_DIR="$BENCH_HOME/docker/pulls"
STATUS_FILE="$LOG_DIR/$LIST_NAME.status.tsv"
mkdir -p "$LOG_DIR"

TOTAL="$(awk 'NF {count++} END {print count+0}' "$LIST_FILE")"
if (( TOTAL > 100 )) && [[ "${ALLOW_LARGE_PULL:-0}" != "1" ]]; then
  echo "Refusing to pull $TOTAL images without ALLOW_LARGE_PULL=1." >&2
  echo "Start with a smoke/10/50 image list and check server disk usage first." >&2
  exit 2
fi

printf "image\tstatus\n" > "$STATUS_FILE"
INDEX=0
while IFS= read -r image; do
  [[ -z "$image" ]] && continue
  INDEX=$((INDEX + 1))
  echo
  echo "[$INDEX/$TOTAL] $image"

  if [[ "$FORCE_PULL" != "1" ]] && docker image inspect "$image" >/dev/null 2>&1; then
    echo "already present"
    printf "%s\t%s\n" "$image" "present" >> "$STATUS_FILE"
    continue
  fi

  pulled=0
  for attempt in $(seq 1 "$PULL_RETRIES"); do
    echo "pull attempt $attempt/$PULL_RETRIES"
    if docker pull "$image"; then
      pulled=1
      break
    fi
    sleep "$SLEEP_SECONDS"
  done

  if [[ "$pulled" == "1" ]]; then
    printf "%s\t%s\n" "$image" "pulled" >> "$STATUS_FILE"
  else
    printf "%s\t%s\n" "$image" "failed" >> "$STATUS_FILE"
  fi
done < "$LIST_FILE"

echo
echo "Pull status: $STATUS_FILE"
if awk -F '\t' 'NR > 1 && $2 == "failed" {found=1} END {exit !found}' "$STATUS_FILE"; then
  echo "Some pulls failed." >&2
  exit 1
fi
echo "All requested images are present."
