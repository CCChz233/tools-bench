from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from pathlib import Path


REPO_LANGUAGE = {
    "facebook/zstd": "c",
    "jqlang/jq": "c",
    "ponylang/ponyc": "c",
    "catchorg/Catch2": "cpp",
    "fmtlib/fmt": "cpp",
    "nlohmann/json": "cpp",
    "simdjson/simdjson": "cpp",
    "yhirose/cpp-httplib": "cpp",
    "cli/cli": "go",
    "grpc/grpc-go": "go",
    "zeromicro/go-zero": "go",
    "alibaba/fastjson2": "java",
    "elastic/logstash": "java",
    "mockito/mockito": "java",
    "anuraghazra/github-readme-stats": "javascript",
    "axios/axios": "javascript",
    "expressjs/express": "javascript",
    "iamkun/dayjs": "javascript",
    "Kong/insomnia": "javascript",
    "sveltejs/svelte": "javascript",
    "BurntSushi/ripgrep": "rust",
    "clap-rs/clap": "rust",
    "nushell/nushell": "rust",
    "serde-rs/serde": "rust",
    "sharkdp/bat": "rust",
    "sharkdp/fd": "rust",
    "rayon-rs/rayon": "rust",
    "tokio-rs/bytes": "rust",
    "tokio-rs/tokio": "rust",
    "tokio-rs/tracing": "rust",
    "darkreader/darkreader": "typescript",
    "mui/material-ui": "typescript",
    "vuejs/core": "typescript",
}

LANGUAGE_ALIASES = {
    "c++": "cpp",
    "cpp": "cpp",
    "c": "c",
    "go": "go",
    "java": "java",
    "js": "javascript",
    "javascript": "javascript",
    "python": "python",
    "rust": "rust",
    "ts": "typescript",
    "typescript": "typescript",
}


def normalize_language(value: object, repo_key: str) -> str:
    if value:
        key = str(value).strip().lower()
        if key in LANGUAGE_ALIASES:
            return LANGUAGE_ALIASES[key]
    return REPO_LANGUAGE.get(repo_key, "unknown")


def main() -> None:
    bench_home = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
    full_path = bench_home / "datasets" / "benchmarks" / "multi_swe_mini" / "full" / "train.jsonl"
    ids_dir = bench_home / "datasets" / "benchmarks" / "multi_swe_mini" / "ids"
    ids_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for line in full_path.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        org = str(row.get("org", ""))
        repo = str(row.get("repo", ""))
        repo_key = f"{org}/{repo}"
        language = normalize_language(row.get("language"), repo_key)
        row["_normalized_language"] = language
        rows.append(row)

    all_ids = [str(row["instance_id"]) for row in rows]
    (ids_dir / "multi_swe_mini_all_ids.txt").write_text("\n".join(all_ids) + "\n")

    by_language: dict[str, list[str]] = defaultdict(list)
    by_repo = Counter()
    for row in rows:
        by_language[row["_normalized_language"]].append(str(row["instance_id"]))
        by_repo[f"{row.get('org')}/{row.get('repo')}"] += 1

    for language, values in sorted(by_language.items()):
        filename = f"multi_swe_mini_{language}_ids.txt"
        (ids_dir / filename).write_text("\n".join(values) + "\n")

    summary = {
        "rows": len(rows),
        "languages": {language: len(values) for language, values in sorted(by_language.items())},
        "repos": dict(sorted(by_repo.items())),
        "ids_file": str(ids_dir / "multi_swe_mini_all_ids.txt"),
        "language_id_files": {
            language: str(ids_dir / f"multi_swe_mini_{language}_ids.txt")
            for language in sorted(by_language)
        },
    }
    summary_path = bench_home / "datasets" / "benchmarks" / "multi_swe_mini" / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")

    print("rows:", summary["rows"])
    print("summary:", summary_path)
    for language, count in summary["languages"].items():
        print(f"{language}: {count}")


if __name__ == "__main__":
    main()
