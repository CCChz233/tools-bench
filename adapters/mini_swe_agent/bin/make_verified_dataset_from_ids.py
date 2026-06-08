from pathlib import Path
import json
import os
import sys


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(
            "usage: python make_verified_dataset_from_ids.py "
            "/path/to/ids.txt /path/to/output_dataset_dir"
        )

    ids_path = Path(sys.argv[1]).expanduser().resolve()
    out_dir = Path(sys.argv[2]).expanduser().resolve()
    bench_home = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
    full_path = bench_home / "datasets" / "benchmarks" / "swebench_verified" / "full" / "test.jsonl"

    requested = [line.strip() for line in ids_path.read_text().splitlines() if line.strip()]
    requested_set = set(requested)
    if len(requested) != len(requested_set):
        seen = set()
        duplicates = []
        for iid in requested:
            if iid in seen:
                duplicates.append(iid)
            seen.add(iid)
        raise SystemExit(f"duplicate instance_id values in {ids_path}: {sorted(set(duplicates))}")

    rows_by_id = {}
    for line in full_path.read_text().splitlines():
        row = json.loads(line)
        rows_by_id[row["instance_id"]] = row

    missing = [iid for iid in requested if iid not in rows_by_id]
    if missing:
        raise SystemExit(f"instance_id values not found in swebench_verified/full: {missing}")

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "test.jsonl"
    out_path.write_text("".join(json.dumps(rows_by_id[iid], ensure_ascii=False) + "\n" for iid in requested))

    print(f"ids: {ids_path}")
    print(f"output_dataset: {out_dir}")
    print(f"rows: {len(requested)}")
    print(f"first: {requested[0] if requested else ''}")
    print(f"last: {requested[-1] if requested else ''}")


if __name__ == "__main__":
    main()
