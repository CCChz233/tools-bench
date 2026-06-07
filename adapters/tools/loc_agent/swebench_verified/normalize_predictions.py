from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


def load_rows(path: Path) -> list[dict[str, Any]]:
    text = path.read_text()
    if path.suffix == ".json":
        data = json.loads(text)
        return list(data.values()) if isinstance(data, dict) else list(data)
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def flatten_strings(value: Any) -> list[str]:
    output: list[str] = []

    def visit(item: Any) -> None:
        if item is None:
            return
        if isinstance(item, str):
            if item and item not in output:
                output.append(item)
            return
        if isinstance(item, list):
            for child in item:
                visit(child)

    visit(value)
    return output


def main() -> None:
    if len(sys.argv) not in {3, 4}:
        raise SystemExit(
            "usage: python normalize_predictions.py input.jsonl output.jsonl [model]"
        )

    input_path = Path(sys.argv[1]).expanduser().resolve()
    output_path = Path(sys.argv[2]).expanduser().resolve()
    model = sys.argv[3] if len(sys.argv) == 4 else "loc_agent"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    out_rows = []
    for row in load_rows(input_path):
        instance_id = row.get("instance_id")
        if not instance_id:
            raise SystemExit(f"missing instance_id in row: {row}")

        meta_data = row.get("meta_data") or {}
        out_rows.append(
            {
                "instance_id": str(instance_id),
                "model_name_or_path": str(model),
                "output_type": "localization",
                "found_files": flatten_strings(row.get("found_files")),
                "found_modules": flatten_strings(row.get("found_modules")),
                "found_entities": flatten_strings(row.get("found_entities")),
                "repo": meta_data.get("repo"),
                "base_commit": meta_data.get("base_commit"),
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
