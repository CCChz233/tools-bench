from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from datasets import load_dataset
from plugins.location_tools.retriever.bm25_retriever import build_code_retriever_from_repo
from util.benchmark.setup_repo import setup_repo


def load_ids(path: Path) -> list[str]:
    text = path.read_text()
    if path.suffix == ".json":
        return [str(item) for item in json.loads(text)]
    return [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def is_complete_index(path: Path) -> bool:
    return path.is_dir() and any(path.iterdir())


def main() -> None:
    parser = argparse.ArgumentParser(description="Build missing LocAgent BM25 indexes.")
    parser.add_argument("--dataset", default="SWE-bench/SWE-bench_Verified")
    parser.add_argument("--split", default="test")
    parser.add_argument("--ids_path", required=True)
    parser.add_argument("--repo_path", required=True)
    parser.add_argument("--bm25_dir", required=True)
    args = parser.parse_args()

    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

    ids = load_ids(Path(args.ids_path).expanduser().resolve())
    if not ids:
        raise SystemExit(f"no ids found in {args.ids_path}")

    bm25_dir = Path(args.bm25_dir).expanduser().resolve()
    bm25_dir.mkdir(parents=True, exist_ok=True)
    repo_path = Path(args.repo_path).expanduser().resolve()
    repo_path.mkdir(parents=True, exist_ok=True)

    rows = load_dataset(args.dataset, split=args.split)
    by_id = {row["instance_id"]: row for row in rows}

    built = 0
    skipped = 0
    for instance_id in ids:
        out_path = bm25_dir / instance_id
        if is_complete_index(out_path):
            print(f"skip existing BM25 index: {instance_id}")
            skipped += 1
            continue
        if out_path.exists() and not any(out_path.iterdir()):
            out_path.rmdir()

        if instance_id not in by_id:
            raise SystemExit(f"instance_id not found in dataset: {instance_id}")

        print(f"build BM25 index: {instance_id}")
        repo_dir = setup_repo(
            instance_data=by_id[instance_id],
            repo_base_dir=str(repo_path),
            dataset=None,
        )
        build_code_retriever_from_repo(repo_dir, persist_path=str(out_path))
        built += 1

    print(f"BM25 complete: built={built}, skipped={skipped}, total={len(ids)}")


if __name__ == "__main__":
    main()
