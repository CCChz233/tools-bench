# GitHub Server Runbook

Use this when the code has been pushed to GitHub and the experiments will run on
a server. This assumes the server has Docker and can reach the model API. If the
server cannot pull Docker images, copy/load the Docker archive separately.

## What Goes to GitHub

Commit source, adapters, registry metadata, id lists, and docs.

Do not commit:

```text
tools/*/source/                 upstream clones; recreate on the server
datasets/**/full/               benchmark data; download or rsync
experiments/                    run artifacts
evals/                          eval artifacts
*.docker-save.tar.gz            Docker image archives; copy outside git
```

Before pushing:

```bash
git status --short
git diff --stat
```

The current `smoke_2` id list should be committed:

```text
datasets/benchmarks/swebench_verified/ids/verified_smoke_2_ids.txt
```

## Server Bootstrap

```bash
git clone <your-github-url> /data1/tools-bench
cd /data1/tools-bench

export BENCH_HOME=/data1/tools-bench
export BENCH_CONDA_ENV=miniswe
conda activate "$BENCH_CONDA_ENV"
```

Create server secrets from the example:

```bash
cp adapters/mini_swe_agent/config/secrets.env.example \
  adapters/mini_swe_agent/config/secrets.env
vim adapters/mini_swe_agent/config/secrets.env
source adapters/mini_swe_agent/config/secrets.env
```

Quick model API check:

```bash
curl -sS --max-time 10 "$OPENAI_BASE_URL/models"
```

If this returns `Connection reset by peer`, do not start a long run; fix the
model service or endpoint first.

## Python Environment Checks

The runner uses the vendored mini-SWE-agent source when present:

```bash
conda run --no-capture-output -n "$BENCH_CONDA_ENV" \
  env PYTHONPATH="$BENCH_HOME/agents/mini_swe_agent/source/src" \
  python -m minisweagent.run.utilities.mini_extra --help
```

Basic imports:

```bash
conda run --no-capture-output -n "$BENCH_CONDA_ENV" \
  python - <<'PY'
import datasets, litellm, yaml
print("base imports ok")
PY
```

## Restore Aider RepoMap Upstream

`tools/aider_repomap/source/` is intentionally ignored by git. Recreate it on
the server and pin it:

```bash
mkdir -p tools/aider_repomap
git clone https://github.com/Aider-AI/aider.git tools/aider_repomap/source
git -C tools/aider_repomap/source checkout 5dc9490

conda run --no-capture-output -n "$BENCH_CONDA_ENV" \
  python -m pip install -e "$BENCH_HOME/tools/aider_repomap/source"
```

Verify:

```bash
git -C tools/aider_repomap/source rev-parse --short HEAD
conda run --no-capture-output -n "$BENCH_CONDA_ENV" \
  python -c 'import aider.repomap, grep_ast; print("aider repomap ok")'
```

Offline server: copy this directory from another machine instead of cloning:

```bash
rsync -avh tools/aider_repomap/source/ \
  user@server:/data1/tools-bench/tools/aider_repomap/source/
```

Known dependency note: this Aider pin can conflict with packages already in the
environment, especially `packaging`, `sympy`, and `huggingface-hub`. For A1
runs, keep the Aider-compatible versions unless another tool is proven broken.

## SWE-bench Verified Data

The runner expects:

```text
$BENCH_HOME/datasets/benchmarks/swebench_verified/full/test.jsonl
```

Online server:

```bash
mkdir -p datasets/benchmarks/swebench_verified/full
conda run --no-capture-output -n "$BENCH_CONDA_ENV" python - <<'PY'
import json
from datasets import load_dataset
from pathlib import Path

out = Path("datasets/benchmarks/swebench_verified/full/test.jsonl")
rows = load_dataset("SWE-bench/SWE-bench_Verified", split="test")
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", encoding="utf-8") as f:
    for row in rows:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print(out, len(rows))
PY
```

Offline server: rsync this directory from a machine that already has it.

```bash
rsync -avh datasets/benchmarks/swebench_verified/full/ \
  user@server:/data1/tools-bench/datasets/benchmarks/swebench_verified/full/
```

## Docker Images

Online server, pull only the slice you need:

```bash
"$BENCH_HOME/adapters/mini_swe_agent/bin/docker/pull-docker-images-from-list.sh" \
  "$BENCH_HOME/docker/manifests/swebench_verified__verified_smoke_2_ids.images.txt"
```

