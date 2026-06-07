# Multi-SWE-bench Mini Runbook

This guide covers `ByteDance-Seed/Multi-SWE-bench_mini`.

## Important Paths

- Dataset: `/Users/chz/bench/datasets/multi_swe_mini/full/train.jsonl`
- ID lists: `/Users/chz/bench/datasets/multi_swe_mini/ids`
- Subsets: `/Users/chz/bench/datasets/multi_swe_mini/subsets`
- Official harness source: `/Users/chz/bench/adapters/harnesses/multi_swe_bench`
- Default eval workspace: `/Users/chz/bench/evals/multi_swe_mini/mini_swe_agent/default`

## Prepare Dataset

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/prepare-multi-swe-mini.sh
```

If Hugging Face TLS fails on the local network:

```zsh
cd /Users/chz/bench
conda activate repomem
HF_INSECURE=1 python /Users/chz/bench/adapters/mini_swe_agent/bin/download_multi_swe_mini.py
python /Users/chz/bench/adapters/mini_swe_agent/bin/index_multi_swe_mini.py
python /Users/chz/bench/adapters/mini_swe_agent/bin/write_multi_swe_eval_config.py
```

## Create A Subset

```zsh
cd /Users/chz/bench
python /Users/chz/bench/adapters/mini_swe_agent/bin/make_multi_swe_dataset_from_ids.py \
  /Users/chz/bench/datasets/multi_swe_mini/ids/multi_swe_mini_python_ids.txt \
  /Users/chz/bench/datasets/multi_swe_mini/subsets/multi_swe_mini_python
```

## Convert Predictions

If an agent emits rows with `instance_id` and `model_patch`, convert them to the official format:

```zsh
cd /Users/chz/bench
python /Users/chz/bench/adapters/mini_swe_agent/bin/convert_multi_swe_predictions.py \
  /path/to/agent_predictions.jsonl \
  /Users/chz/bench/evals/multi_swe_mini/mini_swe_agent/default/predictions.jsonl
```

## Run Evaluator

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/run-multi-swe-mini-eval.sh
```

## Smoke Gold Check

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/run-multi-swe-mini-smoke-gold.sh
```
