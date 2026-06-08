#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 ]]; then
  echo "Usage: save-docker-images-from-list.sh <image-list-file> [output-archive.tar.gz]" >&2
  exit 2
fi

LIST_FILE="$1"
if [[ ! -f "$LIST_FILE" ]]; then
  echo "Image list not found: $LIST_FILE" >&2
  exit 2
fi

BENCH_HOME="${BENCH_HOME:-$HOME/bench}"
COMPRESS_LEVEL="${COMPRESS_LEVEL:-1}"
FORCE_OVERWRITE="${FORCE_OVERWRITE:-0}"
LIST_NAME="$(basename "$LIST_FILE" .images.txt)"
EXPORT_DIR="$BENCH_HOME/docker/exports"
OUTPUT="${2:-$EXPORT_DIR/$LIST_NAME.docker-save.tar.gz}"
RESOLVED_FILE="$EXPORT_DIR/$LIST_NAME.resolved-images.txt"
META_FILE="$EXPORT_DIR/$LIST_NAME.docker-save.metadata.json"

mkdir -p "$EXPORT_DIR"

if [[ -e "$OUTPUT" && "$FORCE_OVERWRITE" != "1" ]]; then
  echo "Archive already exists: $OUTPUT" >&2
  echo "Set FORCE_OVERWRITE=1 to replace it." >&2
  exit 2
fi

normalize_image() {
  local image="$1"
  image="${image#docker.io/}"
  printf '%s\n' "$image"
}

resolve_image() {
  local requested="$1"
  local normalized
  normalized="$(normalize_image "$requested")"

  if docker image inspect "$requested" >/dev/null 2>&1; then
    printf '%s\n' "$requested"
    return 0
  fi

  if docker image inspect "$normalized" >/dev/null 2>&1; then
    printf '%s\n' "$normalized"
    return 0
  fi

  return 1
}

declare -a RESOLVED_IMAGES=()
TMP_SEEN_FILE="$(mktemp)"
trap 'rm -f "$TMP_SEEN_FILE"' EXIT

while IFS= read -r raw_image; do
  [[ -z "$raw_image" ]] && continue
  resolved="$(resolve_image "$raw_image")" || {
    echo "Missing local image: $raw_image" >&2
    exit 1
  }
  normalized="$(normalize_image "$resolved")"
  if ! grep -Fxq "$normalized" "$TMP_SEEN_FILE"; then
    RESOLVED_IMAGES+=("$resolved")
    printf '%s\n' "$normalized" >> "$TMP_SEEN_FILE"
  fi
done < "$LIST_FILE"

printf '%s\n' "${RESOLVED_IMAGES[@]}" > "$RESOLVED_FILE"

echo "Saving ${#RESOLVED_IMAGES[@]} images to $OUTPUT"
docker save "${RESOLVED_IMAGES[@]}" | gzip "-${COMPRESS_LEVEL}" > "$OUTPUT"

ARCHIVE_SHA256=""
if command -v shasum >/dev/null 2>&1; then
  ARCHIVE_SHA256="$(shasum -a 256 "$OUTPUT" | awk '{print $1}')"
fi

ARCHIVE_BYTES="$(wc -c < "$OUTPUT" | tr -d ' ')"

python - "$LIST_FILE" "$OUTPUT" "$RESOLVED_FILE" "$META_FILE" "$ARCHIVE_BYTES" "$ARCHIVE_SHA256" <<'PY'
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

list_file = Path(sys.argv[1]).resolve()
output = Path(sys.argv[2]).resolve()
resolved_file = Path(sys.argv[3]).resolve()
meta_file = Path(sys.argv[4]).resolve()
archive_bytes = int(sys.argv[5])
archive_sha256 = sys.argv[6]

resolved_images = [line.strip() for line in resolved_file.read_text().splitlines() if line.strip()]
metadata = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "source_list": str(list_file),
    "archive": str(output),
    "archive_bytes": archive_bytes,
    "archive_sha256": archive_sha256 or None,
    "image_count": len(resolved_images),
    "resolved_images_file": str(resolved_file),
    "images": resolved_images,
}
meta_file.write_text(json.dumps(metadata, indent=2) + "\n")
PY

echo "Archive: $OUTPUT"
echo "Resolved image list: $RESOLVED_FILE"
echo "Metadata: $META_FILE"
echo "Bytes: $ARCHIVE_BYTES"
if [[ -n "$ARCHIVE_SHA256" ]]; then
  echo "SHA256: $ARCHIVE_SHA256"
fi
