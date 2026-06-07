from __future__ import annotations

import json
import os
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

    bench_home = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
    dataset_path = bench_home / "datasets" / "multi_swe_bench_mini" / "full" / "train.jsonl"
    input_path = Path(sys.argv[1]).expanduser().resolve()
    output_path = Path(sys.argv[2]).expanduser().resolve()

    rows_by_id = {}
    for line in dataset_path.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        rows_by_id[str(row["instance_id"])] = row

    out_rows = []
    for row in load_rows(input_path):
        if {"org", "repo", "number", "fix_patch"}.issubset(row):
            out_rows.append(
                {
                    "org": str(row["org"]),
                    "repo": str(row["repo"]),
                    "number": int(row["number"]),
                    "fix_patch": str(row["fix_patch"]),
                }
            )
            continue

        instance_id = str(row.get("instance_id", ""))
        fix_patch = row.get("fix_patch") or row.get("model_patch") or row.get("patch") or ""
        if not instance_id:
            raise SystemExit(f"missing instance_id in row: {row}")
        if instance_id not in rows_by_id:
            raise SystemExit(f"unknown Multi-SWE instance_id: {instance_id}")
        dataset_row = rows_by_id[instance_id]
        out_rows.append(
            {
                "org": str(dataset_row["org"]),
                "repo": str(dataset_row["repo"]),
                "number": int(dataset_row["number"]),
                "fix_patch": str(fix_patch),
            }
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in out_rows)
    )
    print("input:", input_path)
    print("output:", output_path)
    print("rows:", len(out_rows))


if __name__ == "__main__":
    main()
