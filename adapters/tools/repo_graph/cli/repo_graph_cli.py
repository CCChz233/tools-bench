from __future__ import annotations

import argparse
import ast
import json
import os
import re
import warnings
from pathlib import Path
from typing import Any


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


def rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def iter_python_files(root: Path, limit: int) -> list[Path]:
    files: list[Path] = []
    for current, dirs, names in os.walk(root):
        dirs[:] = [item for item in dirs if item not in SKIP_DIRS]
        for name in names:
            if name.endswith(".py"):
                files.append(Path(current) / name)
                if len(files) >= limit:
                    return files
    return files


def node_end_lineno(node: ast.AST) -> int | None:
    value = getattr(node, "end_lineno", None)
    return int(value) if isinstance(value, int) else None


def signature_for(node: ast.AST) -> str:
    name = getattr(node, "name", "")
    args = getattr(node, "args", None)
    if args is None:
        return name
    parts: list[str] = []
    for arg in getattr(args, "posonlyargs", []):
        parts.append(arg.arg)
    for arg in getattr(args, "args", []):
        parts.append(arg.arg)
    if getattr(args, "vararg", None):
        parts.append("*" + args.vararg.arg)
    for arg in getattr(args, "kwonlyargs", []):
        parts.append(arg.arg)
    if getattr(args, "kwarg", None):
        parts.append("**" + args.kwarg.arg)
    return f"{name}({', '.join(parts)})"


def collect_defs(path: Path, root: Path, query: str) -> list[dict[str, Any]]:
    try:
        text = path.read_text(errors="replace")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(text)
    except Exception:
        return []

    matches: list[dict[str, Any]] = []
    stack: list[str] = []

    def visit(node: ast.AST) -> None:
        is_def = isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        if is_def:
            name = getattr(node, "name", "")
            qualname = ".".join([*stack, name]) if stack else name
            if query.lower() in name.lower() or query.lower() in qualname.lower():
                matches.append(
                    {
                        "kind": "class" if isinstance(node, ast.ClassDef) else "function",
                        "name": name,
                        "qualname": qualname,
                        "file": rel(path, root),
                        "line": getattr(node, "lineno", None),
                        "end_line": node_end_lineno(node),
                        "signature": name if isinstance(node, ast.ClassDef) else signature_for(node),
                    }
                )
            stack.append(name)
            for child in ast.iter_child_nodes(node):
                visit(child)
            stack.pop()
            return
        for child in ast.iter_child_nodes(node):
            visit(child)

    visit(tree)
    return matches


def collect_refs(path: Path, root: Path, query: str, max_refs: int) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    try:
        lines = path.read_text(errors="replace").splitlines()
    except Exception:
        return refs
    pattern = re.compile(rf"\b{re.escape(query)}\b")
    for idx, line in enumerate(lines, start=1):
        if pattern.search(line):
            stripped = line.strip()
            if stripped.startswith(("def ", "class ")):
                continue
            refs.append({"file": rel(path, root), "line": idx, "text": stripped[:240]})
            if len(refs) >= max_refs:
                break
    return refs


def search_repo(root: Path, query: str, *, limit: int, file_limit: int, ref_limit: int) -> dict[str, Any]:
    root = root.expanduser().resolve()
    files = iter_python_files(root, file_limit)
    definitions: list[dict[str, Any]] = []
    references: list[dict[str, Any]] = []
    for path in files:
        if len(definitions) < limit:
            definitions.extend(collect_defs(path, root, query))
            definitions = definitions[:limit]
        if len(references) < ref_limit:
            references.extend(collect_refs(path, root, query, ref_limit - len(references)))
    return {
        "schema_version": 1,
        "tool": "repo_graph",
        "query": query,
        "repo": str(root),
        "files_scanned": len(files),
        "definitions": definitions[:limit],
        "references": references[:ref_limit],
    }


def render_markdown(result: dict[str, Any]) -> str:
    lines = [
        "# RepoGraph search",
        "",
        f"Query: `{result['query']}`",
        f"Repository: `{result['repo']}`",
        f"Python files scanned: {result['files_scanned']}",
        "",
        "## Definitions",
    ]
    definitions = result.get("definitions") or []
    if definitions:
        for item in definitions:
            line = item.get("line")
            location = f"{item['file']}:{line}" if line else item["file"]
            signature = item.get("signature") or item.get("qualname")
            lines.append(f"- `{item['qualname']}` ({item['kind']}) at `{location}`")
            if signature:
                lines.append(f"  - signature: `{signature}`")
    else:
        lines.append("- No matching definitions found.")

    lines.extend(["", "## References"])
    references = result.get("references") or []
    if references:
        for item in references:
            lines.append(f"- `{item['file']}:{item['line']}` {item['text']}")
    else:
        lines.append("- No matching references found.")
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="repograph")
    sub = parser.add_subparsers(dest="command", required=True)

    search = sub.add_parser("search", help="Search definitions and references in the current repository")
    search.add_argument("query")
    search.add_argument("--repo", default=os.environ.get("REPOGRAPH_REPO", "/testbed"))
    search.add_argument("--format", choices=["markdown", "json"], default="markdown")
    search.add_argument("--limit", type=int, default=20)
    search.add_argument("--file-limit", type=int, default=5000)
    search.add_argument("--ref-limit", type=int, default=40)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "search":
        result = search_repo(
            Path(args.repo),
            args.query,
            limit=args.limit,
            file_limit=args.file_limit,
            ref_limit=args.ref_limit,
        )
        if args.format == "json":
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(render_markdown(result), end="")
        return 0
    parser.error(f"unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
