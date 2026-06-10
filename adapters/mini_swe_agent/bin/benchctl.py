#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

AGENT_HOME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AGENT_HOME))

from lib.paths import bench_home, resolve_bench_path, slug  # noqa: E402
from lib.profiles import (  # noqa: E402
    build_experiment_spec,
    list_profiles,
    load_profile,
    write_experiment_spec,
)
from lib.runner import run_from_cli, summarize_experiment  # noqa: E402
from lib.secrets import load_secrets, setup_hf_cache  # noqa: E402

BENCH_HOME = bench_home()
REGISTRY = BENCH_HOME / "adapters" / "registry"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def registry_items(kind: str) -> list[dict]:
    return [load_json(path) for path in sorted((REGISTRY / kind).glob("*.json"))]


def get_registry_item(kind: str, item_id: str) -> dict:
    path = REGISTRY / kind / f"{item_id}.json"
    if not path.exists():
        raise SystemExit(f"unknown {kind[:-1]} id: {item_id}")
    return load_json(path)


def list_items(kind: str) -> None:
    for item in registry_items(kind):
        print(f"{item['id']}\t{item.get('name', '')}")


def find_experiment_path(run_id: str) -> Path:
    matches = sorted(BENCH_HOME.glob(f"experiments/*/*/*/{run_id}/experiment.json"))
    if not matches:
        legacy = BENCH_HOME / "experiments" / "specs" / "active" / run_id / "experiment.json"
        if legacy.exists():
            matches = [legacy]
    if len(matches) > 1:
        raise SystemExit(f"multiple experiments named {run_id}: {matches}")
    if not matches:
        raise SystemExit(f"missing experiment: {run_id}")
    return matches[0]


