from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path


BENCH_HOME = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
DEFAULT_DATASET = "SWE-bench/SWE-bench_Verified"
DEFAULT_SPLIT = "test"


def slug(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in value).strip("_")


def load_registry_tool(tool_id: str) -> dict[str, object]:
    path = BENCH_HOME / "adapters" / "registry" / "tools" / f"{tool_id}.json"
    if not path.exists():
        raise SystemExit(f"missing registry tool: {path}")
    return json.loads(path.read_text())


def resolve_agent_instructions_path(tool_id: str, registry: dict[str, object]) -> Path:
    rel = str(registry.get("agent_instructions") or f"adapters/tools/{tool_id}/agent_instructions.md")
    path = (BENCH_HOME / rel).expanduser().resolve()
    if not path.exists():
        raise SystemExit(f"missing agent instructions for {tool_id}: {path}")
    return path


def load_agent_instructions(tool_id: str) -> tuple[str, Path]:
    registry = load_registry_tool(tool_id)
    path = resolve_agent_instructions_path(tool_id, registry)
    return path.read_text().strip(), path


def attach_agent_instructions(tool: dict[str, object]) -> None:
    tool_id = str(tool["id"])
    text, path = load_agent_instructions(tool_id)
    tool["agent_instructions"] = text
    tool["agent_instructions_path"] = str(path)
    tool["instruction"] = text.splitlines()[0] if text else tool.get("instruction", "")


def tool_defs() -> dict[str, dict[str, object]]:
    return {
        "aider_repomap": {
            "name": "Aider RepoMap",
            "cli_name": "repomap",
            "host_bin": str(BENCH_HOME / "adapters" / "tools" / "aider_repomap" / "bin" / "repomap"),
            "source_cli": str(BENCH_HOME / "adapters" / "tools" / "aider_repomap" / "cli" / "repomap_cli.py"),
            "generator": str(BENCH_HOME / "adapters" / "tools" / "aider_repomap" / "cli" / "generate_map.py"),
            "source_path": str(BENCH_HOME / "tools" / "aider_repomap" / "source"),
            "subdir": "aider_repomap",
            "map_tokens": 2048,
            "instruction": (
                "Run `repomap show` or `repomap search <term>` to inspect the "
                "precomputed Aider repository map."
            ),
        },
        "loc_agent": {
            "name": "LocAgent",
            "cli_name": "locagent",
            "host_bin": str(BENCH_HOME / "adapters" / "tools" / "loc_agent" / "bin" / "locagent"),
            "subdir": "loc_agent",
            "instruction": (
                "Run `locagent locate --format markdown` to inspect suggested files/functions. "
                "Treat the output as a hint and verify it before editing."
            ),
            "json_env": "LOCAGENT_HINT_JSON",
            "markdown_env": "LOCAGENT_HINT_MD",
        },
        "repo_graph": {
            "name": "RepoGraph",
            "cli_name": "repograph",
            "host_bin": str(BENCH_HOME / "adapters" / "tools" / "repo_graph" / "bin" / "repograph"),
            "source_cli": str(BENCH_HOME / "adapters" / "tools" / "repo_graph" / "cli" / "repo_graph_cli.py"),
            "subdir": "repo_graph",
            "instruction": (
                "Run `repograph search <term>` or `search_repo <term>` to inspect Python "
                "definitions and references in the repository."
            ),
        }
    }


def docker_image(instance_id: str) -> str:
    image_id = instance_id.replace("__", "_1776_")
    return f"docker.io/swebench/sweb.eval.x86_64.{image_id}:latest"


def load_problem_statement(instance_id: str) -> str:
    dataset_path = BENCH_HOME / "datasets" / "benchmarks" / "swebench_verified" / "full" / "test.jsonl"
    if not dataset_path.exists():
        return ""
    with dataset_path.open() as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("instance_id") == instance_id:
                return str(row.get("problem_statement") or "")
    return ""


