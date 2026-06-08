# Multi-SWE-bench Mini Runbook

This guide covers `ByteDance-Seed/Multi-SWE-bench_mini`.

## Important Paths

- Dataset: `/Users/chz/bench/datasets/benchmarks/multi_swe_mini/full/train.jsonl`
- ID lists: `/Users/chz/bench/datasets/benchmarks/multi_swe_mini/ids`
- Subsets: `/Users/chz/bench/datasets/benchmarks/multi_swe_mini/subsets`
- Official harness source: `/Users/chz/bench/adapters/harnesses/multi_swe_bench`
- Default eval workspace: `/Users/chz/bench/evals/multi_swe_mini/mini_swe_agent/default`

## Prepare Dataset

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini.sh
```

If Hugging Face TLS fails on the local network:

```zsh
cd /Users/chz/bench
conda activate repomem
HF_INSECURE=1 python /Users/chz/bench/adapters/mini_swe_agent/internal/multi_swe/download_multi_swe_mini.py
python /Users/chz/bench/adapters/mini_swe_agent/internal/multi_swe/index_multi_swe_mini.py
python /Users/chz/bench/adapters/mini_swe_agent/internal/multi_swe/write_multi_swe_eval_config.py
```

## Prepare Offline Assets

This is the canonical path when the target server has no network or when you want all cacheable assets prepared locally first.

Full dataset:

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh
```

Subset:

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh \
  /Users/chz/bench/datasets/benchmarks/multi_swe_mini/ids/multi_swe_mini_smoke_1_ids.txt
```

What this prepares:

- canonical dataset under `/Users/chz/bench/datasets/benchmarks/multi_swe_mini`
- repo cache under `/Users/chz/bench/datasets/repos/cache/repos/multi-swe`
- image lists under `/Users/chz/bench/docker/manifests`
- eval config with `need_clone=false` under `/Users/chz/bench/evals/multi_swe_mini/mini_swe_agent/default/config.json`

## Create A Subset

```zsh
cd /Users/chz/bench
python /Users/chz/bench/adapters/mini_swe_agent/internal/multi_swe/make_multi_swe_dataset_from_ids.py \
  /Users/chz/bench/datasets/benchmarks/multi_swe_mini/ids/multi_swe_mini_python_ids.txt \
  /Users/chz/bench/datasets/benchmarks/multi_swe_mini/subsets/multi_swe_mini_python
```

## Convert Predictions

If an agent emits rows with `instance_id` and `model_patch`, convert them to the official format:

```zsh
cd /Users/chz/bench
python /Users/chz/bench/adapters/mini_swe_agent/internal/multi_swe/convert_multi_swe_predictions.py \
  /path/to/agent_predictions.jsonl \
  /Users/chz/bench/evals/multi_swe_mini/mini_swe_agent/default/predictions.jsonl
```

## Run Evaluator

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/multi_swe/run-multi-swe-mini-eval.sh
```

## Server Notes

If the server has internet, you can sync the repo, then pull the image list directly on the server:

```zsh
ALLOW_LARGE_PULL=1 /data/bench/adapters/mini_swe_agent/bin/docker/pull-docker-images-from-list.sh \
  /data/bench/docker/manifests/multi_swe_mini__all.images.txt
```

If the server has no internet, prepare the offline assets locally, sync the repo cache, then relay the images:

```zsh
/Users/chz/bench/adapters/mini_swe_agent/bin/docker/relay-docker-images-to-server.sh \
  user@server \
  /Users/chz/bench/docker/manifests/multi_swe_mini__all.images.txt
```

Current `multi_swe_mini` offline prep resolves to 400 instances and 43 unique repositories.

## Smoke Gold Check

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/multi_swe/run-multi-swe-mini-smoke-gold.sh
```
