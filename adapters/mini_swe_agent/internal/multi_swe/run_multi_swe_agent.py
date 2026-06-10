#!/usr/bin/env python3
"""Run mini-SWE-agent on Multi-SWE-bench mini instances."""

from __future__ import annotations

import argparse
import copy
import json
import os
import sys
import time
from pathlib import Path

import concurrent.futures

from minisweagent.config import get_config_from_spec
from minisweagent.run.benchmarks.swebench import filter_instances, process_instance
from minisweagent.run.benchmarks.utils.batch_progress import RunBatchProgressManager
from minisweagent.utils.log import add_file_handler, logger
from minisweagent.utils.serialize import UNSET, recursive_merge
from rich.live import Live


def default_config_path() -> Path:
    bench_home = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
    return bench_home / "adapters" / "mini_swe_agent" / "config" / "multi_swe.yaml"


def multi_swe_image_name(row: dict) -> str:
    explicit = row.get("image_name") or row.get("docker_image")
    if explicit:
        return str(explicit).lower()
    return f"mswebench/{row['org']}_m_{row['repo']}:pr-{row['number']}".lower()


def multi_swe_workdir(row: dict) -> str:
    return str(row.get("workdir") or f"/home/{row['repo']}")


def build_problem_statement(row: dict) -> str:
    existing = str(row.get("problem_statement") or "").strip()
    if existing:
        return existing

    parts: list[str] = []
    title = str(row.get("title") or "").strip()
    body = str(row.get("body") or "").strip()
    if title:
        parts.append(title)
    if body:
        parts.append(body)

    for issue in row.get("resolved_issues") or []:
        issue_title = str(issue.get("title") or "").strip()
        issue_body = str(issue.get("body") or "").strip()
        if not issue_title and not issue_body:
            continue
        section = ["", "## Related issue"]
        if issue_title:
            section.append(issue_title)
        if issue_body:
            section.append(issue_body)
        parts.extend(section)

    problem_statement = "\n\n".join(part for part in parts if part).strip()
    if not problem_statement:
        raise ValueError(f"missing problem_statement and insufficient title/body for {row.get('instance_id')}")
    return problem_statement


def load_instances(dataset_path: Path) -> list[dict]:
    instances: list[dict] = []
    for line_number, line in enumerate(dataset_path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        if "instance_id" not in row:
            raise ValueError(f"{dataset_path}:{line_number}: missing instance_id")
        row = dict(row)
        try:
            row["problem_statement"] = build_problem_statement(row)
        except ValueError as exc:
            raise ValueError(f"{dataset_path}:{line_number}: {exc}") from exc
        row["image_name"] = multi_swe_image_name(row)
        row["workdir"] = multi_swe_workdir(row)
        instances.append(row)
    if not instances:
        raise ValueError(f"no instances found in {dataset_path}")
    return instances


def process_multi_swe_instance(
    instance: dict,
    output_dir: Path,
    base_config: dict,
    progress_manager: RunBatchProgressManager,
) -> None:
    config = copy.deepcopy(base_config)
    config.setdefault("environment", {})["cwd"] = instance["workdir"]
    process_instance(instance, output_dir, config, progress_manager)


def build_config(config_specs: list[str], model: str | None) -> dict:
    configs = [get_config_from_spec(spec) for spec in config_specs]
    configs.append(
        {
            "model": {
                "model_name": model or UNSET,
            },
        }
    )
    return recursive_merge(*configs)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run mini-SWE-agent on Multi-SWE-bench mini.")
    parser.add_argument("--dataset", required=True, help="Path to train.jsonl subset")
    parser.add_argument("--output", "-o", required=True, help="Output directory")
    parser.add_argument("--model", "-m", required=True, help="Model name")
    parser.add_argument(
        "--config",
        "-c",
        action="append",
        default=None,
        help="Config file or key=value override. Defaults to adapters/mini_swe_agent/config/multi_swe.yaml",
    )
    parser.add_argument("--workers", "-w", type=int, default=1, help="Parallel workers")
    parser.add_argument("--slice", default="", help="Slice spec, e.g. 0:5")
    parser.add_argument("--filter", default="", help="Regex filter on instance_id")
    parser.add_argument("--shuffle", action="store_true", help="Shuffle instances")
    parser.add_argument("--redo-existing", action="store_true", help="Redo instances already in preds.json")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    dataset_path = Path(args.dataset).expanduser().resolve()
    output_dir = Path(args.output).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    config_specs = args.config or [str(default_config_path())]
    config = build_config(config_specs, args.model)

    add_file_handler(output_dir / "minisweagent.log")
    logger.info("dataset: %s", dataset_path)
    logger.info("output: %s", output_dir)
    logger.info("config specs: %s", config_specs)

    instances = load_instances(dataset_path)
    instances = filter_instances(
        instances,
        filter_spec=args.filter,
        slice_spec=args.slice,
        shuffle=args.shuffle,
    )

    preds_path = output_dir / "preds.json"
    if not args.redo_existing and preds_path.exists():
        existing = set(json.loads(preds_path.read_text()).keys())
        before = len(instances)
        instances = [row for row in instances if row["instance_id"] not in existing]
        logger.info("Skipping %s existing instances (%s -> %s)", len(existing), before, len(instances))

    if not instances:
        logger.info("No instances to run.")
        return

    progress_manager = RunBatchProgressManager(len(instances), output_dir / f"exit_statuses_{time.time()}.yaml")

    def process_futures(futures: dict[concurrent.futures.Future, str]) -> None:
        for future in concurrent.futures.as_completed(futures):
            instance_id = futures[future]
            try:
                future.result()
            except concurrent.futures.CancelledError:
                pass
            except Exception as exc:
                logger.error("Error in future for instance %s: %s", instance_id, exc, exc_info=True)
                progress_manager.on_uncaught_exception(instance_id, exc)

    with Live(progress_manager.render_group, refresh_per_second=4):
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = {
                executor.submit(
                    process_multi_swe_instance,
                    instance,
                    output_dir,
                    config,
                    progress_manager,
                ): instance["instance_id"]
                for instance in instances
            }
            try:
                process_futures(futures)
            except KeyboardInterrupt:
                logger.info("Cancelling pending jobs. Press Ctrl+C again to exit immediately.")
                for future in futures:
                    if not future.running() and not future.done():
                        future.cancel()
                process_futures(futures)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
