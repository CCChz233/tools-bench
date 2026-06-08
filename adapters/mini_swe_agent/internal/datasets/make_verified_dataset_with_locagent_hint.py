from __future__ import annotations

import json
import os
import sys
from pathlib import Path


HINT_TEXT = """

<locagent_hint_tool>
A localization CLI is available in this environment.
Run `locagent locate --format markdown` to inspect suggested files/functions.
Treat the output as a hint and verify it before editing.
</locagent_hint_tool>
""".rstrip()


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(
            "usage: python make_verified_dataset_with_locagent_hint.py "
            "<instance_id> <output_dataset_dir>"
        )

    instance_id = sys.argv[1]
    out_dir = Path(sys.argv[2]).expanduser().resolve()
    bench_home = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
    full_path = bench_home / "datasets" / "benchmarks" / "swebench_verified" / "full" / "test.jsonl"

    row = None
    for line in full_path.read_text().splitlines():
        candidate = json.loads(line)
        if candidate["instance_id"] == instance_id:
            row = candidate
            break
    if row is None:
        raise SystemExit(f"instance_id not found in swebench_verified/full: {instance_id}")

    problem_statement = str(row.get("problem_statement") or "")
    if "<locagent_hint_tool>" not in problem_statement:
        row["problem_statement"] = problem_statement.rstrip() + HINT_TEXT + "\n"

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "test.jsonl").write_text(json.dumps(row, ensure_ascii=False) + "\n")
    print("instance_id:", instance_id)
    print("output_dataset:", out_dir)


if __name__ == "__main__":
    main()