def copy_testbed_from_image(instance_id: str, repo_dir: Path, log_path: Path) -> None:
    image = docker_image(instance_id)
    repo_dir.mkdir(parents=True, exist_ok=True)
    create = subprocess.run(
        ["docker", "create", "--platform", "linux/amd64", image, "sleep", "1d"],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    log_chunks = [
        f"$ docker create --platform linux/amd64 {image} sleep 1d",
        create.stdout,
        create.stderr,
    ]
    container_id = next((line.strip() for line in reversed(create.stdout.splitlines()) if line.strip()), "")
    if create.returncode != 0 or not container_id:
        log_path.write_text("\n".join(log_chunks))
        raise SystemExit(f"failed to create Docker container from {image}")
    try:
        copy = subprocess.run(
            ["docker", "cp", f"{container_id}:/testbed/.", str(repo_dir)],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        log_chunks.extend([f"$ docker cp {container_id}:/testbed/. {repo_dir}", copy.stdout, copy.stderr])
        if copy.returncode != 0:
            raise SystemExit(f"failed to copy /testbed from {image}")
    finally:
        cleanup = subprocess.run(
            ["docker", "rm", "-f", container_id],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        log_chunks.extend([f"$ docker rm -f {container_id}", cleanup.stdout, cleanup.stderr])
        log_path.write_text("\n".join(log_chunks))


def write_aider_repomap_shim(bin_dir: Path) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    path = bin_dir / "repomap"
    path.write_text(
        """#!/usr/bin/env bash
set -euo pipefail
tool_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export AIDER_REPOMAP_DIR="${AIDER_REPOMAP_DIR:-$tool_root/aider_repomap}"
exec python "$tool_root/aider_repomap/repomap_cli.py" "$@"
"""
    )
    path.chmod(0o755)


def materialize_aider_repomap(
    args: argparse.Namespace,
    definition: dict[str, object],
    runtime_dir: Path,
    output_dir: Path,
) -> dict[str, object]:
    host_bin = Path(str(definition["host_bin"]))
    source_cli = Path(str(definition["source_cli"]))
    generator = Path(str(definition["generator"]))
    source_path = Path(str(definition["source_path"]))
    for label, path in (
        ("host cli", host_bin),
        ("runtime cli", source_cli),
        ("map generator", generator),
        ("Aider source", source_path),
    ):
        if not path.exists():
            raise SystemExit(f"missing Aider RepoMap {label}: {path}")

    output_dir.mkdir(parents=True, exist_ok=True)
    problem_path = output_dir / "problem_statement.txt"
    problem_path.write_text(load_problem_statement(args.instance_id))

    with tempfile.TemporaryDirectory(prefix=f"aider_repomap_{slug(args.instance_id)}_", dir=output_dir) as tmp:
        repo_dir = Path(tmp) / "repo"
        copy_testbed_from_image(args.instance_id, repo_dir, output_dir / "docker_copy.log")
        run = subprocess.run(
            [
                sys.executable,
                str(generator),
                "--repo",
                str(repo_dir),
                "--output-dir",
                str(output_dir),
                "--aider-source",
                str(source_path),
                "--instance-id",
                args.instance_id,
                "--problem-statement-path",
                str(problem_path),
                "--map-tokens",
                str(definition.get("map_tokens", 2048)),
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        (output_dir / "generator_stdout.log").write_text(run.stdout)
        if run.returncode != 0:
            raise SystemExit(
                f"Aider RepoMap generation failed for {args.instance_id}; "
                f"see {output_dir / 'generator_stdout.log'}"
            )

    map_path = output_dir / "map.md"
    meta_path = output_dir / "map_meta.json"
    if not map_path.exists() or not meta_path.exists():
        raise SystemExit(f"Aider RepoMap generation did not produce map.md/map_meta.json in {output_dir}")

    runtime_tool_dir = runtime_dir / str(definition["subdir"])
    runtime_tool_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_cli, runtime_tool_dir / "repomap_cli.py")
    shutil.copyfile(map_path, runtime_tool_dir / "map.md")
    shutil.copyfile(meta_path, runtime_tool_dir / "map_meta.json")
    write_aider_repomap_shim(runtime_dir / "bin")

    meta = json.loads(meta_path.read_text())
    return {
        "id": "aider_repomap",
        "name": definition["name"],
        "cli_name": definition["cli_name"],
        "status": "ready",
        "runtime_dir": str(runtime_tool_dir),
        "host_output_dir": str(output_dir),
        "map_path": str(map_path),
        "map_meta": str(meta_path),
        "map_tokens": meta.get("map_tokens"),
        "map_chars": meta.get("map_chars"),
        "source_file_count": meta.get("source_file_count"),
        "duration_seconds": meta.get("duration_seconds"),
        "aider_source": meta.get("aider_source"),
        "aider_commit": meta.get("aider_commit"),
        "instruction": definition["instruction"],
        "commands": [
            "repomap show",
            "repomap show --full",
            "repomap search <term>",
            "repomap search <term> --format json",
        ],
    }


def run_loc_agent(args: argparse.Namespace, definition: dict[str, object], output_dir: Path) -> dict[str, object]:
    host_bin = Path(str(definition["host_bin"]))
    if not host_bin.exists():
        return {
            "id": "loc_agent",
            "status": "error",
            "error_type": "missing_host_cli",
            "message": f"missing host cli: {host_bin}",
        }

    output_dir.mkdir(parents=True, exist_ok=True)
    result_path = output_dir / "result.json"
    hint_path = output_dir / "hint.md"
    command = [
        str(host_bin),
        "locate",
        "--instance-id",
        args.instance_id,
        "--dataset",
        args.dataset,
        "--split",
        args.split,
        "--model",
        args.tool_model,
        "--cache-mode",
        args.locagent_cache_mode,
    ]
    if args.locagent_refresh:
        command.append("--refresh")

    json_run = subprocess.run(
        [*command, "--format", "json"],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    result_path.write_text(json_run.stdout)
    try:
        result = json.loads(json_run.stdout)
    except json.JSONDecodeError:
        result = {
            "schema_version": 1,
            "status": "error",
            "error_type": "invalid_json",
            "message": json_run.stdout[-4000:],
            "instance_id": args.instance_id,
            "agent": "loc_agent",
            "benchmark": "swebench_verified",
            "model": args.tool_model,
            "found_files": [],
            "found_modules": [],
            "found_entities": [],
        }
        result_path.write_text(json.dumps(result, indent=2) + "\n")

    readonly_command = [item for item in command]
    cache_index = readonly_command.index("--cache-mode") + 1
    readonly_command[cache_index] = "readonly"
    md_run = subprocess.run(
        [*readonly_command, "--format", "markdown"],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    hint_path.write_text(md_run.stdout)
    return {
        "id": "loc_agent",
        "name": definition["name"],
        "cli_name": definition["cli_name"],
        "status": result.get("status", "unknown"),
        "host_output_dir": str(output_dir),
        "result_json": str(result_path),
        "hint_markdown": str(hint_path),
        "instruction": definition["instruction"],
        "commands": ["locagent locate --format markdown", "locagent locate --format json"],
    }


def write_locagent_shim(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        """#!/usr/bin/env bash
set -euo pipefail

tool_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
json_path="${LOCAGENT_HINT_JSON:-$tool_root/loc_agent/result.json}"
md_path="${LOCAGENT_HINT_MD:-$tool_root/loc_agent/hint.md}"

cmd="${1:-locate}"
if [[ "$cmd" != "locate" ]]; then
  echo "usage: locagent locate [--format json|markdown]" >&2
  exit 2
fi
shift || true

format="markdown"
while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --format)
      format="${2:-markdown}"
      shift 2
      ;;
    --format=*)
      format="${1#--format=}"
      shift
      ;;
    *)
      shift
      ;;
  esac
done

case "$format" in
  json)
    cat "$json_path"
    ;;
  markdown|md)
    cat "$md_path"
    ;;
  *)
    echo "unsupported format: $format" >&2
    exit 2
    ;;
esac
"""
    )
    path.chmod(0o755)


def write_repo_graph_shims(bin_dir: Path) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    repograph = bin_dir / "repograph"
    repograph.write_text(
        """#!/usr/bin/env bash
set -euo pipefail
tool_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec python "$tool_root/repo_graph/repo_graph_cli.py" "$@"
"""
    )
    repograph.chmod(0o755)

    search_repo = bin_dir / "search_repo"
    search_repo.write_text(
        """#!/usr/bin/env bash
set -euo pipefail
tool_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec python "$tool_root/repo_graph/repo_graph_cli.py" search "$@"
"""
    )
    search_repo.chmod(0o755)


def materialize_repo_graph(definition: dict[str, object], runtime_dir: Path) -> dict[str, object]:
    source_cli = Path(str(definition["source_cli"]))
    host_bin = Path(str(definition["host_bin"]))
    if not source_cli.exists():
        return {
            "id": "repo_graph",
            "name": definition["name"],
            "cli_name": definition["cli_name"],
            "status": "error",
            "error_type": "missing_source_cli",
            "message": f"missing source cli: {source_cli}",
            "instruction": definition["instruction"],
            "commands": ["repograph search <term>", "search_repo <term>"],
        }
    if not host_bin.exists():
        return {
            "id": "repo_graph",
            "name": definition["name"],
            "cli_name": definition["cli_name"],
            "status": "error",
            "error_type": "missing_host_cli",
            "message": f"missing host cli: {host_bin}",
            "instruction": definition["instruction"],
            "commands": ["repograph search <term>", "search_repo <term>"],
        }

    runtime_tool_dir = runtime_dir / str(definition["subdir"])
    runtime_tool_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_cli, runtime_tool_dir / "repo_graph_cli.py")
    write_repo_graph_shims(runtime_dir / "bin")
    return {
        "id": "repo_graph",
        "name": definition["name"],
        "cli_name": definition["cli_name"],
        "status": "ready",
        "runtime_dir": str(runtime_tool_dir),
        "instruction": definition["instruction"],
        "commands": [
            "repograph search <term>",
            "repograph search <term> --format json",
            "search_repo <term>",
        ],
    }


def render_available_cli_tools_content(tools: list[dict[str, object]]) -> str:
    """Markdown body injected into swebench_tools.yaml via {{ available_cli_tools }}."""
    if not tools:
        return ""
    lines: list[str] = []
    for index, tool in enumerate(tools):
        if index:
            lines.append("")
        lines.append(f"### {tool['name']} (`{tool['cli_name']}`)")
        lines.append("")
        lines.append(str(tool.get("agent_instructions") or tool.get("instruction") or "").strip())
    return "\n".join(lines).strip() + "\n"


def write_config(path: Path, runtime_dir: Path, tools: list[dict[str, object]]) -> None:
    env = {
        "PATH": "/bench_tools/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "BENCH_TOOLS_DIR": "/bench_tools",
    }
    for tool in tools:
        if tool["id"] == "aider_repomap":
            env["AIDER_REPOMAP_DIR"] = "/bench_tools/aider_repomap"
        elif tool["id"] == "loc_agent":
            env["LOCAGENT_HINT_JSON"] = "/bench_tools/loc_agent/result.json"
            env["LOCAGENT_HINT_MD"] = "/bench_tools/loc_agent/hint.md"
        elif tool["id"] == "repo_graph":
            env["REPOGRAPH_REPO"] = "/testbed"

    lines = [
        "environment:",
        "  run_args:",
        "    - \"--rm\"",
        "    - \"-v\"",
        f"    - \"{runtime_dir.resolve()}:/bench_tools:ro\"",
        "  env:",
    ]
    for key, value in env.items():
        lines.append(f"    {key}: {json.dumps(value)}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--instance-id", required=True)
    parser.add_argument("--tools", default="loc_agent")
    parser.add_argument("--tool-model", required=True)
    parser.add_argument("--dataset", default=DEFAULT_DATASET)
    parser.add_argument("--split", default=DEFAULT_SPLIT)
    parser.add_argument("--tool-output-root", required=True)
    parser.add_argument("--runtime-dir", required=True)
    parser.add_argument("--config-path", required=True)
    parser.add_argument("--manifest-path", required=True)
    parser.add_argument("--instructions-path", required=True)
    parser.add_argument("--locagent-cache-mode", choices=["readwrite", "readonly", "off"], default="readwrite")
    parser.add_argument("--locagent-refresh", action="store_true")
    args = parser.parse_args()

    definitions = tool_defs()
    requested = [item.strip() for item in args.tools.split(",") if item.strip()]
    unknown = [item for item in requested if item not in definitions]
    if unknown:
        raise SystemExit(f"unsupported tools for available_cli: {', '.join(unknown)}")

    output_root = Path(args.tool_output_root).expanduser().resolve()
    runtime_dir = Path(args.runtime_dir).expanduser().resolve()
    runtime_dir.mkdir(parents=True, exist_ok=True)
    (runtime_dir / "bin").mkdir(parents=True, exist_ok=True)

    tools: list[dict[str, object]] = []
    for tool_id in requested:
        definition = definitions[tool_id]
        host_output_dir = output_root / tool_id / args.instance_id
        if tool_id == "aider_repomap":
            tools.append(materialize_aider_repomap(args, definition, runtime_dir, host_output_dir))
        elif tool_id == "loc_agent":
            info = run_loc_agent(args, definition, host_output_dir)
            runtime_tool_dir = runtime_dir / str(definition["subdir"])
            runtime_tool_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(host_output_dir / "result.json", runtime_tool_dir / "result.json")
            shutil.copyfile(host_output_dir / "hint.md", runtime_tool_dir / "hint.md")
            write_locagent_shim(runtime_dir / "bin" / "locagent")
            info["runtime_dir"] = str(runtime_tool_dir)
            tools.append(info)
        elif tool_id == "repo_graph":
            tools.append(materialize_repo_graph(definition, runtime_dir))

    for tool in tools:
        attach_agent_instructions(tool)

    available_cli_tools = render_available_cli_tools_content(tools)
    instructions_path = Path(args.instructions_path).expanduser().resolve()
    instructions_path.parent.mkdir(parents=True, exist_ok=True)
    instructions_path.write_text(available_cli_tools)

    config_path = Path(args.config_path).expanduser().resolve()
    write_config(config_path, runtime_dir, tools)

    manifest = {
        "schema_version": 1,
        "mode": "available_cli",
        "instance_id": args.instance_id,
        "benchmark": "swebench_verified",
        "dataset": args.dataset,
        "split": args.split,
        "tool_model": args.tool_model,
        "tools": tools,
        "available_cli_tools": available_cli_tools,
        "runtime_dir": str(runtime_dir),
        "config_path": str(config_path),
        "instructions_path": str(instructions_path),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }
    manifest_path = Path(args.manifest_path).expanduser().resolve()
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print("tool_manifest:", manifest_path)
    print("tool_config:", config_path)


if __name__ == "__main__":
    main()
