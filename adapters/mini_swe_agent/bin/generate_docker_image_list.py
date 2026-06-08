from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path


BENCHMARKS = {
    "swebench_verified": {
        "dataset": Path("datasets/benchmarks/swebench_verified/full/test.jsonl"),
        "expected_rows": 500,
    },
    "multi_swe_mini": {
        "dataset": Path("datasets/benchmarks/multi_swe_mini/full/train.jsonl"),
        "expected_rows": 400,
    },
}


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


def image_for_row(benchmark: str, row: dict) -> str:
    if benchmark == "swebench_verified":
        explicit = row.get("image_name") or row.get("docker_image")
        if explicit:
            return explicit
        docker_id = row["instance_id"].replace("__", "_1776_")
        return f"docker.io/swebench/sweb.eval.x86_64.{docker_id}:latest".lower()

    if benchmark == "multi_swe_mini":
        return f"mswebench/{row['org']}_m_{row['repo']}:pr-{row['number']}".lower()

    raise ValueError(f"unsupported benchmark: {benchmark}")


def portable_path(path: Path, bench_home: Path) -> str:
    try:
        return str(path.relative_to(bench_home))
    except ValueError:
        return str(path)


def generate_image_list(
    *,
    bench_home: Path,
    benchmark: str,
    id_list: Path | None = None,
    output: Path | None = None,
    rows: list[dict] | None = None,
) -> tuple[Path, dict]:
    if benchmark not in BENCHMARKS:
        raise ValueError(f"unsupported benchmark: {benchmark}")

    config = BENCHMARKS[benchmark]
    dataset_path = bench_home / config["dataset"]
    rows = rows if rows is not None else load_jsonl(dataset_path)
    if len(rows) != config["expected_rows"]:
        raise ValueError(
            f"{dataset_path}: expected {config['expected_rows']} rows, found {len(rows)}"
        )

    rows_by_id = {row["instance_id"]: row for row in rows}
    if len(rows_by_id) != len(rows):
        raise ValueError(f"{dataset_path}: duplicate instance_id values")

    ids = load_ids(id_list)
    if ids is None:
        selected_rows = rows
        list_name = "all"
    else:
        missing = [instance_id for instance_id in ids if instance_id not in rows_by_id]
        if missing:
            raise ValueError(
                f"{id_list}: {len(missing)} IDs are not in {dataset_path}; first: {missing[0]}"
            )
        selected_rows = [rows_by_id[instance_id] for instance_id in ids]
        list_name = id_list.stem

    images = [image_for_row(benchmark, row) for row in selected_rows]
    if len(images) != len(set(images)):
        raise ValueError(f"{benchmark}/{list_name}: duplicate Docker image names")

    if output is None:
        output = (
            bench_home
            / "docker"
            / "manifests"
            / f"{benchmark}__{list_name}.images.txt"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(images) + "\n")

    metadata = {
        "benchmark": benchmark,
        "dataset": portable_path(dataset_path, bench_home),
        "id_list": portable_path(id_list, bench_home) if id_list else None,
        "image_list": portable_path(output, bench_home),
        "image_count": len(images),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    metadata_path = output.with_suffix(".metadata.json")
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n")
    return output, metadata


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the Docker image list for a benchmark or instance-ID list."
    )
    parser.add_argument("benchmark", choices=sorted(BENCHMARKS))
    parser.add_argument("--id-list", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    bench_home = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
    id_list = args.id_list.expanduser().resolve() if args.id_list else None
    output = args.output.expanduser().resolve() if args.output else None
    path, metadata = generate_image_list(
        bench_home=bench_home,
        benchmark=args.benchmark,
        id_list=id_list,
        output=output,
    )
    print(f"wrote: {path}")
    print(f"images: {metadata['image_count']}")


if __name__ == "__main__":
    main()
