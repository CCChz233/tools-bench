from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from generate_docker_image_list import BENCHMARKS, generate_image_list, load_jsonl


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def include_in_checksum(path: Path, bench_home: Path) -> bool:
    rel = path.relative_to(bench_home)
    if rel.name == ".DS_Store":
        return False
    if rel.parts[:2] == ("datasets", "repos"):
        return False
    if rel.parts[:3] == ("datasets", "benchmarks", "cache"):
        return False
    blocked = {"raw", "subsets", "patches", "tasks"}
    if any(part in blocked for part in rel.parts):
        return False
    return True


def main() -> None:
    bench_home = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
    manifest_dir = bench_home / "docker" / "manifests"
    manifest_dir.mkdir(parents=True, exist_ok=True)

    dataset_summary = {}
    dataset_rows = {}
    for benchmark, config in BENCHMARKS.items():
        dataset_path = bench_home / config["dataset"]
        rows = load_jsonl(dataset_path)
        ids = [row["instance_id"] for row in rows]
        if len(rows) != config["expected_rows"]:
            raise ValueError(
                f"{dataset_path}: expected {config['expected_rows']} rows, found {len(rows)}"
            )
        if len(ids) != len(set(ids)):
            raise ValueError(f"{dataset_path}: duplicate instance_id values")
        dataset_summary[benchmark] = {
            "path": str(dataset_path.relative_to(bench_home)),
            "rows": len(rows),
            "bytes": dataset_path.stat().st_size,
        }
        dataset_rows[benchmark] = rows
        generate_image_list(bench_home=bench_home, benchmark=benchmark, rows=rows)

    id_specs = []
    verified_ids_dir = bench_home / "datasets" / "benchmarks" / "swebench_verified" / "ids"
    for path in sorted(verified_ids_dir.glob("verified*.txt")):
        id_specs.append(("swebench_verified", path))
    multi_ids_dir = bench_home / "datasets" / "benchmarks" / "multi_swe_mini" / "ids"
    for path in sorted(multi_ids_dir.glob("multi_swe_mini*.txt")):
        id_specs.append(("multi_swe_mini", path))

    generated_lists = []
    for benchmark, id_list in id_specs:
        path, metadata = generate_image_list(
            bench_home=bench_home,
            benchmark=benchmark,
            id_list=id_list,
            rows=dataset_rows[benchmark],
        )
        generated_lists.append(
            {
                "benchmark": benchmark,
                "id_list": str(id_list.relative_to(bench_home)),
                "image_list": str(path.relative_to(bench_home)),
                "image_count": metadata["image_count"],
            }
        )

    checksum_paths = [
        path
        for root in ("datasets", "adapters/registry")
        for path in (bench_home / root).rglob("*")
        if path.is_file() and include_in_checksum(path, bench_home)
    ]
    checksum_paths.extend(
        path
        for path in manifest_dir.glob("*.images.txt")
        if path.is_file()
    )
    checksum_paths = sorted(set(checksum_paths))

    checksum_file = manifest_dir / "portable-data.sha256"
    with checksum_file.open("w") as handle:
        for path in checksum_paths:
            handle.write(f"{sha256(path)}  {path.relative_to(bench_home)}\n")

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "bench_home": str(bench_home),
        "datasets": dataset_summary,
        "hf_cache": {
            "verified": (
                bench_home / "datasets" / "benchmarks" / "cache" / "hf" / "datasets" / "SWE-bench___swe-bench_verified"
            ).exists(),
            "multi_swe_mini": (
                bench_home
                / "datasets"
                / "benchmarks"
                / "cache"
                / "hf"
                / "hub"
                / "datasets--ByteDance-Seed--Multi-SWE-bench_mini"
            ).exists(),
        },
        "repo_cache": {
            "multi_swe_mini": (
                bench_home / "datasets" / "repos" / "cache" / "repos" / "multi-swe"
            ).exists(),
        },
        "generated_image_lists": generated_lists,
        "checksum_file": str(checksum_file.relative_to(bench_home)),
    }
    summary_path = manifest_dir / "transfer-summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n")

    print(f"datasets: {json.dumps(dataset_summary)}")
    print(f"image lists: {len(generated_lists) + len(BENCHMARKS)}")
    print(f"checksums: {len(checksum_paths)}")
    print(f"summary: {summary_path}")
    print(f"checksum file: {checksum_file}")


if __name__ == "__main__":
    main()
