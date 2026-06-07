#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path


BENCH_HOME = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
REGISTRY = BENCH_HOME / "adapters" / "registry"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def resolve_bench_path(value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else BENCH_HOME / path


def slug(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in value).strip("_")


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


def create_experiment(args: argparse.Namespace) -> None:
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
    run_dir = exp_dir
    eval_dir = BENCH_HOME / "evals" / args.benchmark / args.agent / model_slug / run_id
    eval_dir.mkdir(parents=True, exist_ok=True)

    spec = {
        "run_id": run_id,
        "agent": args.agent,
        "benchmark": args.benchmark,
        "id_list_name": args.id_list,
        "id_list_path": str(resolve_bench_path(id_lists[args.id_list])),
        "model": args.model,
        "dataset_path": str(resolve_bench_path(benchmark["dataset"]["local_path"])),
        "run_dir": str(run_dir),
        "eval_dir": str(eval_dir),
        "raw_predictions": str(run_dir / "raw_predictions.jsonl"),
        "normalized_predictions": str(eval_dir / "predictions.jsonl"),
        "prediction_format": benchmark["prediction_format"]["type"],
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    (exp_dir / "experiment.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
    (exp_dir / "README.md").write_text(
        f"# {run_id}\n\n"
        f"- Agent: `{args.agent}`\n"
        f"- Benchmark: `{args.benchmark}`\n"
        f"- ID list: `{args.id_list}`\n"
        f"- Model: `{args.model}`\n"
        f"- Run dir: `{run_dir}`\n"
        f"- Eval dir: `{eval_dir}`\n\n"
        "Write raw agent predictions to `raw_predictions.jsonl`, then normalize them with:\n\n"
        f"```zsh\n{BENCH_HOME}/adapters/mini_swe_agent/bin/benchctl.py normalize {run_id}\n```\n"
    )

    print("experiment:", exp_dir)
    print("run_dir:", run_dir)
    print("eval_dir:", eval_dir)


def normalize_experiment(args: argparse.Namespace) -> None:
    matches = sorted(BENCH_HOME.glob(f"experiments/*/*/*/{args.run_id}/experiment.json"))
    if not matches:
        legacy = BENCH_HOME / "experiments" / "specs" / "active" / args.run_id / "experiment.json"
        if legacy.exists():
            matches = [legacy]
    if len(matches) > 1:
        raise SystemExit(f"multiple experiments named {args.run_id}: {matches}")
    exp_path = matches[0] if matches else BENCH_HOME / "experiments" / "missing" / args.run_id / "experiment.json"
    if not exp_path.exists():
        raise SystemExit(f"missing experiment: {exp_path}")
    spec = load_json(exp_path)
    agent = get_registry_item("agents", spec["agent"])
    converter = resolve_bench_path(agent["prediction_converters"][spec["benchmark"]])
    input_path = Path(args.input or spec["raw_predictions"])
    output_path = Path(args.output or spec["normalized_predictions"])
    subprocess.run(
        ["python", str(converter), str(input_path), str(output_path)],
        check=True,
        cwd=str(BENCH_HOME),
    )


def show_experiment(args: argparse.Namespace) -> None:
    matches = sorted(BENCH_HOME.glob(f"experiments/*/*/*/{args.run_id}/experiment.json"))
    if not matches:
        legacy = BENCH_HOME / "experiments" / "specs" / "active" / args.run_id / "experiment.json"
        if legacy.exists():
            matches = [legacy]
    if len(matches) > 1:
        raise SystemExit(f"multiple experiments named {args.run_id}: {matches}")
    exp_path = matches[0] if matches else BENCH_HOME / "experiments" / "missing" / args.run_id / "experiment.json"
    if not exp_path.exists():
        raise SystemExit(f"missing experiment: {exp_path}")
    print(exp_path.read_text())


def main() -> None:
    parser = argparse.ArgumentParser(description="Local benchmark project control CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list-benchmarks")
    sub.add_parser("list-agents")

    create = sub.add_parser("create")
    create.add_argument("--agent", required=True)
    create.add_argument("--benchmark", required=True)
    create.add_argument("--id-list", required=True)
    create.add_argument("--model", default="openai/DeepSeek-V4-Flash")
    create.add_argument("--run-id")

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
    elif args.cmd == "create":
        create_experiment(args)
    elif args.cmd == "normalize":
        normalize_experiment(args)
    elif args.cmd == "show":
        show_experiment(args)


if __name__ == "__main__":
    main()
