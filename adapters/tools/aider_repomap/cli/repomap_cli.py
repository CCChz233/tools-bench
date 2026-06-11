from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


DEFAULT_MAX_CHARS = 9000


def default_map_dir() -> Path:
    env = os.environ.get("AIDER_REPOMAP_DIR")
    if env:
        return Path(env)
    return Path(__file__).resolve().parent


def load_map(map_dir: Path) -> tuple[str, dict[str, object]]:
    map_path = map_dir / "map.md"
    meta_path = map_dir / "map_meta.json"
    if not map_path.exists():
        print(f"missing Aider RepoMap file: {map_path}", file=sys.stderr)
        raise SystemExit(3)
    meta: dict[str, object] = {}
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text())
        except json.JSONDecodeError:
            meta = {"meta_error": f"invalid json: {meta_path}"}
    return map_path.read_text(errors="replace"), meta


def command_show(args: argparse.Namespace) -> int:
    text, meta = load_map(Path(args.map_dir))
    if args.full:
        print(text, end="" if text.endswith("\n") else "\n")
        return 0

    max_chars = max(1, int(args.max_chars))
    if len(text) <= max_chars:
        print(text, end="" if text.endswith("\n") else "\n")
        return 0

    print(text[:max_chars])
    print()
    print(
        f"[repomap truncated: showing {max_chars} of {len(text)} chars; "
        "use `repomap show --full` for the full map]"
    )
    if meta:
        print(f"[map files: {meta.get('source_file_count', 'unknown')}]")
    return 0


def search_lines(text: str, term: str, context: int) -> list[dict[str, object]]:
    lines = text.splitlines()
    term_lower = term.lower()
    matches: list[dict[str, object]] = []
    for index, line in enumerate(lines):
        if term_lower not in line.lower():
            continue
        start = max(0, index - context)
        end = min(len(lines), index + context + 1)
        matches.append(
            {
                "line": index + 1,
                "text": line,
                "context_before": lines[start:index],
                "context_after": lines[index + 1 : end],
            }
        )
    return matches


def render_markdown(term: str, matches: list[dict[str, object]]) -> str:
    out = ["# Aider RepoMap search", "", f"Query: `{term}`", "", "## Matches"]
    if not matches:
        out.append("- No matches found.")
        return "\n".join(out) + "\n"
    for item in matches:
        out.append(f"- line {item['line']}: `{item['text']}`")
        before = item.get("context_before") or []
        after = item.get("context_after") or []
        if before or after:
            out.append("  ```text")
            for line in before:
                out.append(f"  {line}")
            out.append(f"> {item['text']}")
            for line in after:
                out.append(f"  {line}")
            out.append("  ```")
    return "\n".join(out) + "\n"


def command_search(args: argparse.Namespace) -> int:
    text, meta = load_map(Path(args.map_dir))
    matches = search_lines(text, args.term, max(0, int(args.context)))
    result = {
        "schema_version": 1,
        "tool": "aider_repomap",
        "query": args.term,
        "matches": matches,
        "match_count": len(matches),
        "map_meta": meta,
    }
    if args.format == "json":
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(render_markdown(args.term, matches), end="")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="repomap")
    parser.add_argument("--map-dir", default=str(default_map_dir()))
    sub = parser.add_subparsers(dest="command", required=True)

    show = sub.add_parser("show", help="Show the generated Aider RepoMap")
    show.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    show.add_argument("--full", action="store_true")
    show.set_defaults(func=command_show)

    search = sub.add_parser("search", help="Search within the generated Aider RepoMap")
    search.add_argument("term")
    search.add_argument("--format", choices=["markdown", "json"], default="markdown")
    search.add_argument("--context", type=int, default=2)
    search.set_defaults(func=command_search)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
