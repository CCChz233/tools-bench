from __future__ import annotations

import json
import os
import shutil
from datetime import datetime
from pathlib import Path

import httpx
from huggingface_hub import hf_hub_download
from huggingface_hub.utils._http import set_client_factory


DATASET_REPO = "ByteDance-Seed/Multi-SWE-bench_mini"
DATASET_FILE = "multi_swe_bench_mini.jsonl"


def main() -> None:
    if os.environ.get("HF_INSECURE") == "1":
        timeout = httpx.Timeout(300.0, connect=120.0, read=300.0, write=300.0, pool=120.0)
        set_client_factory(lambda: httpx.Client(verify=False, timeout=timeout))

    bench_home = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
    raw_dir = bench_home / "datasets" / "benchmarks" / "multi_swe_mini" / "raw"
    full_dir = bench_home / "datasets" / "benchmarks" / "multi_swe_mini" / "full"
    raw_dir.mkdir(parents=True, exist_ok=True)
    full_dir.mkdir(parents=True, exist_ok=True)

    cached = Path(
        hf_hub_download(
            repo_id=DATASET_REPO,
            repo_type="dataset",
            filename=DATASET_FILE,
            etag_timeout=120,
        )
    )
    raw_path = raw_dir / DATASET_FILE
    if cached.resolve() != raw_path.resolve():
        shutil.copyfile(cached, raw_path)

    full_path = full_dir / "train.jsonl"
    if raw_path.resolve() != full_path.resolve():
        shutil.copyfile(raw_path, full_path)

    rows = 0
    first_id = ""
    last_id = ""
    keys: set[str] = set()
    with raw_path.open() as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            rows += 1
            keys.update(row.keys())
            instance_id = str(row.get("instance_id", ""))
            first_id = first_id or instance_id
            last_id = instance_id

    metadata = {
        "dataset_repo": DATASET_REPO,
        "dataset_file": DATASET_FILE,
        "downloaded_at": datetime.now().isoformat(timespec="seconds"),
        "hf_cached_path": str(cached),
        "raw_path": str(raw_path),
        "full_train_path": str(full_path),
        "rows": rows,
        "first_instance_id": first_id,
        "last_instance_id": last_id,
        "columns": sorted(keys),
    }
    metadata_path = bench_home / "datasets" / "benchmarks" / "multi_swe_mini" / "metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n")

    print("dataset:", DATASET_REPO)
    print("cached:", cached)
    print("raw:", raw_path)
    print("full:", full_path)
    print("metadata:", metadata_path)
    print("rows:", rows)
    print("first:", first_id)
    print("last:", last_id)


if __name__ == "__main__":
    main()
