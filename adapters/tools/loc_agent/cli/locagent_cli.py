from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


BENCH_HOME = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
AGENT_HOME = BENCH_HOME / "tools" / "loc_agent" / "source"
DEFAULT_DATASET = "SWE-bench/SWE-bench_Verified"
DEFAULT_SPLIT = "test"
DEFAULT_MODEL = "openai/DeepSeek-V4-Flash"
SENSITIVE_KEYS = {"patch", "test_patch", "FAIL_TO_PASS", "PASS_TO_PASS", "fail_to_pass", "pass_to_pass"}


def slug(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in value).strip("_")


def benchmark_id(dataset: str) -> str:
    if dataset in {"SWE-bench/SWE-bench_Verified", "princeton-nlp/SWE-bench_Verified"}:
        return "swebench_verified"
    return slug(dataset)


def dataset_name(dataset: str) -> str:
    return dataset.rsplit("/", 1)[-1]


def flatten_strings(value: Any) -> list[str]:
    output: list[str] = []

    def visit(item: Any) -> None:
        if item is None:
            return
        if isinstance(item, str):
            if item and item not in output:
                output.append(item)
            return
        if isinstance(item, list):
            for child in item:
                visit(child)

    visit(value)
    return output


def scrub(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: scrub(val) for key, val in value.items() if key not in SENSITIVE_KEYS}
    if isinstance(value, list):
        return [scrub(item) for item in value]
    return value


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def cache_dir(args: argparse.Namespace) -> Path:
    return (
        BENCH_HOME
        / "experiments"
        / "loc_agent_cache"
        / benchmark_id(args.dataset)
        / slug(args.model)
        / args.instance_id
    )


def index_dirs(dataset: str) -> tuple[Path, Path]:
    root = Path(
        os.environ.get("LOCAGENT_INDEX_ROOT", BENCH_HOME / "datasets" / "repos" / "loc_agent" / "indexes")
    ).expanduser().resolve()
    name = dataset_name(dataset)
    return root / name / "graph_index_v2.3", root / name / "BM25_index"


def default_wall_timeout() -> int | None:
    value = os.environ.get("LOCAGENT_CLI_WALL_TIMEOUT")
    return int(value) if value else None


def build_hint(result: dict[str, Any]) -> str:
    if result.get("status") != "ok":
        return (
            "# LocAgent localization hint\n\n"
            f"Status: `{result.get('status', 'error')}`\n\n"
            f"Error: {result.get('message', 'unknown error')}\n"
        )

    lines = [
        "# LocAgent localization hint",
        "",
        f"Instance: `{result['instance_id']}`",
        f"Model: `{result['model']}`",
        "",
        "Treat these locations as hints, not constraints. Verify them against the issue before editing.",
        "",
    ]
    sections = [
        ("Suggested files", result.get("found_files") or []),
        ("Suggested modules", result.get("found_modules") or []),
        ("Suggested entities", result.get("found_entities") or []),
    ]
    for title, values in sections:
        lines.append(f"## {title}")
        if values:
            for value in values:
                lines.append(f"- `{value}`")
        else:
            lines.append("- No suggestion")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def make_error(args: argparse.Namespace, error_type: str, message: str, *, source: str = "fresh") -> dict[str, Any]:
    result = {
        "schema_version": 1,
        "status": "error",
        "error_type": error_type,
        "message": message,
        "instance_id": args.instance_id,
        "agent": "loc_agent",
        "benchmark": benchmark_id(args.dataset),
        "model": args.model,
        "source": source,
        "found_files": [],
        "found_modules": [],
        "found_entities": [],
    }
    result["hint_markdown"] = build_hint(result)
    return result


def result_from_loc_row(args: argparse.Namespace, row: dict[str, Any], *, source: str) -> dict[str, Any]:
    clean = scrub(row)
    result = {
        "schema_version": 1,
        "status": "ok",
        "instance_id": args.instance_id,
        "agent": "loc_agent",
        "benchmark": benchmark_id(args.dataset),
        "model": args.model,
        "source": source,
        "found_files": flatten_strings(clean.get("found_files")),
        "found_modules": flatten_strings(clean.get("found_modules")),
        "found_entities": flatten_strings(clean.get("found_entities")),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }
    result["hint_markdown"] = build_hint(result)
    return result


