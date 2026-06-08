# SWE-bench Verified Runbook

Canonical local guide for SWE-bench Verified baselines in `/Users/chz/bench`.

## Environment

```zsh
conda activate repomem
cd /Users/chz/bench
export BENCH_HOME=/Users/chz/bench
export HF_HOME=/Users/chz/bench/datasets/benchmarks/cache/hf
export HF_DATASETS_CACHE=/Users/chz/bench/datasets/benchmarks/cache/hf/datasets
export HUGGINGFACE_HUB_CACHE=/Users/chz/bench/datasets/benchmarks/cache/hf/hub
```

Endpoint/model config is loaded from:

```text
/Users/chz/bench/adapters/mini_swe_agent/config/.env
```

## Important Paths

- Agent source: `/Users/chz/bench/agents/mini_swe_agent/source`
- Adapter scripts: `/Users/chz/bench/adapters/mini_swe_agent/bin`
- Full dataset: `/Users/chz/bench/datasets/benchmarks/swebench_verified/full/test.jsonl`
- ID lists: `/Users/chz/bench/datasets/benchmarks/swebench_verified/ids`
- Generated subsets: `/Users/chz/bench/datasets/benchmarks/swebench_verified/subsets`
- Raw run outputs: `/Users/chz/bench/experiments/swebench_verified/mini_swe_agent/<model>/<run_id>`
- Evaluation outputs: `/Users/chz/bench/evals/swebench_verified/mini_swe_agent/<model>/<run_id>`

## Run Baseline

Smoke 10:

```zsh
cd /Users/chz/bench
RUN_ID=baseline_deepseek_verified_10 \
/Users/chz/bench/adapters/mini_swe_agent/bin/run-mini-verified-ids-sequential.sh \
  /Users/chz/bench/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt \
  openai/DeepSeek-V4-Flash
```

Baseline 50:

```zsh
cd /Users/chz/bench
RUN_ID=baseline_deepseek_verified_50 \
/Users/chz/bench/adapters/mini_swe_agent/bin/run-mini-verified-ids-sequential.sh \
  /Users/chz/bench/datasets/benchmarks/swebench_verified/ids/verified_test_50_ids.txt \
  openai/DeepSeek-V4-Flash
```

All 500:

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/run-mini-verified-full.sh \
  1 \
  openai/DeepSeek-V4-Flash
```

## Analyze Run

```zsh
cd /Users/chz/bench
python /Users/chz/bench/adapters/mini_swe_agent/bin/analyze_swebench_verified_run.py \
  /Users/chz/bench/experiments/swebench_verified/mini_swe_agent/<model>/<run_id> \
  --ids /Users/chz/bench/datasets/benchmarks/swebench_verified/ids/verified_test_50_ids.txt
```

This writes prediction files and a report under:

```text
/Users/chz/bench/evals/swebench_verified/mini_swe_agent/<model>/<run_id>
```

## Notes

- `Submitted` means the agent produced a patch; official pass/fail still requires the SWE-bench harness.
- Old run artifacts were moved to `/Users/chz/bench/experiments/legacy_runs`.
- Old eval artifacts were moved to `/Users/chz/bench/evals/legacy`.

## Server Notes

If the target server has internet, sync the repo and pull only the image list you need:

```zsh
/data/bench/adapters/mini_swe_agent/bin/pull-docker-images-from-list.sh \
  /data/bench/docker/manifests/swebench_verified__verified_test_10_ids.images.txt
```

If the target server has no internet, prepare and relay the images from the local machine:

```zsh
/Users/chz/bench/adapters/mini_swe_agent/bin/relay-docker-images-to-server.sh \
  user@server \
  /Users/chz/bench/docker/manifests/swebench_verified__verified_test_10_ids.images.txt
```

SWE-bench Verified itself does not require a local repo cache unless you are using a host-side tool such as LocAgent.
