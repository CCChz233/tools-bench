from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("instance_id")
    parser.add_argument("output_dataset_dir")
    parser.add_argument("--instructions-path", required=True)
    args = parser.parse_args()

    out_dir = Path(args.output_dataset_dir).expanduser().resolve()
    bench_home = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
    full_path = bench_home / "datasets" / "benchmarks" / "swebench_verified" / "full" / "test.jsonl"
    available_cli_tools = Path(args.instructions_path).expanduser().resolve().read_text().strip()

    row = None
    for line in full_path.read_text().splitlines():
        candidate = json.loads(line)
        if candidate["instance_id"] == args.instance_id:
            row = candidate
            break
    if row is None:
        raise SystemExit(f"instance_id not found in swebench_verified/full: {args.instance_id}")

    # Keep PR text clean; tools render via swebench_tools.yaml {{ available_cli_tools }}.
    row["available_cli_tools"] = available_cli_tools

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "test.jsonl").write_text(json.dumps(row, ensure_ascii=False) + "\n")
    print("instance_id:", args.instance_id)
    print("output_dataset:", out_dir)
    print("available_cli_tools_chars:", len(available_cli_tools))


if __name__ == "__main__":
    main()
