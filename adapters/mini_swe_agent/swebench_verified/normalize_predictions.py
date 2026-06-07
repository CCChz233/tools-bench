from __future__ import annotations

import json
import sys
from pathlib import Path


def load_rows(path: Path) -> list[dict]:
    text = path.read_text()
    if path.suffix == ".json":
        data = json.loads(text)
        return list(data.values()) if isinstance(data, dict) else list(data)
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(
            "usage: python normalize_predictions.py input.jsonl output.jsonl"
        )

    input_path = Path(sys.argv[1]).expanduser().resolve()
    output_path = Path(sys.argv[2]).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    out_rows = []
    for row in load_rows(input_path):
        instance_id = row.get("instance_id")
        model_patch = row.get("model_patch") or row.get("patch") or row.get("fix_patch") or ""
        model_name = row.get("model_name_or_path") or row.get("model") or "my-agent"
        if not instance_id:
            raise SystemExit(f"missing instance_id in row: {row}")
        out_rows.append(
            {
                "instance_id": str(instance_id),
                "model_name_or_path": str(model_name),
                "model_patch": str(model_patch),
            }
        )

    output_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in out_rows)
    )
    print("input:", input_path)
    print("output:", output_path)
    print("rows:", len(out_rows))


if __name__ == "__main__":
    main()
