#!/usr/bin/env zsh
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: relay-docker-images-to-server.sh <user@server> <image-list-file>" >&2
  exit 2
fi

TARGET="$1"
LIST_FILE="$2"
if [[ ! -f "$LIST_FILE" ]]; then
  echo "Image list not found: $LIST_FILE" >&2
  exit 2
fi

export BENCH_HOME="${BENCH_HOME:-$HOME/bench}"
PULL_MISSING="${PULL_MISSING:-1}"
REMOVE_AFTER="${REMOVE_AFTER:-1}"
PULL_RETRIES="${PULL_RETRIES:-5}"
REMOTE_DOCKER_COMMAND="${REMOTE_DOCKER_COMMAND:-docker}"
LIST_NAME="${LIST_FILE:t:r}"
STATUS_DIR="$BENCH_HOME/docker/transfers"
STATUS_FILE="$STATUS_DIR/$LIST_NAME.status.tsv"
mkdir -p "$STATUS_DIR"

REMOTE_ARCH="$(ssh "$TARGET" uname -m)"
case "$REMOTE_ARCH" in
  x86_64|amd64) ;;
  *)
    if [[ "${ALLOW_NON_AMD64:-0}" != "1" ]]; then
      echo "Remote architecture is $REMOTE_ARCH; benchmark images target x86_64/amd64." >&2
      echo "Set ALLOW_NON_AMD64=1 only if the remote Docker daemon supports emulation." >&2
      exit 2
    fi
    ;;
esac

TOTAL="$(awk 'NF {count++} END {print count+0}' "$LIST_FILE")"
if (( TOTAL > 100 )) && [[ "${ALLOW_LARGE_TRANSFER:-0}" != "1" ]]; then
  echo "Refusing to relay $TOTAL images without ALLOW_LARGE_TRANSFER=1." >&2
  echo "This can transfer hundreds of GiB or more." >&2
  exit 2
fi

printf "image\tstatus\n" > "$STATUS_FILE"
INDEX=0
while IFS= read -r IMAGE; do
  [[ -z "$IMAGE" ]] && continue
  INDEX=$((INDEX + 1))
  echo
  echo "[$INDEX/$TOTAL] $IMAGE"

  PULLED_BY_SCRIPT=0
  if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
    if [[ "$PULL_MISSING" != "1" ]]; then
      echo "missing locally; skipped"
      printf "%s\t%s\n" "$IMAGE" "missing" >> "$STATUS_FILE"
      continue
    fi

    PULL_OK=0
    for attempt in $(seq 1 "$PULL_RETRIES"); do
      echo "pull attempt $attempt/$PULL_RETRIES"
      if docker pull "$IMAGE"; then
        PULL_OK=1
        PULLED_BY_SCRIPT=1
        break
      fi
      sleep 5
    done
    if [[ "$PULL_OK" != "1" ]]; then
      printf "%s\t%s\n" "$IMAGE" "pull-failed" >> "$STATUS_FILE"
      continue
    fi
  fi

  echo "streaming image to $TARGET"
  if docker save "$IMAGE" | gzip -1 | ssh "$TARGET" "gzip -dc | $REMOTE_DOCKER_COMMAND load"; then
    printf "%s\t%s\n" "$IMAGE" "transferred" >> "$STATUS_FILE"
  else
    printf "%s\t%s\n" "$IMAGE" "transfer-failed" >> "$STATUS_FILE"
  fi

  if [[ "$REMOVE_AFTER" == "1" && "$PULLED_BY_SCRIPT" == "1" ]]; then
    docker image rm "$IMAGE" || true
  fi
done < "$LIST_FILE"

echo
echo "Transfer status: $STATUS_FILE"
if awk -F '\t' 'NR > 1 && $2 != "transferred" {found=1} END {exit !found}' "$STATUS_FILE"; then
  echo "Some images were not transferred." >&2
  exit 1
fi
echo "All requested images were transferred."
