from __future__ import annotations

import os
from pathlib import Path


def count_jsonl(path: Path) -> int:
    with path.open() as handle:
        return sum(1 for line in handle if line.strip())


def main() -> None:
    bench_home = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
    default_hf_home = bench_home / "datasets" / "benchmarks" / "cache" / "hf"
    hf_home = Path(os.environ.get("HF_HOME") or default_hf_home).expanduser().resolve()
    if not hf_home.exists() and default_hf_home.exists():
        hf_home = default_hf_home

    os.environ["HF_HOME"] = str(hf_home)
    os.environ["HF_DATASETS_CACHE"] = str(hf_home / "datasets")
    os.environ["HUGGINGFACE_HUB_CACHE"] = str(hf_home / "hub")
    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HUB_OFFLINE"] = "1"

    verified_cache_path = (
        hf_home
        / "datasets"
        / "SWE-bench___swe-bench_verified"
        / "default"
        / "0.0.0"
    )
    if not verified_cache_path.exists():
        raise ValueError(f"Verified cache directory is missing: {verified_cache_path}")

    multi_cache_root = hf_home / "hub" / "datasets--ByteDance-Seed--Multi-SWE-bench_mini"
    multi_cache_candidates = sorted(
        multi_cache_root.glob("snapshots/*/multi_swe_bench_mini.jsonl")
    )
    if not multi_cache_candidates:
        raise ValueError(f"Multi-SWE cache file is missing under: {multi_cache_root}")
    multi_cache_path = multi_cache_candidates[-1]
    if count_jsonl(multi_cache_path) != 400:
        raise ValueError(f"Multi-SWE cache: expected 400 rows in {multi_cache_path}")

    verified_canonical = bench_home / "datasets" / "benchmarks" / "swebench_verified" / "full" / "test.jsonl"
    multi_canonical = (
        bench_home / "datasets" / "benchmarks" / "multi_swe_mini" / "full" / "train.jsonl"
    )
    if count_jsonl(verified_canonical) != 500:
        raise ValueError(f"Verified canonical file is invalid: {verified_canonical}")
    if count_jsonl(multi_canonical) != 400:
        raise ValueError(f"Multi-SWE canonical file is invalid: {multi_canonical}")

    print(f"OFFLINE OK: SWE-bench/SWE-bench_Verified cache present: {verified_cache_path}")
    print(f"OFFLINE OK: ByteDance-Seed/Multi-SWE-bench_mini (400 rows): {multi_cache_path}")
    print(f"CANONICAL OK: {verified_canonical}")
    print(f"CANONICAL OK: {multi_canonical}")


if __name__ == "__main__":
    main()
