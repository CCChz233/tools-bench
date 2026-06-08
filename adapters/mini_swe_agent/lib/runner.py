from __future__ import annotations

import json
import subprocess
import time
from collections import Counter
from pathlib import Path
from typing import Any

from .paths import agent_home, internal_script
from .profiles import build_experiment_spec, load_profile, write_experiment_spec
from .secrets import load_secrets, setup_hf_cache


def _read_ids(path: Path) -> list[str]:
    return [
        line.strip()
        for line in path.read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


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
    if pull_retries <= 0:
        return False
    for attempt in range(1, pull_retries + 1):
        print(f"docker pull attempt {attempt}/{pull_retries}: {image}")
        if subprocess.run(["docker", "pull", image], check=False).returncode == 0:
            return True
        print(f"docker pull failed for {image}")
        time.sleep(5)
    return False


def _docker_rmi(image: str) -> None:
    subprocess.run(["docker", "rmi", image], check=False)


def _mini_config_args(spec: dict[str, Any], extra_config: Path | None = None) -> list[str]:
    agent_config = spec["agent_config"]
    args = [
        "-c",
        agent_config.get("mini_config", "swebench.yaml"),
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


def _conda_cmd(spec: dict[str, Any], *args: str) -> list[str]:
    return ["conda", "run", "--no-capture-output", "-n", spec["conda_env"], *args]


def _run_mini_for_instance(
    spec: dict[str, Any],
    *,
    dataset_dir: Path,
    instance_id: str,
    out_dir: Path,
    extra_config: Path | None,
    log_path: Path,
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
    print("command:", " ".join(cmd))
    with log_path.open("w") as log_file:
        proc = subprocess.run(cmd, stdout=log_file, stderr=subprocess.STDOUT, check=False)
    if log_path.exists():
        print(log_path.read_text(), end="")
    return proc.returncode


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
        "python",
        str(internal_script("tools", "materialize_available_cli_tools.py")),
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
        print("exit_status:", info.get("exit_status"))
        print("submission chars:", len(info.get("submission") or ""))
    else:
        print("exit_status: no trajectory")
    if preds_path.exists():
        patch = json.loads(preds_path.read_text()).get(instance_id, {}).get("model_patch") or ""
        print("pred patch chars:", len(patch))


def _normalize_tool_predictions(spec: dict[str, Any], out_dir: Path) -> None:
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
        raise SystemExit("parallel runner does not support tools; use swebench_verified_tools (sequential)")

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

    print("command:", " ".join(cmd))
    with log_path.open("w") as log_file:
        proc = subprocess.run(cmd, stdout=log_file, stderr=subprocess.STDOUT, check=False)
    if log_path.exists():
        print(log_path.read_text(), end="")
    if proc.returncode != 0:
        print(f"mini command returned status {proc.returncode}")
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
    print("command:", " ".join(cmd))
    with log_path.open("w") as log_file:
        proc = subprocess.run(cmd, stdout=log_file, stderr=subprocess.STDOUT, check=False)
    if log_path.exists():
        print(log_path.read_text(), end="")
    if proc.returncode != 0:
        print(f"mini command returned status {proc.returncode} for {instance_id}")
    return summarize_experiment(spec)


def run_sequential_experiment(spec: dict[str, Any], *, redo_failed: bool = False) -> dict[str, Any]:
    if spec.get("tool_mode") and spec["tool_mode"] != "available_cli":
        raise SystemExit(f"unsupported tool_mode={spec['tool_mode']}; only available_cli is supported")

    run_dir = Path(spec["run_dir"])
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "per-instance-logs").mkdir(parents=True, exist_ok=True)
    if spec.get("tools"):
        for sub in ("datasets", "configs", "tool_outputs", "tool_runtime", "tool_manifests"):
            (run_dir / sub).mkdir(parents=True, exist_ok=True)
    elif spec.get("dataset_mode", "subset") == "subset":
        _prepare_baseline_dataset(spec)

    ids = _read_ids(Path(spec["id_list_path"]))
    docker_cfg = spec.get("docker", {})
    keep_images = bool(docker_cfg.get("keep_images", False))
    pull_retries = int(docker_cfg.get("pull_retries", 5))

    _print_run_header(spec, run_dir)

    for instance_id in ids:
        traj_path = _trajectory_path(run_dir, instance_id)
        if _should_skip(spec, instance_id, redo_failed):
            print(f"SKIP Submitted: {instance_id}")
            continue

        image = _docker_image(instance_id)
        log_path = run_dir / "per-instance-logs" / f"{instance_id}.console.log"
        extra_config: Path | None = None
        dataset_dir = Path(spec["dataset_dir"])

        if spec.get("tools"):
            print()
            print(f"=== TOOLS {instance_id} ===")
            extra_config, instructions, tool_runtime = _materialize_tools(spec, instance_id, run_dir)
            dataset_dir = run_dir / "datasets" / instance_id
            _prepare_tools_dataset(instance_id, dataset_dir, instructions)
            print()
            print(f"=== RUN {instance_id} ===")
            print(f"tool runtime: {tool_runtime}")
        else:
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
            extra_config=extra_config,
            log_path=log_path,
        )
        _print_instance_result(instance_id, traj_path, run_dir / "preds.json")

        if not keep_images:
            print(f"removing image tag: {image}")
            _docker_rmi(image)
        if status != 0:
            print(f"mini command returned status {status} for {instance_id}")

    if spec.get("tools"):
        _normalize_tool_predictions(spec, run_dir)

    return summarize_experiment(spec)


def run_experiment(spec: dict[str, Any], *, redo_failed: bool = False) -> dict[str, Any]:
    runner = spec.get("runner", "sequential")
    if spec.get("tools"):
        return run_sequential_experiment(spec, redo_failed=redo_failed)
    if runner == "parallel":
        return run_parallel_experiment(spec)
    if runner == "single":
        return run_single_experiment(spec)
    return run_sequential_experiment(spec, redo_failed=redo_failed)


def summarize_experiment(spec: dict[str, Any]) -> dict[str, Any]:
    run_dir = Path(spec["run_dir"])
    ids = _instance_ids_for_summary(spec)
    statuses: Counter[str] = Counter()
    for instance_id in ids:
        status = _exit_status(_trajectory_path(run_dir, instance_id)) or "NoTrajectory"
        statuses[status] += 1
    summary = dict(statuses)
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
