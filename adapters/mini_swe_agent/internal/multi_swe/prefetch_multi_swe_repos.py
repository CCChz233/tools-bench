from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import subprocess
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open() as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
    return rows


def load_ids(path: Path | None) -> list[str] | None:
    if path is None:
        return None
    ids = [line.strip() for line in path.read_text().splitlines() if line.strip()]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate instance IDs in {path}")
    return ids


def select_rows(rows: list[dict], ids: list[str] | None, dataset_path: Path) -> list[dict]:
    rows_by_id = {row["instance_id"]: row for row in rows}
    if len(rows_by_id) != len(rows):
        raise ValueError(f"{dataset_path}: duplicate instance_id values")
    if ids is None:
        return rows
    missing = [instance_id for instance_id in ids if instance_id not in rows_by_id]
    if missing:
        raise ValueError(f"{dataset_path}: {len(missing)} ids missing; first: {missing[0]}")
    return [rows_by_id[instance_id] for instance_id in ids]


def list_name_for(id_list: Path | None) -> str:
    return id_list.stem if id_list else "all"


def required_repos(rows: list[dict]) -> dict[tuple[str, str], set[str]]:
    repos: dict[tuple[str, str], set[str]] = defaultdict(set)
    for row in rows:
        org = row["org"]
        repo = row["repo"]
        base = row.get("base")
        sha = ""
        if isinstance(base, dict):
            sha = str(base.get("sha", ""))
        sha = sha or str(row.get("base_sha") or row.get("base_commit") or "")
        if not sha:
            raise ValueError(f"{row.get('instance_id', '<unknown>')}: missing base sha")
        repos[(org, repo)].add(sha)
    return repos


def run_git(args: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        text=True,
        capture_output=True,
    )


def missing_commits(repo_dir: Path, commits: set[str]) -> list[str]:
    missing = []
    for commit in sorted(commits):
        completed = subprocess.run(
            ["git", "cat-file", "-e", f"{commit}^{{commit}}"],
            cwd=repo_dir,
            text=True,
            capture_output=True,
        )
        if completed.returncode != 0:
            missing.append(commit)
    return missing


def sync_repo(
    *,
    org: str,
    repo: str,
    commits: set[str],
    repo_root: Path,
    refresh: bool,
    dry_run: bool,
) -> dict:
    org_dir = repo_root / org
    repo_dir = org_dir / repo
    clone_url = f"https://github.com/{org}/{repo}.git"
    result = {
        "repo": f"{org}/{repo}",
        "repo_dir": str(repo_dir),
        "required_commits": len(commits),
        "status": "present",
        "fetched": False,
        "missing_commits": [],
    }

    if not repo_dir.exists():
        result["status"] = "missing"
        if dry_run:
            result["status"] = "would-clone"
            return result
        org_dir.mkdir(parents=True, exist_ok=True)
        run_git(["clone", clone_url, str(repo_dir)])
        result["status"] = "cloned"

    if not (repo_dir / ".git").exists():
        raise ValueError(f"not a git repository: {repo_dir}")

    missing_before = missing_commits(repo_dir, commits)
    if missing_before and (refresh or result["status"] in {"cloned", "missing"}):
        if dry_run:
            result["status"] = "would-fetch"
            result["missing_commits"] = missing_before
            return result
        run_git(["fetch", "--all", "--tags", "--prune"], cwd=repo_dir)
        result["fetched"] = True
        if result["status"] == "present":
            result["status"] = "fetched"

    missing_after = [] if dry_run else missing_commits(repo_dir, commits)
    result["missing_commits"] = missing_after
    if missing_after:
        result["status"] = "missing-commits"
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prefetch Multi-SWE repositories for offline evaluation."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("datasets/benchmarks/multi_swe_mini/full/train.jsonl"),
    )
    parser.add_argument("--id-list", type=Path)
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path("datasets/repos/cache/repos/multi-swe"),
    )
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    bench_home = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
    dataset_path = (bench_home / args.dataset).resolve() if not args.dataset.is_absolute() else args.dataset.resolve()
    id_list = (
        (bench_home / args.id_list).resolve() if args.id_list and not args.id_list.is_absolute() else args.id_list.resolve()
    ) if args.id_list else None
    repo_root = (bench_home / args.repo_root).resolve() if not args.repo_root.is_absolute() else args.repo_root.resolve()

    rows = load_jsonl(dataset_path)
    ids = load_ids(id_list)
    selected_rows = select_rows(rows, ids, dataset_path)
    repos = required_repos(selected_rows)
    selected_name = list_name_for(id_list)

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as executor:
        futures = {
            executor.submit(
                sync_repo,
                org=org,
                repo=repo,
                commits=commits,
                repo_root=repo_root,
                refresh=args.refresh,
                dry_run=args.dry_run,
            ): (org, repo)
            for (org, repo), commits in sorted(repos.items())
        }
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())

    results.sort(key=lambda item: item["repo"])
    manifest_dir = bench_home / "docker" / "manifests"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    repo_list_path = manifest_dir / f"multi_swe_mini__{selected_name}.repos.txt"
    repo_list_path.write_text("".join(f"{item['repo']}\n" for item in results))

    summary = {
        "benchmark": "multi_swe_mini",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": str(dataset_path.relative_to(bench_home)),
        "id_list": str(id_list.relative_to(bench_home)) if id_list else None,
        "repo_root": str(repo_root.relative_to(bench_home)) if repo_root.is_relative_to(bench_home) else str(repo_root),
        "selected_instances": len(selected_rows),
        "unique_repos": len(results),
        "dry_run": args.dry_run,
        "refresh": args.refresh,
        "results": results,
    }
    summary_path = manifest_dir / f"multi_swe_mini__{selected_name}.repos.metadata.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")

    failures = [item for item in results if item["status"] == "missing-commits"]
    print(f"dataset: {dataset_path}")
    print(f"id_list: {id_list or 'all'}")
    print(f"repo_root: {repo_root}")
    print(f"instances: {len(selected_rows)}")
    print(f"unique_repos: {len(results)}")
    print(f"repo_list: {repo_list_path}")
    print(f"summary: {summary_path}")
    if failures:
        print(f"repos_missing_commits: {len(failures)}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