def write_result(cache: Path, result: dict[str, Any]) -> None:
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    (cache / "hint.md").write_text(result.get("hint_markdown", build_hint(result)))


def print_result(result: dict[str, Any], output_format: str) -> None:
    if output_format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result.get("hint_markdown", build_hint(result)), end="")


def clear_locagent_outputs(cache: Path) -> None:
    for name in [
        "args.json",
        "loc_outputs.jsonl",
        "loc_trajs.jsonl",
        "merged_loc_outputs_mrr.jsonl",
        "merged_loc_outputs.jsonl",
        "localize.log",
        "locagent_cli.log",
        "result.json",
        "hint.md",
    ]:
        (cache / name).unlink(missing_ok=True)


def recover_result_from_raw_cache(args: argparse.Namespace, cache: Path, *, source: str) -> dict[str, Any] | None:
    merged = cache / "merged_loc_outputs_mrr.jsonl"
    raw = cache / "loc_outputs.jsonl"
    rows = load_jsonl(merged if merged.exists() else raw)
    row = next((item for item in rows if item.get("instance_id") == args.instance_id), None)
    if row is None:
        return None
    return result_from_loc_row(args, row, source=source)


def normalize_output(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode(errors="replace")
    return str(value)


def run_command(cmd: list[str], *, cwd: Path, env: dict[str, str], timeout: int) -> tuple[int, str, bool]:
    process = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    try:
        stdout, _ = process.communicate(timeout=timeout)
        return process.returncode, stdout or "", False
    except subprocess.TimeoutExpired as exc:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            stdout, _ = process.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            stdout, _ = process.communicate()
        output = normalize_output(stdout) or normalize_output(exc.output)
        output += f"\nLocAgent host CLI timed out after {timeout} seconds.\n"
        return 124, output, True


def ensure_indexes(args: argparse.Namespace) -> str | None:
    graph_dir, bm25_dir = index_dirs(args.dataset)
    graph_file = graph_dir / f"{args.instance_id}.pkl"
    bm25_instance_dir = bm25_dir / args.instance_id
    missing = []
    if not graph_file.exists():
        missing.append(str(graph_file))
    if not bm25_instance_dir.is_dir():
        missing.append(str(bm25_instance_dir))
    if missing:
        return "Missing LocAgent indexes: " + ", ".join(missing)
    return None


def run_locagent(args: argparse.Namespace, cache: Path) -> dict[str, Any]:
    missing = ensure_indexes(args)
    if missing:
        return make_error(args, "missing_indexes", missing)

    cache.mkdir(parents=True, exist_ok=True)
    used_list = cache / "selected_ids.toml"
    used_list.write_text("selected_ids = [\n" + f"  {json.dumps(args.instance_id)},\n" + "]\n")

    graph_dir, bm25_dir = index_dirs(args.dataset)
    env = os.environ.copy()
    env["BENCH_HOME"] = str(BENCH_HOME)
    env["HF_HOME"] = env.get("HF_HOME", str(BENCH_HOME / "datasets" / "benchmarks" / "cache" / "hf"))
    env["HF_DATASETS_CACHE"] = env.get("HF_DATASETS_CACHE", str(Path(env["HF_HOME"]) / "datasets"))
    env["HUGGINGFACE_HUB_CACHE"] = env.get("HUGGINGFACE_HUB_CACHE", str(Path(env["HF_HOME"]) / "hub"))
    env["MPLCONFIGDIR"] = env.get("MPLCONFIGDIR", str(BENCH_HOME / "datasets" / "repos" / "matplotlib"))
    env["GRAPH_INDEX_DIR"] = str(graph_dir)
    env["BM25_INDEX_DIR"] = str(bm25_dir)
    env["PYTHONPATH"] = f"{AGENT_HOME}:{env.get('PYTHONPATH', '')}"
    env["OMP_NUM_THREADS"] = env.get("OMP_NUM_THREADS", "1")
    env["TOKENIZERS_PARALLELISM"] = env.get("TOKENIZERS_PARALLELISM", "false")

    cmd = [
        sys.executable,
        "auto_search_main.py",
        "--dataset",
        args.dataset,
        "--split",
        args.split,
        "--model",
        args.model,
        "--localize",
        "--merge",
        "--output_folder",
        str(cache),
        "--used_list",
        str(used_list),
        "--num_processes",
        "1",
        "--num_samples",
        str(args.num_samples),
        "--timeout",
        str(args.timeout),
    ]
    if args.use_function_calling:
        cmd.append("--use_function_calling")
    if args.simple_desc:
        cmd.append("--simple_desc")

    wall_timeout = args.wall_timeout or max(1200, args.timeout * args.num_samples + 300)
    returncode, output, timed_out = run_command(
        cmd,
        cwd=AGENT_HOME,
        env=env,
        timeout=wall_timeout,
    )
    (cache / "locagent_cli.log").write_text(output)

    result = recover_result_from_raw_cache(args, cache, source="fresh")
    if result is None:
        if timed_out:
            tail = "\n".join(output.splitlines()[-80:])
            return make_error(args, "timeout", tail or f"Timed out after {wall_timeout} seconds")
        if returncode != 0:
            tail = "\n".join(output.splitlines()[-80:])
            return make_error(args, "locagent_failed", tail or f"exit code {returncode}")
        return make_error(args, "missing_output", "LocAgent completed but did not write this instance_id")
    if timed_out:
        result["locagent_warning"] = "LocAgent timed out after writing localization output; using written output."
    elif returncode != 0:
        result["locagent_warning"] = "LocAgent returned non-zero after writing localization output; using written output."
    return result


def locate(args: argparse.Namespace) -> int:
    cache = cache_dir(args)
    result_path = cache / "result.json"
    if result_path.exists() and not args.refresh and args.cache_mode in {"readwrite", "readonly"}:
        result = json.loads(result_path.read_text())
        if result.get("status") == "error":
            recovered = recover_result_from_raw_cache(args, cache, source="cache")
            if recovered is not None:
                recovered["locagent_warning"] = "Recovered sanitized result from raw LocAgent cache."
                result = recovered
                if args.cache_mode == "readwrite":
                    write_result(cache, result)
        result["source"] = "cache"
        result["hint_markdown"] = build_hint(result)
        print_result(result, args.output_format)
        return 0

    if args.cache_mode == "readonly":
        result = make_error(args, "cache_miss", f"No cached LocAgent result at {result_path}", source="cache")
        print_result(result, args.output_format)
        return 0

    if args.refresh:
        clear_locagent_outputs(cache)

    result = run_locagent(args, cache)
    result["hint_markdown"] = build_hint(result)
    write_result(cache, result)
    print_result(result, args.output_format)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="locagent")
    sub = parser.add_subparsers(dest="command", required=True)

    locate_parser = sub.add_parser("locate", help="Locate likely files/modules/entities for one SWE-bench instance")
    locate_parser.add_argument("--instance-id", required=True)
    locate_parser.add_argument("--dataset", default=DEFAULT_DATASET)
    locate_parser.add_argument("--split", default=DEFAULT_SPLIT)
    locate_parser.add_argument("--model", default=os.environ.get("LOCAGENT_MODEL", DEFAULT_MODEL))
    locate_parser.add_argument("--format", dest="output_format", choices=["json", "markdown"], default="markdown")
    locate_parser.add_argument("--cache-mode", choices=["readwrite", "readonly", "off"], default="readwrite")
    locate_parser.add_argument("--refresh", action="store_true")
    locate_parser.add_argument("--num-samples", type=int, default=int(os.environ.get("LOCAGENT_NUM_SAMPLES", "2")))
    locate_parser.add_argument("--timeout", type=int, default=int(os.environ.get("LOCAGENT_TIMEOUT", "900")))
    locate_parser.add_argument("--wall-timeout", type=int, default=default_wall_timeout())
    locate_parser.add_argument(
        "--use-function-calling",
        action=argparse.BooleanOptionalAction,
        default=os.environ.get("LOCAGENT_USE_FUNCTION_CALLING", "1") == "1",
    )
    locate_parser.add_argument(
        "--simple-desc",
        action=argparse.BooleanOptionalAction,
        default=os.environ.get("LOCAGENT_SIMPLE_DESC", "1") == "1",
    )
    locate_parser.set_defaults(func=locate)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
