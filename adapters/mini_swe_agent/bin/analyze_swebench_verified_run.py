#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import yaml


BENCH_HOME = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()


def load_ids(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text().splitlines() if line.strip()]


def load_preds(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    data = json.loads(path.read_text())
    if isinstance(data, dict):
        return data
    return {str(row["instance_id"]): row for row in data}


def latest_exit_status_file(run_dir: Path) -> Path | None:
    def key(path: Path) -> float:
        match = re.fullmatch(r"exit_statuses_(.+)\.yaml", path.name)
        if not match:
            return path.stat().st_mtime
        try:
            return float(match.group(1))
        except ValueError:
            return path.stat().st_mtime

    patterns = [
        run_dir.glob("exit_statuses_*.yaml"),
        (run_dir / "logs" / "exit_statuses").glob("exit_statuses_*.yaml"),
    ]
    files: list[Path] = []
    for matches in patterns:
        files.extend(matches)
    files = sorted(files, key=key)
    return files[-1] if files else None


def load_latest_mini_status(path: Path | None) -> dict[str, str]:
    if path is None:
        return {}
    data = yaml.safe_load(path.read_text()) or {}
    by_status = data.get("instances_by_exit_status") or {}
    out = {}
    for status, instances in by_status.items():
        for instance_id in instances or []:
            out[str(instance_id)] = str(status)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze a mini-SWE-agent SWE-bench run.")
    parser.add_argument("run_dir", type=Path)
    parser.add_argument(
        "--ids",
        type=Path,
        default=BENCH_HOME / "datasets" / "benchmarks" / "swebench_verified" / "ids" / "verified_test_50_ids.txt",
    )
    parser.add_argument("--model", default=None)
    parser.add_argument("--eval-dir", type=Path, default=None)
    args = parser.parse_args()

    run_dir = args.run_dir.expanduser().resolve()
    ids_path = args.ids.expanduser().resolve()
    ids = load_ids(ids_path)
    preds = load_preds(run_dir / "preds.json")

    rows = []
    status_counts: Counter[str] = Counter()
    repo_counts: dict[str, Counter[str]] = defaultdict(Counter)
    submitted_rows = []
    all_prediction_rows = []
    patch_rows = []
    artifact_issues = []

    for instance_id in ids:
        repo = instance_id.split("__", 1)[0]
        traj_path = run_dir / instance_id / f"{instance_id}.traj.json"
        pred = preds.get(instance_id) or {}
        patch = pred.get("model_patch") or pred.get("patch") or pred.get("fix_patch") or ""
        model = args.model or pred.get("model_name_or_path") or pred.get("model") or "unknown"
        if traj_path.exists():
            traj = json.loads(traj_path.read_text())
            status = traj.get("info", {}).get("exit_status") or "Unknown"
            submission = traj.get("info", {}).get("submission") or ""
            api_calls = traj.get("info", {}).get("model_stats", {}).get("api_calls")
        else:
            status = "NoTrajectory"
            submission = ""
            api_calls = None

        if status == "Submitted" and not patch.strip():
            artifact_issues.append(f"{instance_id}: Submitted but preds.json has empty patch")
        if status != "Submitted" and patch.strip():
            artifact_issues.append(f"{instance_id}: non-Submitted status has non-empty patch")

        all_prediction_rows.append(
            {
                "instance_id": instance_id,
                "model_name_or_path": str(model),
                "model_patch": str(patch if status == "Submitted" else ""),
            }
        )

        status_counts[status] += 1
        repo_counts[repo][status] += 1
        row = {
            "instance_id": instance_id,
            "repo_group": repo,
            "status": status,
            "patch_chars": len(patch),
            "submission_chars": len(submission),
            "api_calls": api_calls,
            "traj": str(traj_path) if traj_path.exists() else "",
        }
        rows.append(row)
        if status == "Submitted" and patch.strip():
            submitted_rows.append(
                {
                    "instance_id": instance_id,
                    "model_name_or_path": str(model),
                    "model_patch": str(patch),
                }
            )
            patch_rows.append(row)

    eval_dir = args.eval_dir
    if eval_dir is None:
        if (
            run_dir.parent.parent.name == "mini_swe_agent"
            and run_dir.parent.parent.parent.name == "swebench_verified"
        ):
            model_slug = run_dir.parent.name
        else:
            model_slug = "legacy"
        eval_dir = BENCH_HOME / "evals" / "swebench_verified" / "mini_swe_agent" / model_slug / run_dir.name
    eval_dir.mkdir(parents=True, exist_ok=True)

    predictions_path = eval_dir / "predictions_submitted_only.jsonl"
    predictions_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in submitted_rows)
    )
    predictions_all_path = eval_dir / "predictions_all_50.jsonl"
    predictions_all_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in all_prediction_rows)
    )

    status_path = eval_dir / "status.tsv"
    with status_path.open("w") as handle:
        handle.write("instance_id\trepo_group\tstatus\tpatch_chars\tsubmission_chars\tapi_calls\ttraj\n")
        for row in rows:
            handle.write(
                "\t".join(
                    str(row[key])
                    for key in (
                        "instance_id",
                        "repo_group",
                        "status",
                        "patch_chars",
                        "submission_chars",
                        "api_calls",
                        "traj",
                    )
                )
                + "\n"
            )

    latest_status_file = latest_exit_status_file(run_dir)
    latest_mini_status = load_latest_mini_status(latest_status_file)
    if latest_mini_status:
        for row in rows:
            mini_status = latest_mini_status.get(row["instance_id"])
            if mini_status and mini_status != row["status"]:
                artifact_issues.append(
                    f"{row['instance_id']}: latest status file says {mini_status}, "
                    f"but trajectory artifact says {row['status']}"
                )

    report_path = eval_dir / "report.md"
    lines = [
        f"# SWE-bench Verified Run Report",
        "",
        f"- Run dir: `{run_dir}`",
        f"- ID list: `{ids_path}`",
        f"- Generated: `{datetime.now().isoformat(timespec='seconds')}`",
        f"- Latest mini status file: `{latest_status_file}`" if latest_status_file else "- Latest mini status file: none",
        f"- Official eval input: `{predictions_path}`",
        f"- Strict 50-row eval input: `{predictions_all_path}`",
        f"- Status TSV: `{status_path}`",
        "",
        "## Summary",
        "",
        f"- Total instances: {len(ids)}",
        f"- Trajectories present: {sum(1 for row in rows if row['traj'])}",
        f"- Predictions rows in preds.json: {len(preds)}",
        f"- Submitted patches for official eval: {len(submitted_rows)}",
        f"- Generation coverage: {len(submitted_rows)}/{len(ids)} = {len(submitted_rows) / len(ids):.1%}",
        "",
        "## Exit Status",
        "",
        "| Status | Count |",
        "|---|---:|",
    ]
    for status, count in status_counts.most_common():
        lines.append(f"| {status} | {count} |")

    if latest_mini_status:
        latest_counts = Counter(latest_mini_status.values())
        lines.extend(["", "## Latest Mini Status File", "", "| Status | Count |", "|---|---:|"])
        for status, count in latest_counts.most_common():
            lines.append(f"| {status} | {count} |")

    lines.extend(["", "## By Repo Group", "", "| Repo group | Submitted | LimitsExceeded | TimeExceeded | InternalServerError | NoTrajectory |"])
    lines.append("|---|---:|---:|---:|---:|---:|")
    for repo in sorted(repo_counts):
        counts = repo_counts[repo]
        lines.append(
            f"| {repo} | {counts['Submitted']} | {counts['LimitsExceeded']} | {counts['TimeExceeded']} | {counts['InternalServerError']} | {counts['NoTrajectory']} |"
        )

    if artifact_issues:
        lines.extend(["", "## Artifact Issues", ""])
        for issue in artifact_issues:
            lines.append(f"- {issue}")

    lines.extend(["", "## Submitted Patch Instances", ""])
    for row in patch_rows:
        lines.append(f"- `{row['instance_id']}`: {row['patch_chars']} chars")

    report_path.write_text("\n".join(lines) + "\n")

    print("run:", run_dir)
    print("status:", dict(status_counts))
    print("submitted_patches:", len(submitted_rows))
    print("predictions:", predictions_path)
    print("predictions_all:", predictions_all_path)
    print("report:", report_path)
    print("artifact_issues:", len(artifact_issues))


if __name__ == "__main__":
    main()
