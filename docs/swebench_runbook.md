# SWE-bench Verified Runbook

Platform guide for SWE-bench Verified via `benchctl`.

## Environment

```bash
export BENCH_HOME=/data1/tools-bench
cd "$BENCH_HOME"
export BENCH_CONDA_ENV=miniswe
conda activate "$BENCH_CONDA_ENV"

export HF_HOME="$BENCH_HOME/datasets/benchmarks/cache/hf"
export HF_DATASETS_CACHE="$HF_HOME/datasets"
export HUGGINGFACE_HUB_CACHE="$HF_HOME/hub"

source adapters/mini_swe_agent/config/secrets.env
```

Secrets (API keys, endpoints) load from `adapters/mini_swe_agent/config/secrets.env`. Copy from `secrets.env.example` on a new machine. Run limits and defaults live in `adapters/mini_swe_agent/profiles/`.

## Important Paths

| Path | Purpose |
|------|---------|
| `$BENCH_HOME/agents/mini_swe_agent/source` | Agent source |
| `$BENCH_HOME/adapters/mini_swe_agent/bin` | `benchctl`, `run-mini.sh` |
| `$BENCH_HOME/datasets/benchmarks/swebench_verified/full/test.jsonl` | Full dataset (500) |
| `$BENCH_HOME/datasets/benchmarks/swebench_verified/ids` | ID lists (`first_10`, `first_50`, etc.) |
| `$BENCH_HOME/experiments/swebench_verified/mini_swe_agent/<model>/<run_id>` | Raw outputs |
| `$BENCH_HOME/evals/swebench_verified/mini_swe_agent/<model>/<run_id>` | Eval outputs |

## Run Baseline

Smoke 10:

```bash
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list first_10 \
  --model openai/DeepSeek-V4-Flash \
  --try 1
```

Shortcut:

```bash
./adapters/mini_swe_agent/bin/run-mini.sh baseline first_10 openai/DeepSeek-V4-Flash
```

Baseline 50:

```bash
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list first_50 \
  --model openai/DeepSeek-V4-Flash \
  --try 1
```

All 500:

```bash
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_full \
  --workers 1 \
  --model openai/DeepSeek-V4-Flash
```

With Aider RepoMap, LocAgent, or RepoGraph (**Python / Verified only** — not for Multi-SWE):

```bash
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_tools \
  --toolset aider_repomap_available_cli \
  --id-list smoke_2 \
  --model openai/DeepSeek-V4-Flash

python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_tools \
  --toolset loc_agent_available_cli \
  --id-list first_10 \
  --model openai/DeepSeek-V4-Flash

TOOLS=aider_repomap ./adapters/mini_swe_agent/bin/run-mini.sh tools smoke_2 openai/DeepSeek-V4-Flash
TOOLS=repo_graph ./adapters/mini_swe_agent/bin/run-mini.sh tools first_10 openai/DeepSeek-V4-Flash
```

Language / benchmark matrix: [paper_baseline_comparison.md](paper_baseline_comparison.md#语言与-benchmark-支持必读).

## Native Debug

Use direct `mini-extra` only for quick debugging without registry/toolset
metadata:

```bash
mini-extra swebench \
  --subset "$BENCH_HOME/datasets/benchmarks/swebench_verified/full" \
  --split test \
  --slice 0:2 \
  -o /data1/experiments/native_debug \
  -m openai/DeepSeek-V4-Flash \
  -w 1
```

## Analyze Run

```bash
python adapters/mini_swe_agent/bin/analyze_swebench_verified_run.py \
  "$BENCH_HOME/experiments/swebench_verified/mini_swe_agent/<model_slug>/<run_id>" \
  --ids "$BENCH_HOME/datasets/benchmarks/swebench_verified/ids/verified_test_50_ids.txt"
```

Writes prediction files and a report under:

```text
$BENCH_HOME/evals/swebench_verified/mini_swe_agent/<model_slug>/<run_id>/
```

## Useful `benchctl` Commands

```bash
python adapters/mini_swe_agent/bin/benchctl.py list-profiles
python adapters/mini_swe_agent/bin/benchctl.py list-runs --benchmark swebench_verified
python adapters/mini_swe_agent/bin/benchctl.py summarize <run_id>
python adapters/mini_swe_agent/bin/benchctl.py show <run_id>
```

## Notes

- `Submitted` means the agent produced a patch; official pass/fail still requires the SWE-bench harness (`resolved` metric).
- Re-run failed instances only: add `--redo-failed` to `benchctl run`.
- SWE-bench Verified does not require a local repo cache unless using a host-side tool such as LocAgent.

## Server / Offline Notes

If the target server has internet, pull only the image list you need:

```bash
"$BENCH_HOME/adapters/mini_swe_agent/bin/docker/pull-docker-images-from-list.sh" \
  "$BENCH_HOME/docker/manifests/swebench_verified__verified_test_10_ids.images.txt"
```

If the server has no internet, export and copy a Docker archive:

```bash
FORCE_OVERWRITE=1 "$BENCH_HOME/adapters/mini_swe_agent/bin/docker/save-docker-images-from-list.sh" \
  "$BENCH_HOME/docker/manifests/swebench_verified__verified_test_50_ids.images.txt"
```

Load on the target machine:

```bash
gzip -dc /data1/docker/swebench_verified__verified_test_50_ids.docker-save.tar.gz | docker load
```

For a fresh GitHub clone on a server, use [github_server_runbook.md](github_server_runbook.md).
