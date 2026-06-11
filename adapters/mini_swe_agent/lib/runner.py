from __future__ import annotations

import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any

_print_lock = threading.Lock()
_preds_lock = threading.Lock()

from .paths import agent_home, bench_home, internal_script
from .profiles import build_experiment_spec, load_profile, write_experiment_spec
from .secrets import load_secrets, setup_hf_cache


def _read_ids(path: Path) -> list[str]:
    return [
        line.strip()
        for line in path.read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def _run_ids(spec: dict[str, Any]) -> list[str]:
    ids = _read_ids(Path(spec["id_list_path"]))
    instance_filter = spec.get("instance_filter")
    if not instance_filter:
        return ids
    if instance_filter not in ids:
        raise SystemExit(
            f"instance_filter={instance_filter} is not present in id list {spec['id_list_path']}"
        )
    return [instance_filter]


def _docker_image(instance_id: str) -> str:
    image_id = instance_id.replace("__", "_1776_")
    return f"docker.io/swebench/sweb.eval.x86_64.{image_id}:latest"


def _trajectory_path(run_dir: Path, instance_id: str) -> Path:
    return run_dir / instance_id / f"{instance_id}.traj.json"


def _exit_status(traj_path: Path) -> str | None:
    if not traj_path.exists():
        return None
    return json.loads(traj_path.read_text()).get("info", {}).get("exit_status")


def _instance_ids_for_summary(spec: dict[str, Any]) -> list[str]:
    run_dir = Path(spec["run_dir"])
    id_path = Path(spec["id_list_path"])
    if spec.get("instance_filter"):
        return _run_ids(spec)
    if spec.get("dataset_mode") == "subset" and id_path.exists():
        return _read_ids(id_path)
    trajs = sorted({p.parent.name for p in run_dir.glob("*/*.traj.json")})
    if trajs:
        return trajs
    return _read_ids(id_path) if id_path.exists() else []


def _should_skip(spec: dict[str, Any], instance_id: str, redo_failed: bool) -> bool:
    status = _exit_status(_trajectory_path(Path(spec["run_dir"]), instance_id))
    if status is None:
        return False
    if redo_failed:
        return status == "Submitted"
    return status == "Submitted"


def _docker_pull(image: str, pull_retries: int) -> bool:
    if subprocess.run(["docker", "image", "inspect", image], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        _benchctl_log(f"docker image already present: {image}")
        return True
    if pull_retries <= 0:
        return False
    for attempt in range(1, pull_retries + 1):
        _benchctl_log(f"docker pull attempt {attempt}/{pull_retries}: {image}")
        if subprocess.run(["docker", "pull", image], check=False).returncode == 0:
            return True
        _benchctl_log(f"docker pull failed for {image}")
        time.sleep(5)
    return False


def _docker_rmi(image: str) -> None:
    subprocess.run(["docker", "rmi", image], check=False)


def _mini_config_args(spec: dict[str, Any], extra_config: Path | None = None) -> list[str]:
    agent_config = spec["agent_config"]
    if spec.get("tools"):
        mini_config = str(agent_home() / "config" / "benchmarks" / "swebench_tools.yaml")
    else:
        mini_config = agent_config.get("mini_config", "swebench.yaml")
    args = [
        "-c",
        mini_config,
        "-c",
        f"model.model_kwargs.timeout={agent_config.get('model_timeout', 120)}",
        "-c",
        f"agent.step_limit={agent_config.get('step_limit', 250)}",
        "-c",
        f"agent.cost_limit={agent_config.get('cost_limit', 3.0)}",
        "-c",
        f"agent.wall_time_limit_seconds={agent_config.get('wall_time_limit_seconds', 1800)}",
    ]
    if extra_config is not None:
        args.extend(["-c", str(extra_config)])
    return args


def _mini_swe_agent_source_path() -> Path | None:
    override = os.environ.get("BENCH_MINI_SWE_AGENT_SOURCE")
    if override:
        if override.lower() in {"0", "false", "none"}:
            return None
        return Path(override).expanduser().resolve()
    source = bench_home() / "agents" / "mini_swe_agent" / "source" / "src"
    return source if source.exists() else None


def _pythonpath_env(source: Path) -> str:
    existing = os.environ.get("PYTHONPATH")
    if existing:
        return f"PYTHONPATH={source}{os.pathsep}{existing}"
    return f"PYTHONPATH={source}"


def _conda_cmd(spec: dict[str, Any], *args: str) -> list[str]:
    base = ["conda", "run", "--no-capture-output", "-n", spec["conda_env"]]
    if args and args[0] == "mini-extra" and (source := _mini_swe_agent_source_path()):
        return [
            *base,
            "env",
            _pythonpath_env(source),
            "python",
            "-m",
            "minisweagent.run.utilities.mini_extra",
            *args[1:],
        ]
    return [*base, *args]


def _benchctl_log(message: str = "") -> None:
    with _print_lock:
        print(message, flush=True)


def _format_elapsed(seconds: float) -> str:
    seconds = max(0, int(seconds))
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours:d}h{minutes:02d}m{seconds:02d}s"
    if minutes:
        return f"{minutes:d}m{seconds:02d}s"
    return f"{seconds:d}s"


def _run_mini_subprocess(
    cmd: list[str],
    log_path: Path,
    *,
    stream_to_tty: bool | None = None,
    progress_label: str | None = None,
    progress_interval_seconds: int = 30,
) -> int:
    """Run mini-extra; stream Rich progress to the terminal when interactive."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    command_line = " ".join(cmd)
    header = f"command: {command_line}\n"
    use_tty = stream_to_tty if stream_to_tty is not None else sys.stdout.isatty()

    if use_tty:
        log_path.write_text(header + "note: live mini-swe-agent output below (also minisweagent.log in -o dir)\n")
        proc = subprocess.run(cmd, check=False)
        with log_path.open("a") as log_file:
            log_file.write(f"exit_code: {proc.returncode}\n")
        return proc.returncode

    with log_path.open("w") as log_file:
        log_file.write(header)
        log_file.flush()
        proc = subprocess.Popen(cmd, stdout=log_file, stderr=subprocess.STDOUT)
        start = time.monotonic()
        while True:
            try:
                returncode = proc.wait(timeout=progress_interval_seconds)
                break
            except subprocess.TimeoutExpired:
                if progress_label:
                    elapsed = _format_elapsed(time.monotonic() - start)
                    try:
                        log_size = log_path.stat().st_size
                    except OSError:
                        log_size = 0
                    _benchctl_log(
                        f"{progress_label} running for {elapsed}; "
                        f"log: {log_path} ({log_size} bytes)"
                    )
        log_file.write(f"exit_code: {returncode}\n")
    if stream_to_tty is False:
        return returncode
    if log_path.exists():
        _benchctl_log(log_path.read_text())
    return returncode


def _run_mini_for_instance(
    spec: dict[str, Any],
    *,
    dataset_dir: Path,
    instance_id: str,
    out_dir: Path,
    extra_config: Path | None,
    log_path: Path,
    stream_to_tty: bool | None = None,
    progress_label: str | None = None,
) -> int:
    cmd = [
        *_conda_cmd(
            spec,
            "mini-extra",
            "swebench",
            "--subset",
            str(dataset_dir),
            "--split",
            "test",
            "--filter",
            f"^{instance_id}$",
            "--redo-existing",
            "--workers",
            "1",
            "-m",
            spec["model"],
            *_mini_config_args(spec, extra_config),
            "--environment-class",
            "docker",
            "-o",
            str(out_dir),
        )
    ]
    return _run_mini_subprocess(
        cmd,
        log_path,
        stream_to_tty=stream_to_tty,
        progress_label=progress_label,
    )


def _merge_preds_file(dest: Path, partial: dict[str, Any]) -> None:
    if not partial:
        return
    with _preds_lock:
        existing: dict[str, Any] = {}
        if dest.exists():
            existing = json.loads(dest.read_text())
        existing.update(partial)
        dest.write_text(json.dumps(existing, indent=2) + "\n")


def _finalize_worker_output(run_dir: Path, instance_id: str, worker_out: Path) -> None:
    traj_src = worker_out / instance_id / f"{instance_id}.traj.json"
    traj_dst = _trajectory_path(run_dir, instance_id)
    if traj_src.exists():
        traj_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(traj_src, traj_dst)

    preds_src = worker_out / "preds.json"
    if preds_src.exists():
        _merge_preds_file(run_dir / "preds.json", json.loads(preds_src.read_text()))

    shutil.rmtree(worker_out, ignore_errors=True)


def _prepare_baseline_dataset(spec: dict[str, Any]) -> None:
    ids_path = Path(spec["id_list_path"])
    dataset_dir = Path(spec["dataset_dir"])
    script = internal_script("datasets", "make_verified_dataset_from_ids.py")
    subprocess.run(["python", str(script), str(ids_path), str(dataset_dir)], check=True)


def _materialize_tools(spec: dict[str, Any], instance_id: str, out_dir: Path) -> tuple[Path, Path, Path]:
    tool_runtime = out_dir / "tool_runtime" / instance_id
    tool_config = out_dir / "configs" / f"{instance_id}.tools.yaml"
    tool_manifest = out_dir / "tool_manifests" / f"{instance_id}.json"
    instructions = out_dir / "tool_manifests" / f"{instance_id}.instructions.txt"
    for path in (tool_runtime, tool_config.parent, tool_manifest.parent, out_dir / "tool_outputs"):
        path.mkdir(parents=True, exist_ok=True)

    cmd = [
        *_conda_cmd(
            spec,
            "python",
            str(internal_script("tools", "materialize_available_cli_tools.py")),
        ),
        "--instance-id",
        instance_id,
        "--tools",
        ",".join(spec["tools"]),
        "--tool-model",
        spec["tool_model"],
        "--dataset",
        "SWE-bench/SWE-bench_Verified",
        "--split",
        "test",
        "--tool-output-root",
        str(out_dir / "tool_outputs"),
        "--runtime-dir",
        str(tool_runtime),
        "--config-path",
        str(tool_config),
        "--manifest-path",
        str(tool_manifest),
        "--instructions-path",
        str(instructions),
        "--locagent-cache-mode",
        spec["locagent_cache_mode"],
    ]
    if spec.get("locagent_refresh"):
        cmd.append("--locagent-refresh")
    subprocess.run(cmd, check=True)
    return tool_config, instructions, tool_runtime


def _prepare_tools_dataset(instance_id: str, dataset_dir: Path, instructions: Path) -> None:
    script = internal_script("datasets", "make_verified_dataset_with_available_cli_tools.py")
    subprocess.run(
        ["python", str(script), instance_id, str(dataset_dir), "--instructions-path", str(instructions)],
        check=True,
    )


def _print_instance_result(instance_id: str, traj_path: Path, preds_path: Path) -> None:
    if traj_path.exists():
        info = json.loads(traj_path.read_text()).get("info", {})
        _benchctl_log(f"exit_status: {info.get('exit_status')}")
        _benchctl_log(f"submission chars: {len(info.get('submission') or '')}")
    else:
        _benchctl_log("exit_status: no trajectory")
    if preds_path.exists():
        patch = json.loads(preds_path.read_text()).get(instance_id, {}).get("model_patch") or ""
        _benchctl_log(f"pred patch chars: {len(patch)}")


def _normalize_predictions(spec: dict[str, Any], out_dir: Path) -> None:
    preds = out_dir / "preds.json"
    if not preds.exists():
        return
    eval_dir = Path(spec["eval_dir"])
    eval_dir.mkdir(parents=True, exist_ok=True)
    script = agent_home() / "swebench_verified" / "normalize_predictions.py"
    subprocess.run(["python", str(script), str(preds), str(eval_dir / "predictions.jsonl")], check=True)


def _print_run_header(spec: dict[str, Any], run_dir: Path) -> None:
    print()
    print(f"profile: {spec['profile']}")
    print(f"runner: {spec.get('runner', 'sequential')}")
    print(f"run id: {spec['run_id']}")
    print(f"ids: {spec['id_list_path']}")
    print(f"model: {spec['model']}")
    print(f"output: {run_dir}")
    print(f"agent_config: {spec['agent_config']}")
    if spec.get("workers"):
        print(f"workers: {spec['workers']}")
    if spec.get("slice"):
        print(f"slice: {spec['slice']}")
    if spec.get("instance_filter"):
        print(f"instance: {spec['instance_filter']}")
    if spec.get("tools"):
        print(f"tools: {spec['tools']}")
        print(f"eval: {spec['eval_dir']}")
    print()


def run_parallel_experiment(spec: dict[str, Any]) -> dict[str, Any]:
    if spec.get("tools"):
        raise SystemExit(
            "profile runner=parallel is baseline-only; for tools use swebench_verified_tools with --workers N"
        )

    run_dir = Path(spec["run_dir"])
    run_dir.mkdir(parents=True, exist_ok=True)
    if spec.get("dataset_mode") == "subset":
        _prepare_baseline_dataset(spec)

    dataset_dir = Path(spec["dataset_dir"])
    log_path = run_dir / "console.log"
    _print_run_header(spec, run_dir)

    cmd = [
        *_conda_cmd(
            spec,
            "mini-extra",
            "swebench",
            "--subset",
            str(dataset_dir),
            "--split",
            "test",
            "--workers",
            str(spec.get("workers", 1)),
            "-m",
            spec["model"],
            *_mini_config_args(spec),
            "--environment-class",
            "docker",
            "-o",
            str(run_dir),
        )
    ]
    if spec.get("slice"):
        cmd.extend(["--slice", spec["slice"]])
    if spec.get("instance_filter"):
        cmd.extend(["--filter", f"^{spec['instance_filter']}$"])

    proc = _run_mini_subprocess(cmd, log_path, progress_label="[benchctl parallel]")
    if proc != 0:
        print(f"mini command returned status {proc}")
    _normalize_predictions(spec, run_dir)
    return summarize_experiment(spec)


def run_single_experiment(spec: dict[str, Any]) -> dict[str, Any]:
    instance_id = spec.get("instance_filter")
    if not instance_id:
        raise SystemExit("single runner requires instance_filter")

    run_dir = Path(spec["run_dir"])
    run_dir.mkdir(parents=True, exist_ok=True)
    single_ids = run_dir / "single_instance_ids.txt"
    single_ids.write_text(f"{instance_id}\n")
    single_subset = run_dir / "single_subset"
    script = internal_script("datasets", "make_verified_dataset_from_ids.py")
    subprocess.run(["python", str(script), str(single_ids), str(single_subset)], check=True)

    _print_run_header(spec, run_dir)
    traj_out = run_dir / instance_id / f"{instance_id}.traj.json"
    traj_out.parent.mkdir(parents=True, exist_ok=True)
    log_path = run_dir / "per-instance-logs" / f"{instance_id}.console.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        *_conda_cmd(
            spec,
            "mini-extra",
            "swebench-single",
            "--subset",
            str(single_subset),
            "--split",
            "test",
            "-i",
            instance_id,
            "-m",
            spec["model"],
            *_mini_config_args(spec),
            "--environment-class",
            "docker",
            "-y",
            "--exit-immediately",
            "-o",
            str(traj_out),
        )
    ]
    proc = _run_mini_subprocess(cmd, log_path, progress_label=f"[benchctl single] {instance_id}")
    if proc != 0:
        print(f"mini command returned status {proc} for {instance_id}")
    _normalize_predictions(spec, run_dir)
    return summarize_experiment(spec)


def _execute_tools_instance(
    spec: dict[str, Any],
    *,
    instance_id: str,
    index: int,
    total: int,
    redo_failed: bool,
    isolated_output: bool,
) -> None:
    run_dir = Path(spec["run_dir"])
    traj_path = _trajectory_path(run_dir, instance_id)
    if _should_skip(spec, instance_id, redo_failed):
        _benchctl_log(f"SKIP Submitted [{index}/{total}]: {instance_id}")
        return

    _benchctl_log(f"\n[benchctl {index}/{total}] {instance_id}")

    image = _docker_image(instance_id)
    log_path = run_dir / "per-instance-logs" / f"{instance_id}.console.log"
    docker_cfg = spec.get("docker", {})
    keep_images = bool(docker_cfg.get("keep_images", False)) or os.environ.get("BENCH_KEEP_IMAGES") == "1"
    pull_retries = int(docker_cfg.get("pull_retries", 5))

    _benchctl_log(f"image: {image}")
    if not _docker_pull(image, pull_retries):
        _benchctl_log(f"SKIP pull failed after {pull_retries} attempts: {instance_id}")
        return

    _benchctl_log("")
    _benchctl_log(f"=== TOOLS {instance_id} ===")
    extra_config, instructions, tool_runtime = _materialize_tools(spec, instance_id, run_dir)
    dataset_dir = run_dir / "datasets" / instance_id
    _prepare_tools_dataset(instance_id, dataset_dir, instructions)
    _benchctl_log("")
    _benchctl_log(f"=== RUN {instance_id} ===")
    _benchctl_log(f"tool runtime: {tool_runtime}")
    _benchctl_log(f"image: {image}")
    _benchctl_log(f"dataset: {dataset_dir}")
    _benchctl_log(f"log: {log_path}")

    mini_out = run_dir / ".worker_out" / instance_id if isolated_output else run_dir
    if isolated_output:
        mini_out.mkdir(parents=True, exist_ok=True)

    status = _run_mini_for_instance(
        spec,
        dataset_dir=dataset_dir,
        instance_id=instance_id,
        out_dir=mini_out,
        extra_config=extra_config,
        log_path=log_path,
        stream_to_tty=False if isolated_output else None,
        progress_label=f"[benchctl {index}/{total}] {instance_id}",
    )

    if isolated_output:
        _finalize_worker_output(run_dir, instance_id, mini_out)

    _print_instance_result(instance_id, traj_path, run_dir / "preds.json")

    if not keep_images:
        _benchctl_log(f"removing image tag: {image}")
        _docker_rmi(image)
    if status != 0:
        _benchctl_log(f"mini command returned status {status} for {instance_id}")


def run_tools_experiment(spec: dict[str, Any], *, redo_failed: bool = False) -> dict[str, Any]:
    if spec.get("tool_mode") and spec["tool_mode"] != "available_cli":
        raise SystemExit(f"unsupported tool_mode={spec['tool_mode']}; only available_cli is supported")

    run_dir = Path(spec["run_dir"])
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "per-instance-logs").mkdir(parents=True, exist_ok=True)
    for sub in ("datasets", "configs", "tool_outputs", "tool_runtime", "tool_manifests"):
        (run_dir / sub).mkdir(parents=True, exist_ok=True)

    ids = _run_ids(spec)
    workers = max(1, int(spec.get("workers", 1)))
    isolated_output = workers > 1

    _print_run_header(spec, run_dir)
    if workers > 1:
        _benchctl_log(f"tools parallel: {workers} workers (registry tools: {', '.join(spec['tools'])})")

    total = len(ids)
    pending = [(index, instance_id) for index, instance_id in enumerate(ids, start=1)]

    def run_one(item: tuple[int, str]) -> None:
        index, instance_id = item
        _execute_tools_instance(
            spec,
            instance_id=instance_id,
            index=index,
            total=total,
            redo_failed=redo_failed,
            isolated_output=isolated_output,
        )

    if workers == 1:
        for item in pending:
            run_one(item)
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(run_one, item): item[1] for item in pending}
            completed = 0
            try:
                for future in concurrent.futures.as_completed(futures):
                    instance_id = futures[future]
                    try:
                        future.result()
                    except Exception as exc:
                        _benchctl_log(f"ERROR {instance_id}: {exc}")
                    completed += 1
                    _benchctl_log(f"tools progress: {completed}/{total} finished")
            except KeyboardInterrupt:
                _benchctl_log("Cancelling pending jobs. Press Ctrl+C again to exit immediately.")
                for future in futures:
                    if not future.running() and not future.done():
                        future.cancel()
                for future in concurrent.futures.as_completed(futures):
                    if future.cancelled():
                        continue
                    try:
                        future.result()
                    except Exception:
                        pass
                raise

    _normalize_predictions(spec, run_dir)
    return summarize_experiment(spec)


def run_sequential_experiment(spec: dict[str, Any], *, redo_failed: bool = False) -> dict[str, Any]:
    if spec.get("tools"):
        return run_tools_experiment(spec, redo_failed=redo_failed)

    run_dir = Path(spec["run_dir"])
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "per-instance-logs").mkdir(parents=True, exist_ok=True)
    if spec.get("dataset_mode", "subset") == "subset":
        _prepare_baseline_dataset(spec)

    ids = _run_ids(spec)
    docker_cfg = spec.get("docker", {})
    keep_images = bool(docker_cfg.get("keep_images", False)) or os.environ.get("BENCH_KEEP_IMAGES") == "1"
    pull_retries = int(docker_cfg.get("pull_retries", 5))

    _print_run_header(spec, run_dir)

    total = len(ids)
    for index, instance_id in enumerate(ids, start=1):
        traj_path = _trajectory_path(run_dir, instance_id)
        if _should_skip(spec, instance_id, redo_failed):
            print(f"SKIP Submitted [{index}/{total}]: {instance_id}")
            continue

        print(f"\n[benchctl {index}/{total}] {instance_id}")

        image = _docker_image(instance_id)
        log_path = run_dir / "per-instance-logs" / f"{instance_id}.console.log"
        dataset_dir = Path(spec["dataset_dir"])

        print()
        print(f"=== RUN {instance_id} ===")
        print(f"image: {image}")
        print(f"dataset: {dataset_dir}")
        print(f"log: {log_path}")

        if not _docker_pull(image, pull_retries):
            print(f"SKIP pull failed after {pull_retries} attempts: {instance_id}")
            continue

        status = _run_mini_for_instance(
            spec,
            dataset_dir=dataset_dir,
            instance_id=instance_id,
            out_dir=run_dir,
            extra_config=None,
            log_path=log_path,
            progress_label=f"[benchctl {index}/{total}] {instance_id}",
        )
        _print_instance_result(instance_id, traj_path, run_dir / "preds.json")

        if not keep_images:
            print(f"removing image tag: {image}")
            _docker_rmi(image)
        if status != 0:
            print(f"mini command returned status {status} for {instance_id}")

    _normalize_predictions(spec, run_dir)
    return summarize_experiment(spec)


def run_experiment(spec: dict[str, Any], *, redo_failed: bool = False) -> dict[str, Any]:
    runner = spec.get("runner", "sequential")
    if spec.get("tools"):
        return run_tools_experiment(spec, redo_failed=redo_failed)
    if runner == "parallel":
        return run_parallel_experiment(spec)
    if runner == "single":
        return run_single_experiment(spec)
    return run_sequential_experiment(spec, redo_failed=redo_failed)


def _tidy_run_dir(run_dir: Path) -> None:
    """Move scattered mini-extra artifacts into logs/."""
    logs_dir = run_dir / "logs"
    exit_dir = logs_dir / "exit_statuses"
    exit_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted(run_dir.glob("exit_statuses_*.yaml")):
        path.rename(exit_dir / path.name)
    mini_log = run_dir / "minisweagent.log"
    if mini_log.exists():
        logs_dir.mkdir(parents=True, exist_ok=True)
        dest = logs_dir / "minisweagent.log"
        if dest.exists():
            dest.write_text(dest.read_text() + mini_log.read_text())
            mini_log.unlink()
        else:
            mini_log.rename(dest)


def _write_run_readme(spec: dict[str, Any], summary: dict[str, Any]) -> None:
    run_dir = Path(spec["run_dir"])
    tools = spec.get("tools") or []
    lines = [
        f"# Run `{spec['run_id']}`",
        "",
        "| Field | Value |",
        "|-------|-------|",
        f"| profile | `{spec.get('profile', '')}` |",
        f"| benchmark | `{spec['benchmark']}` |",
        f"| model | `{spec['model']}` |",
        f"| id_list | `{spec.get('id_list_name', '')}` |",
        f"| tools | `{', '.join(tools) or 'none'}` |",
        f"| workers | `{spec.get('workers', 1)}` |",
        f"| created_at | `{spec.get('created_at', '')}` |",
        "",
        "## Summary",
        "",
        "```json",
        json.dumps(summary, indent=2, ensure_ascii=False),
        "```",
        "",
        "## Key paths",
        "",
        f"- **preds**: `{run_dir / 'preds.json'}`",
        f"- **spec**: `{run_dir / 'experiment.json'}`",
        f"- **eval**: `{spec.get('eval_dir', '')}`",
        "",
        "Layout: `docs/platform_reference.md`",
        "",
    ]
    (run_dir / "README.md").write_text("\n".join(lines))


def summarize_experiment(spec: dict[str, Any]) -> dict[str, Any]:
    run_dir = Path(spec["run_dir"])
    ids = _instance_ids_for_summary(spec)
    statuses: Counter[str] = Counter()
    for instance_id in ids:
        status = _exit_status(_trajectory_path(run_dir, instance_id)) or "NoTrajectory"
        statuses[status] += 1
    summary = dict(statuses)
    _tidy_run_dir(run_dir)
    _write_run_readme(spec, summary)
    print()
    print("Done. Summary:")
    print(summary)
    print(f"output: {run_dir}")
    if spec.get("eval_dir"):
        print(f"eval: {spec['eval_dir']}")
    return summary


def run_from_cli(
    *,
    profile_id: str,
    id_list: str | None = None,
    model: str | None = None,
    try_num: int | None = None,
    run_id: str | None = None,
    toolset: str | None = None,
    step_limit: int | None = None,
    wall_time_limit_seconds: int | None = None,
    model_timeout: int | None = None,
    workers: int | None = None,
    slice_value: str | None = None,
    instance_filter: str | None = None,
    from_experiment: Path | None = None,
    redo_failed: bool = False,
    locagent_refresh: bool | None = None,
) -> dict[str, Any]:
    load_secrets()
    setup_hf_cache()

    if from_experiment is not None:
        spec = json.loads(from_experiment.read_text())
    else:
        profile = load_profile(profile_id)
        agent_overrides: dict[str, Any] = {}
        if step_limit is not None:
            agent_overrides["step_limit"] = step_limit
        if wall_time_limit_seconds is not None:
            agent_overrides["wall_time_limit_seconds"] = wall_time_limit_seconds
        if model_timeout is not None:
            agent_overrides["model_timeout"] = model_timeout
        spec = build_experiment_spec(
            profile,
            id_list=id_list,
            model=model,
            try_num=try_num,
            run_id=run_id,
            toolset=toolset,
            agent_config_overrides=agent_overrides or None,
            locagent_refresh=locagent_refresh,
            workers=workers,
            slice_value=slice_value,
            instance_filter=instance_filter,
        )
        write_experiment_spec(spec)

    print(f"experiment: {Path(spec['run_dir']) / 'experiment.json'}")
    summarize = run_experiment(spec, redo_failed=redo_failed)
    spec["summary"] = summarize
    Path(spec["run_dir"]).joinpath("experiment.json").write_text(
        json.dumps(spec, indent=2, ensure_ascii=False) + "\n"
    )
    return spec