Offline server, load the archive copied outside git:

```bash
gzip -dc /data1/docker/swebench_verified__verified_test_50_ids.docker-save.tar.gz \
  | docker load
```

Verify one smoke image:

```bash
docker image inspect \
  docker.io/swebench/sweb.eval.x86_64.astropy_1776_astropy-12907:latest >/dev/null
```

## Static Checks

```bash
python -m compileall adapters/mini_swe_agent
python -m json.tool adapters/registry/tools/aider_repomap.json >/dev/null
python -m json.tool adapters/registry/toolsets/aider_repomap_available_cli.json >/dev/null
```

## Smoke Runs

Use the same `smoke_2` id list for all A0-A2 comparisons.

### A0: mini-SWE-agent only

```bash
BENCH_HOME=/data1/tools-bench \
BENCH_CONDA_ENV=miniswe \
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list smoke_2 \
  --model openai/DeepSeek-V4-Flash \
  --run-id server_smoke_baseline_2 \
  --workers 1
```

### A1: mini-SWE-agent + Aider RepoMap

```bash
BENCH_HOME=/data1/tools-bench \
BENCH_CONDA_ENV=miniswe \
BENCH_KEEP_IMAGES=1 \
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_tools \
  --toolset aider_repomap_available_cli \
  --id-list smoke_2 \
  --model openai/DeepSeek-V4-Flash \
  --run-id server_smoke_aider_repomap_2 \
  --workers 1
```

### A2: mini-SWE-agent + RepoGraph CLI

```bash
BENCH_HOME=/data1/tools-bench \
BENCH_CONDA_ENV=miniswe \
BENCH_KEEP_IMAGES=1 \
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_tools \
  --toolset repo_graph_available_cli \
  --id-list smoke_2 \
  --model openai/DeepSeek-V4-Flash \
  --run-id server_smoke_repograph_2 \
  --workers 1
```

Shortcut equivalents:

```bash
./adapters/mini_swe_agent/bin/run-mini.sh baseline smoke_2 openai/DeepSeek-V4-Flash
TOOLS=aider_repomap ./adapters/mini_swe_agent/bin/run-mini.sh tools smoke_2 openai/DeepSeek-V4-Flash
TOOLS=repo_graph ./adapters/mini_swe_agent/bin/run-mini.sh tools smoke_2 openai/DeepSeek-V4-Flash
```

## Verify Outputs

For each run:

```bash
RUN_DIR="$BENCH_HOME/experiments/swebench_verified/mini_swe_agent/openai_DeepSeek-V4-Flash/<run_id>"
test -f "$RUN_DIR/preds.json"
find "$RUN_DIR" -name '*.traj.json' | wc -l
python adapters/mini_swe_agent/bin/benchctl.py summarize <run_id>
```

Tool trajectories should include tool calls:

```bash
rg '"repomap (show|search)|repograph ' \
  "$BENCH_HOME/experiments/swebench_verified/mini_swe_agent/openai_DeepSeek-V4-Flash"
```

Aider materializer artifacts:

```text
experiments/.../<run_id>/tool_manifests/<instance_id>.json
experiments/.../<run_id>/tool_runtime/<instance_id>/bin/repomap
experiments/.../<run_id>/tool_runtime/<instance_id>/aider_repomap/map.md
```

## Troubleshooting

Docker daemon unavailable:

```bash
docker info
systemctl status docker
```

Model endpoint unavailable:

```bash
curl -sS --max-time 10 "$OPENAI_BASE_URL/models"
```

Aider source missing:

```text
missing Aider RepoMap source: tools/aider_repomap/source/aider/repomap.py
```

Fix by rerunning the Aider clone/pin/install steps above.

No `map.md` in runtime:

```bash
python adapters/tools/aider_repomap/cli/repomap_cli.py \
  --map-dir <runtime>/aider_repomap show
```

If this exits `3`, check:

```text
experiments/.../tool_outputs/aider_repomap/<instance_id>/generator_stdout.log
experiments/.../tool_outputs/aider_repomap/<instance_id>/docker_copy.log
```

Large Docker archives should stay outside git. Copy them to `/data1/docker/` or
another server-local directory and load them with `docker load`.
