from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Iterable


SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".tox",
    ".nox",
    ".venv",
    "venv",
    "__pycache__",
    "build",
    "dist",
    "site-packages",
    "node_modules",
}

STOP_WORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "this",
    "that",
    "into",
    "when",
    "where",
    "then",
    "true",
    "false",
    "none",
    "array",
    "return",
    "returns",
    "expected",
    "actual",
    "model",
    "models",
    "python",
}


class SimpleIO:
    def read_text(self, filename: str, silent: bool = False) -> str:
        try:
            return Path(filename).read_text(errors="replace")
        except OSError as exc:
            if not silent:
                self.tool_warning(f"unable to read {filename}: {exc}")
            return ""

    def tool_error(self, message: str = "", strip: bool = True) -> None:
        print(f"ERROR: {message.strip() if strip else message}", file=sys.stderr)

    def tool_warning(self, message: str = "", strip: bool = True) -> None:
        print(f"WARNING: {message.strip() if strip else message}", file=sys.stderr)

    def tool_output(self, *messages: object, log_only: bool = False, bold: bool = False) -> None:
        if log_only:
            return
        print(" ".join(str(item) for item in messages), file=sys.stderr)


class SimpleModel:
    def token_count(self, text: str) -> int:
        return max(1, len(text) // 4)


def add_aider_source(aider_source: Path) -> None:
    if not (aider_source / "aider" / "repomap.py").exists():
        raise SystemExit(f"missing Aider RepoMap source: {aider_source / 'aider' / 'repomap.py'}")
    sys.path.insert(0, str(aider_source))


def git_commit(path: Path) -> str | None:
    run = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "--short", "HEAD"],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    value = run.stdout.strip()
    return value or None


def iter_candidate_files(root: Path, filename_to_lang) -> list[str]:
    files: list[str] = []
    for current, dirs, names in os.walk(root):
        dirs[:] = [item for item in dirs if item not in SKIP_DIRS]
        for name in names:
            path = Path(current) / name
            if filename_to_lang(str(path)):
                files.append(str(path.resolve()))
    return sorted(files)


def extract_identifiers(text: str, limit: int) -> list[str]:
    seen: set[str] = set()
    items: list[str] = []
    for value in re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", text):
        lowered = value.lower()
        if lowered in STOP_WORDS or lowered in seen:
            continue
        seen.add(lowered)
        items.append(value)
        if len(items) >= limit:
            break
    return items


def read_problem_statement(path: str | None) -> str:
    if not path:
        return ""
    p = Path(path)
    if not p.exists():
        return ""
    return p.read_text(errors="replace")


def write_log(path: Path, messages: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(messages).rstrip() + "\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--aider-source", required=True)
    parser.add_argument("--instance-id", required=True)
    parser.add_argument("--problem-statement-path")
    parser.add_argument("--map-tokens", type=int, default=2048)
    parser.add_argument("--identifier-limit", type=int, default=200)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    repo = Path(args.repo).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()
    aider_source = Path(args.aider_source).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    log_messages = [
        f"generated_at={datetime.now().isoformat(timespec='seconds')}",
        f"instance_id={args.instance_id}",
        f"repo={repo}",
        f"aider_source={aider_source}",
        f"map_tokens={args.map_tokens}",
    ]

    start = time.monotonic()
    add_aider_source(aider_source)
    try:
        from aider.repomap import RepoMap
        from grep_ast import filename_to_lang
    except Exception as exc:
        write_log(output_dir / "generate.log", [*log_messages, f"error={exc!r}"])
        raise

    source_files = iter_candidate_files(repo, filename_to_lang)
    problem_statement = read_problem_statement(args.problem_statement_path)
    mentioned_idents = extract_identifiers(problem_statement, args.identifier_limit)
    log_messages.append(f"source_file_count={len(source_files)}")
    log_messages.append(f"mentioned_ident_count={len(mentioned_idents)}")

    repo_map = RepoMap(
        map_tokens=args.map_tokens,
        root=str(repo),
        main_model=SimpleModel(),
        io=SimpleIO(),
        repo_content_prefix="Aider RepoMap:\n",
        verbose=False,
        refresh="always",
    )
    map_text = repo_map.get_repo_map(
        chat_files=[],
        other_files=source_files,
        mentioned_idents=set(mentioned_idents),
        force_refresh=True,
    )
    if not map_text:
        raise SystemExit("Aider RepoMap returned no map content")

    map_path = output_dir / "map.md"
    map_path.write_text(map_text)
    duration = time.monotonic() - start
    meta = {
        "schema_version": 1,
        "tool": "aider_repomap",
        "instance_id": args.instance_id,
        "status": "ready",
        "repo": str(repo),
        "aider_source": str(aider_source),
        "aider_commit": git_commit(aider_source),
        "map_tokens": args.map_tokens,
        "source_file_count": len(source_files),
        "mentioned_idents": mentioned_idents,
        "map_path": str(map_path),
        "map_chars": len(map_text),
        "duration_seconds": round(duration, 3),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }
    (output_dir / "map_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    write_log(
        output_dir / "generate.log",
        [
            *log_messages,
            f"map_chars={len(map_text)}",
            f"duration_seconds={duration:.3f}",
            "status=ready",
        ],
    )
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
