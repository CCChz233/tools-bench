from __future__ import annotations

import os
from pathlib import Path


def bench_home() -> Path:
    return Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()


def agent_home() -> Path:
    return Path(os.environ.get("AGENT_HOME", bench_home() / "adapters" / "mini_swe_agent")).expanduser().resolve()


def internal_home() -> Path:
    return agent_home() / "internal"


def internal_script(*parts: str) -> Path:
    return internal_home().joinpath(*parts)


def slug(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in value).strip("_")


def resolve_bench_path(value: str | Path) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else bench_home() / path


def id_list_basename(id_list_path: Path) -> str:
    return id_list_path.stem


def toolset_slug(tools: list[str] | None) -> str | None:
    if not tools:
        return None
    return slug(",".join(tools))


def build_run_id(
    *,
    agent: str,
    benchmark: str,
    id_list_name: str,
    model: str,
    tools: list[str] | None = None,
    tool_mode: str | None = None,
    try_num: int | None = None,
    run_id: str | None = None,
    suffix: str | None = None,
) -> str:
    if run_id:
        return run_id
    model_slug = slug(model)
    parts = [agent, benchmark]
    if tools:
        parts.append(f"tools-{toolset_slug(tools)}")
        if tool_mode:
            parts.append(f"mode-{tool_mode}")
    if suffix:
        parts.append(suffix)
    else:
        parts.append(f"ids-{id_list_name}")
    parts.append(f"model-{model_slug}")
    if try_num is not None:
        parts.append(f"try{try_num}")
    return "__".join(parts)


def run_layout(
    *,
    benchmark: str,
    agent: str,
    model: str,
    run_id: str,
) -> tuple[Path, Path]:
    model_slug = slug(model)
    run_dir = bench_home() / "experiments" / benchmark / agent / model_slug / run_id
    eval_dir = bench_home() / "evals" / benchmark / agent / model_slug / run_id
    return run_dir, eval_dir
