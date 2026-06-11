# Multi-SWE-bench Mini Runbook

This guide covers `ByteDance-Seed/Multi-SWE-bench_mini`.

> **Language / tools:** Multi-SWE mini is **multi-language** (C, Go, Java, Rust, TypeScript, …).  
> In `tools-bench`, use it for **mini-swe-agent baseline (A0) only**.  
> **RepoGraph, LocAgent, and other structure CLI tools are Python / Verified-only** — do not attach them to Multi-SWE runs.  
> See [paper_baseline_comparison.md](paper_baseline_comparison.md#语言与-benchmark-支持必读).

```bash
export BENCH_HOME=/data1/tools-bench
cd "$BENCH_HOME"
export BENCH_CONDA_ENV=miniswe
conda activate "$BENCH_CONDA_ENV"
```

## Agent runs (baseline only)

```bash
./scrpts/run_multi_swe_deepseek_v4_flash.sh
./scrpts/eval_multi_swe_deepseek_v4_flash.sh
```

Uses `run_multi_swe_agent.py` (not `mini-extra swebench`). No `benchctl --toolset` profile exists for Multi-SWE.

## Important Paths

| Path | Purpose |
|------|---------|
| `$BENCH_HOME/datasets/benchmarks/multi_swe_mini/full/train.jsonl` | Full dataset (400 rows) |
| `$BENCH_HOME/datasets/benchmarks/multi_swe_mini/ids` | ID lists by language and smoke |
| `$BENCH_HOME/datasets/benchmarks/multi_swe_mini/subsets` | Generated subsets |
| `$BENCH_HOME/adapters/harnesses/multi_swe_bench` | Official harness source |
| `$BENCH_HOME/evals/multi_swe_mini/mini_swe_agent/default` | Default eval workspace |

## Prepare Dataset

```bash
./adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini.sh
```

If Hugging Face TLS fails on the local network:

```bash
HF_INSECURE=1 python adapters/mini_swe_agent/internal/multi_swe/download_multi_swe_mini.py
python adapters/mini_swe_agent/internal/multi_swe/index_multi_swe_mini.py
python adapters/mini_swe_agent/internal/multi_swe/write_multi_swe_eval_config.py
```

## Prepare Offline Assets

Canonical path when the target server has no network or you want all cacheable assets prepared locally first.

Full dataset:

```bash
./adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh
```

Subset:

```bash
./adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh \
  "$BENCH_HOME/datasets/benchmarks/multi_swe_mini/ids/multi_swe_mini_smoke_1_ids.txt"
```

This prepares:

- canonical dataset under `datasets/benchmarks/multi_swe_mini`
- repo cache under `datasets/repos/cache/repos/multi-swe`
- image lists under `docker/manifests`
- eval config with `need_clone=false` under `evals/multi_swe_mini/mini_swe_agent/default/config.json`

## Create a Subset

```bash
python adapters/mini_swe_agent/internal/multi_swe/make_multi_swe_dataset_from_ids.py \
  "$BENCH_HOME/datasets/benchmarks/multi_swe_mini/ids/multi_swe_mini_python_ids.txt" \
  "$BENCH_HOME/datasets/benchmarks/multi_swe_mini/subsets/multi_swe_mini_python"
```

## Convert Predictions

If an agent emits rows with `instance_id` and `model_patch`, convert to the official format:

```bash
python adapters/mini_swe_agent/internal/multi_swe/convert_multi_swe_predictions.py \
  /path/to/agent_predictions.jsonl \
  "$BENCH_HOME/evals/multi_swe_mini/mini_swe_agent/default/predictions.jsonl"
```

## Run Evaluator

```bash
./adapters/mini_swe_agent/bin/multi_swe/run-multi-swe-mini-eval.sh
```

## Server Notes

Online server — pull images directly:

```bash
ALLOW_LARGE_PULL=1 "$BENCH_HOME/adapters/mini_swe_agent/bin/docker/pull-docker-images-from-list.sh" \
  "$BENCH_HOME/docker/manifests/multi_swe_mini__all.images.txt"
```

Offline server — relay from a connected machine:

```bash
ALLOW_LARGE_TRANSFER=1 "$BENCH_HOME/adapters/mini_swe_agent/bin/docker/relay-docker-images-to-server.sh" \
  user@server \
  "$BENCH_HOME/docker/manifests/multi_swe_mini__all.images.txt"
```

Offline prep resolves to 400 instances and 43 unique repositories.

## Smoke Gold Check

```bash
./adapters/mini_swe_agent/bin/multi_swe/run-multi-swe-mini-smoke-gold.sh
```