def create_experiment(args: argparse.Namespace) -> None:
    load_secrets()
    profile = load_profile(args.profile) if args.profile else None
    if profile:
        spec = build_experiment_spec(
            profile,
            id_list=args.id_list,
            model=args.model,
            try_num=args.try_num,
            run_id=args.run_id,
            toolset=args.toolset,
        )
        write_experiment_spec(spec)
        exp_path = Path(spec["run_dir"]) / "experiment.json"
        print("experiment:", exp_path)
        print("run_dir:", spec["run_dir"])
        print("eval_dir:", spec["eval_dir"])
        return

    agent = get_registry_item("agents", args.agent)
    benchmark = get_registry_item("benchmarks", args.benchmark)
    id_lists = benchmark.get("id_lists", {})
    if args.id_list not in id_lists:
        valid = ", ".join(sorted(id_lists))
        raise SystemExit(f"unknown id list '{args.id_list}' for {args.benchmark}; valid: {valid}")

    run_id = args.run_id or "__".join(
        [
            args.agent,
            args.benchmark,
            args.id_list,
            args.model.replace("/", "-"),
            datetime.now().strftime("%Y%m%d_%H%M%S"),
        ]
    )

    model_slug = slug(args.model)
    exp_dir = BENCH_HOME / "experiments" / args.benchmark / args.agent / model_slug / run_id
    exp_dir.mkdir(parents=True, exist_ok=False)
    eval_dir = BENCH_HOME / "evals" / args.benchmark / args.agent / model_slug / run_id
    eval_dir.mkdir(parents=True, exist_ok=True)

    spec = {
        "schema_version": 1,
        "run_id": run_id,
        "agent": args.agent,
        "benchmark": args.benchmark,
        "id_list_name": args.id_list,
        "id_list_path": str(resolve_bench_path(id_lists[args.id_list])),
        "model": args.model,
        "dataset_path": str(resolve_bench_path(benchmark["dataset"]["local_path"])),
        "run_dir": str(exp_dir),
        "eval_dir": str(eval_dir),
        "raw_predictions": str(exp_dir / "raw_predictions.jsonl"),
        "normalized_predictions": str(eval_dir / "predictions.jsonl"),
        "prediction_format": benchmark["prediction_format"]["type"],
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    (exp_dir / "experiment.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
    print("experiment:", exp_dir / "experiment.json")
    print("run_dir:", exp_dir)
    print("eval_dir:", eval_dir)


def run_experiment_cmd(args: argparse.Namespace) -> None:
    from_experiment = Path(args.from_experiment).expanduser().resolve() if args.from_experiment else None
    run_from_cli(
        profile_id=args.profile or "swebench_verified_baseline",
        id_list=args.id_list,
        model=args.model,
        try_num=args.try_num,
        run_id=args.run_id,
        toolset=args.toolset,
        step_limit=args.step_limit,
        wall_time_limit_seconds=args.wall_time_limit_seconds,
        model_timeout=args.model_timeout,
        from_experiment=from_experiment,
        redo_failed=args.redo_failed,
        locagent_refresh=True if args.locagent_refresh else None,
        workers=args.workers,
        slice_value=args.slice,
        instance_filter=args.instance_filter,
    )


def summarize_cmd(args: argparse.Namespace) -> None:
    load_secrets()
    setup_hf_cache()
    spec = json.loads(find_experiment_path(args.run_id).read_text())
    summarize_experiment(spec)


def list_runs_cmd(args: argparse.Namespace) -> None:
    pattern = "experiments/*/*/*/*/experiment.json"
    if args.benchmark:
        pattern = f"experiments/{args.benchmark}/*/*/*/experiment.json"
    for path in sorted(BENCH_HOME.glob(pattern)):
        spec = load_json(path)
        summary = spec.get("summary", {})
        print(
            f"{spec.get('run_id')}\t"
            f"profile={spec.get('profile', '-')}\t"
            f"model={spec.get('model', '-')}\t"
            f"summary={summary}"
        )


def normalize_experiment(args: argparse.Namespace) -> None:
    exp_path = find_experiment_path(args.run_id)
    spec = load_json(exp_path)
    agent = get_registry_item("agents", spec["agent"])
    converter = resolve_bench_path(agent["prediction_converters"][spec["benchmark"]])
    input_path = Path(args.input or spec.get("raw_predictions", Path(spec["run_dir"]) / "preds.json"))
    output_path = Path(args.output or spec.get("normalized_predictions", Path(spec["eval_dir"]) / "predictions.jsonl"))
    subprocess.run(
        ["python", str(converter), str(input_path), str(output_path)],
        check=True,
        cwd=str(BENCH_HOME),
    )


def show_experiment(args: argparse.Namespace) -> None:
    print(find_experiment_path(args.run_id).read_text())


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark platform control CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list-benchmarks")
    sub.add_parser("list-agents")
    sub.add_parser("list-profiles")

    create = sub.add_parser("create", help="Create experiment.json without running")
    create.add_argument("--profile", help="Use a versioned profile from adapters/mini_swe_agent/profiles/")
    create.add_argument("--agent")
    create.add_argument("--benchmark")
    create.add_argument("--id-list")
    create.add_argument("--model", default="openai/DeepSeek-V4-Flash")
    create.add_argument("--toolset")
    create.add_argument("--try", dest="try_num", type=int)
    create.add_argument("--run-id")

    run = sub.add_parser("run", help="Run an experiment from a profile or existing experiment.json")
    run.add_argument("--profile", default="swebench_verified_baseline")
    run.add_argument("--id-list", help="Registry id-list key or path to ids.txt")
    run.add_argument("--model")
    run.add_argument("--toolset")
    run.add_argument("--try", dest="try_num", type=int)
    run.add_argument("--run-id")
    run.add_argument("--step-limit", type=int)
    run.add_argument("--wall-time-limit-seconds", type=int)
    run.add_argument("--model-timeout", type=int)
    run.add_argument("--from-experiment", help="Rerun from an existing experiment.json path")
    run.add_argument("--redo-failed", action="store_true", help="Skip only Submitted instances")
    run.add_argument("--locagent-refresh", action="store_true", help="Force LocAgent cache refresh (tools profile)")
    run.add_argument("--workers", type=int, help="Parallel instance workers (tools profile or parallel profile)")
    run.add_argument("--slice", help="Dataset slice for parallel runner, e.g. 0:5")
    run.add_argument("--instance-filter", help="Single instance id for single runner")

    summarize = sub.add_parser("summarize", help="Print exit-status summary for a run")
    summarize.add_argument("run_id")

    list_runs = sub.add_parser("list-runs")
    list_runs.add_argument("--benchmark")

    normalize = sub.add_parser("normalize")
    normalize.add_argument("run_id")
    normalize.add_argument("--input")
    normalize.add_argument("--output")

    show = sub.add_parser("show")
    show.add_argument("run_id")

    args = parser.parse_args()
    if args.cmd == "list-benchmarks":
        list_items("benchmarks")
    elif args.cmd == "list-agents":
        list_items("agents")
    elif args.cmd == "list-profiles":
        for item in list_profiles():
            print(f"{item['id']}\t{item['runner']}\t{item['path']}")
    elif args.cmd == "create":
        if args.profile:
            create_experiment(args)
        elif not (args.agent and args.benchmark and args.id_list):
            raise SystemExit("create requires --profile or (--agent, --benchmark, --id-list)")
        else:
            create_experiment(args)
    elif args.cmd == "run":
        run_experiment_cmd(args)
    elif args.cmd == "summarize":
        summarize_cmd(args)
    elif args.cmd == "list-runs":
        list_runs_cmd(args)
    elif args.cmd == "normalize":
        normalize_experiment(args)
    elif args.cmd == "show":
        show_experiment(args)


if __name__ == "__main__":
    main()
