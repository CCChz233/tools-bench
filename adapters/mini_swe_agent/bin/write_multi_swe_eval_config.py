from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def parse_bool(value: str | bool) -> bool:
    if isinstance(value, bool):
        return value
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    raise ValueError(f"invalid boolean value: {value}")


def main() -> None:
    bench_home = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
    eval_dir = bench_home / "evals" / "multi_swe_mini" / "mini_swe_agent" / "default"

    patch_file = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else eval_dir / "predictions.jsonl"
    dataset_file = (
        Path(sys.argv[2]).expanduser().resolve()
        if len(sys.argv) > 2
        else bench_home / "datasets" / "benchmarks" / "multi_swe_mini" / "full" / "train.jsonl"
    )
    repo_dir = Path(
        os.environ.get("MULTI_SWE_REPO_DIR")
        or bench_home / "datasets" / "repos" / "cache" / "repos" / "multi-swe"
    ).expanduser().resolve()
    need_clone = parse_bool(os.environ.get("MULTI_SWE_NEED_CLONE", "true"))

    config = {
        "mode": "evaluation",
        "workdir": str(eval_dir / "workdir"),
        "patch_files": [str(patch_file)],
        "dataset_files": [str(dataset_file)],
        "force_build": False,
        "output_dir": str(eval_dir / "harness-output"),
        "specifics": [],
        "skips": [],
        "repo_dir": str(repo_dir),
        "need_clone": need_clone,
        "global_env": [],
        "clear_env": True,
        "stop_on_error": False,
        "max_workers": 1,
        "max_workers_build_image": 1,
        "max_workers_run_instance": 1,
        "log_dir": str(eval_dir / "logs"),
        "log_level": "INFO",
    }

    eval_dir.mkdir(parents=True, exist_ok=True)
    for key in ("workdir", "output_dir", "repo_dir", "log_dir"):
        Path(config[key]).mkdir(parents=True, exist_ok=True)

    config_path = eval_dir / "config.json"
    config_path.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n")

    print("config:", config_path)
    print("patch_file:", patch_file)
    print("dataset_file:", dataset_file)


if __name__ == "__main__":
    main()
