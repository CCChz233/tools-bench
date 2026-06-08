from __future__ import annotations

import json
import os
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any

from .paths import (
    agent_home,
    bench_home,
    build_run_id,
    id_list_basename,
    resolve_bench_path,
    run_layout,
    slug,
)

REGISTRY = bench_home() / "adapters" / "registry"
PROFILES_DIR = agent_home() / "profiles"


def _load_yaml_or_json(path: Path) -> dict[str, Any]:
    text = path.read_text()
    if path.suffix == ".json":
        return json.loads(text)
    try:
        import yaml
    except ImportError as exc:
        raise SystemExit(
            "PyYAML is required to load .yaml profiles. "
            "Run with: conda run -n repomem python ... "
            f"({exc})"
        ) from exc
    return yaml.safe_load(text)


def list_profiles() -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for path in sorted(PROFILES_DIR.glob("*")):
        if path.suffix not in {".yaml", ".yml", ".json"}:
            continue
        data = _load_yaml_or_json(path)
        items.append({"id": data["id"], "path": str(path), "runner": data.get("runner", "")})
    return items


def load_profile(profile_id: str) -> dict[str, Any]:
    for suffix in (".yaml", ".yml", ".json"):
        path = PROFILES_DIR / f"{profile_id}{suffix}"
        if path.exists():
            data = _load_yaml_or_json(path)
            if data.get("id") != profile_id:
                raise SystemExit(f"profile id mismatch in {path}: expected {profile_id}, got {data.get('id')}")
            return data
    raise SystemExit(f"unknown profile: {profile_id} (looked in {PROFILES_DIR})")


def load_registry_benchmark(benchmark_id: str) -> dict[str, Any]:
    path = REGISTRY / "benchmarks" / f"{benchmark_id}.json"
    if not path.exists():
        raise SystemExit(f"unknown benchmark: {benchmark_id}")
    return json.loads(path.read_text())


def load_toolset(toolset_id: str) -> dict[str, Any]:
    path = REGISTRY / "toolsets" / f"{toolset_id}.json"
    if not path.exists():
        raise SystemExit(f"unknown toolset: {toolset_id}")
    return json.loads(path.read_text())


def resolve_id_list_path(benchmark_id: str, id_list: str) -> Path:
    benchmark = load_registry_benchmark(benchmark_id)
    id_lists = benchmark.get("id_lists", {})
    if id_list in id_lists:
        return resolve_bench_path(id_lists[id_list])
    path = Path(id_list).expanduser()
    if path.exists():
        return path.resolve()
    raise SystemExit(
        f"unknown id list '{id_list}' for {benchmark_id}; "
        f"valid registry keys: {', '.join(sorted(id_lists))}"
    )


