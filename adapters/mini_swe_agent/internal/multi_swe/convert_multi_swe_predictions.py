from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def load_patch_rows(path: Path) -> dict[str, str]:
    text = path.read_text()
    if path.suffix == ".json":
        data = json.loads(text)
        if isinstance(data, dict):
            rows = data.values()
        else:
            rows = data
    else:
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]

    patches: dict[str, str] = {}
    for row in rows:
        instance_id = str(row.get("instance_id", ""))
        patch = row.get("fix_patch") or row.get("model_patch") or row.get("patch") or ""
        if instance_id and patch:
            patches[instance_id] = patch
    return patches


def main() -> None:
    if len(sys.argv) not in (3, 4):
        raise SystemExit(
            "usage: python convert_multi_swe_predictions.py "
            "/path/to/input_preds.json /path/to/output_predictions.jsonl "
            "[/path/to/dataset.jsonl]"
        )

    bench_home = Path(os.environ.get("BENCH_HOME", "/data1/tools-bench")).expanduser().resolve()
    input_path = Path(sys.argv[1]).expanduser().resolve()
    output_path = Path(sys.argv[2]).expanduser().resolve()
    if len(sys.argv) > 3:
        dataset_path = Path(sys.argv[3]).expanduser().resolve()
    else:
        dataset_path = bench_home / "datasets" / "benchmarks" / "multi_swe_mini" / "full" / "train.jsonl"

    patches = load_patch_rows(input_path)
    rows_by_id = {}
    for line in dataset_path.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        rows_by_id[str(row["instance_id"])] = row

    missing = sorted(set(patches) - set(rows_by_id))
    if missing:
        raise SystemExit(f"predictions contain unknown instance_id values: {missing}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w") as f:
        for instance_id, fix_patch in patches.items():
            row = rows_by_id[instance_id]
            f.write(
                json.dumps(
                    {
                        "org": row["org"],
                        "repo": row["repo"],
                        "number": int(row["number"]),
                        "fix_patch": fix_patch,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    print("input:", input_path)
    print("output:", output_path)
    print("rows:", len(patches))


if __name__ == "__main__":
    main()
