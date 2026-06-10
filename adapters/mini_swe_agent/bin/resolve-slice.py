#!/usr/bin/env python3
"""Resolve a Verified slice manifest into ID_LIST / RUN_ID for scrpts."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

AGENT_HOME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AGENT_HOME))

from lib.paths import bench_home  # noqa: E402

SLICES_DIR = bench_home() / "datasets" / "benchmarks" / "swebench_verified" / "slices"
VARIANTS = ("baseline", "repograph", "locagent")


def load_slice(slice_id: str) -> dict:
    path = SLICES_DIR / f"{slice_id}.json"
    if not path.exists():
        known = sorted(p.stem for p in SLICES_DIR.glob("*.json"))
        raise SystemExit(f"unknown slice '{slice_id}'; known: {', '.join(known) or '(none)'}")
    return json.loads(path.read_text())


def list_slices() -> None:
    for path in sorted(SLICES_DIR.glob("*.json")):
        data = json.loads(path.read_text())
        print(
            f"{data['id']}\t{data.get('instance_count', '?')}\t"
            f"{data.get('benchctl_id_list', '')}\t{data.get('name', '')}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Resolve SWE-bench Verified slice manifest.")
    parser.add_argument("slice_id", nargs="?", help="e.g. verified_mini")
    parser.add_argument("--variant", default="repograph", choices=VARIANTS)
    parser.add_argument("--list", action="store_true", help="List available slices")
    parser.add_argument("--shell", action="store_true", help="Print export statements for bash")
    parser.add_argument("--json", action="store_true", help="Print resolved fields as JSON")
    args = parser.parse_args()

    if args.list:
        list_slices()
        return
    if not args.slice_id:
        parser.error("slice_id required unless --list")

    data = load_slice(args.slice_id)
    run_ids = data.get("run_ids") or {}
    if args.variant not in run_ids:
        raise SystemExit(f"slice {args.slice_id} has no run_ids.{args.variant}")

    resolved = {
        "slice": data["id"],
        "name": data.get("name", ""),
        "variant": args.variant,
        "id_list": data["benchctl_id_list"],
        "ids_file": str(bench_home() / data["ids_file"]),
        "instance_count": data.get("instance_count"),
        "run_id": run_ids[args.variant],
        "docker_manifest": data.get("docker_manifest"),
    }

    if args.shell:
        exports = {
            "SLICE": data["id"],
            "ID_LIST": data["benchctl_id_list"],
        }
        if not os.environ.get("RUN_ID"):
            exports["RUN_ID"] = run_ids[args.variant]
        for key, value in exports.items():
            print(f'export {key}="{value}"')
        return

    if args.json:
        print(json.dumps(resolved, indent=2, ensure_ascii=False))
        return

    print(f"slice: {resolved['slice']} ({resolved['name']})")
    print(f"variant: {resolved['variant']}")
    print(f"id_list: {resolved['id_list']} ({resolved['instance_count']} instances)")
    print(f"ids_file: {resolved['ids_file']}")
    print(f"run_id: {resolved['run_id']}")
    if resolved["docker_manifest"]:
        print(f"docker_manifest: {bench_home() / resolved['docker_manifest']}")


if __name__ == "__main__":
    main()