def build_experiment_spec(
    profile: dict[str, Any],
    *,
    id_list: str | None = None,
    model: str | None = None,
    try_num: int | None = None,
    run_id: str | None = None,
    toolset: str | None = None,
    agent_config_overrides: dict[str, Any] | None = None,
    docker_overrides: dict[str, Any] | None = None,
    locagent_refresh: bool | None = None,
    workers: int | None = None,
    slice_value: str | None = None,
    instance_filter: str | None = None,
) -> dict[str, Any]:
    benchmark_id = profile["benchmark"]
    agent_id = profile["agent"]
    benchmark = load_registry_benchmark(benchmark_id)
    dataset_mode = profile.get("dataset_mode", "subset")
    id_list_key = id_list or profile.get("id_list")
    if dataset_mode == "full":
        id_list_key = id_list_key or "all"
    if not id_list_key:
        raise SystemExit(f"profile {profile['id']} requires id_list")
    id_list_path = resolve_id_list_path(benchmark_id, id_list_key)
    id_list_name = id_list_key if id_list_key in benchmark.get("id_lists", {}) else id_list_basename(id_list_path)

    model_name = model or os.environ.get("MSWEA_MODEL") or profile.get("model", "openai/DeepSeek-V4-Flash")

    tools: list[str] | None = None
    tool_mode: str | None = None
    if toolset:
        toolset_data = load_toolset(toolset)
        tools = list(toolset_data["tools"])
        tool_mode = toolset_data.get("mode", "available_cli")
    elif profile.get("toolset"):
        toolset_data = load_toolset(profile["toolset"])
        tools = list(toolset_data["tools"])
        tool_mode = toolset_data.get("mode", profile.get("tool_mode", "available_cli"))
    elif profile.get("tools"):
        tools = list(profile["tools"])
        tool_mode = profile.get("tool_mode", "available_cli")

    run_suffix = profile.get("run_suffix")
    if slice_value or profile.get("slice"):
        run_suffix = f"slice-{(slice_value or profile.get('slice', '')).replace(':', '_')}"
    elif instance_filter or profile.get("instance_filter"):
        run_suffix = f"instance-{slug(instance_filter or profile.get('instance_filter', ''))}"

    final_run_id = build_run_id(
        agent=agent_id,
        benchmark=benchmark_id,
        id_list_name=id_list_name,
        model=model_name,
        tools=tools,
        tool_mode=tool_mode,
        try_num=try_num,
        run_id=run_id,
        suffix=run_suffix,
    )
    run_dir, eval_dir = run_layout(
        benchmark=benchmark_id,
        agent=agent_id,
        model=model_name,
        run_id=final_run_id,
    )

    agent_config = deepcopy(profile.get("agent_config", {}))
    if agent_config_overrides:
        agent_config.update(agent_config_overrides)

    docker = deepcopy(profile.get("docker", {}))
    if docker_overrides:
        docker.update(docker_overrides)

    ids_basename = id_list_basename(id_list_path)
    if tools:
        dataset_dir = run_dir / "datasets"
    elif dataset_mode == "full":
        dataset_dir = resolve_bench_path(benchmark["dataset"]["local_path"]).parent
    else:
        dataset_dir = bench_home() / "datasets" / "benchmarks" / benchmark_id / "subsets" / ids_basename

    tool_model = profile.get("tool_model") or os.environ.get("LOCAGENT_MODEL") or model_name

    return {
        "schema_version": 1,
        "profile": profile["id"],
        "run_id": final_run_id,
        "agent": agent_id,
        "benchmark": benchmark_id,
        "runner": profile.get("runner", "sequential"),
        "dataset_mode": dataset_mode,
        "workers": int(workers if workers is not None else profile.get("workers", 1)),
        "slice": slice_value or profile.get("slice"),
        "instance_filter": instance_filter or profile.get("instance_filter"),
        "id_list_name": id_list_name,
        "id_list_path": str(id_list_path),
        "model": model_name,
        "dataset_path": str(resolve_bench_path(benchmark["dataset"]["local_path"])),
        "dataset_dir": str(dataset_dir),
        "agent_config": agent_config,
        "docker": docker,
        "tools": tools,
        "tool_mode": tool_mode,
        "toolset": toolset or profile.get("toolset"),
        "tool_model": tool_model if tools else None,
        "locagent_cache_mode": profile.get("locagent_cache_mode", "readwrite"),
        "locagent_refresh": bool(
            locagent_refresh if locagent_refresh is not None else profile.get("locagent_refresh", False)
        ),
        "conda_env": profile.get("conda_env", os.environ.get("BENCH_CONDA_ENV", "repomem")),
        "run_dir": str(run_dir),
        "eval_dir": str(eval_dir),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }


def write_experiment_spec(spec: dict[str, Any]) -> Path:
    run_dir = Path(spec["run_dir"])
    run_dir.mkdir(parents=True, exist_ok=True)
    Path(spec["eval_dir"]).mkdir(parents=True, exist_ok=True)
    path = run_dir / "experiment.json"
    path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
    legacy = run_dir / "run_meta.json"
    legacy.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
    return path
