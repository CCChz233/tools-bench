# LocAgent Tool Adapter

LocAgent is wired as a reusable CLI tool for SWE-bench Verified. It predicts files/modules/entities to inspect; it does not produce SWE-bench repair patches by itself.

Canonical paths:

```text
/Users/chz/bench/tools/loc_agent/source
/Users/chz/bench/adapters/tools/loc_agent
```

## Configure

```zsh
cp /Users/chz/bench/adapters/tools/loc_agent/config/.env.example /Users/chz/bench/adapters/tools/loc_agent/config/.env
```

Edit `/Users/chz/bench/adapters/tools/loc_agent/config/.env` if the model endpoint or model name is different.

## Prepare Indexes

LocAgent needs graph and BM25 indexes before a run:

```zsh
/Users/chz/bench/adapters/tools/loc_agent/swebench_verified/prepare-indexes.sh \
  /Users/chz/bench/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt
```

Indexes are stored under `/Users/chz/bench/datasets/repos/loc_agent`.

## Run

```zsh
/Users/chz/bench/adapters/tools/loc_agent/swebench_verified/run.sh \
  /Users/chz/bench/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt \
  openai/DeepSeek-V4-Flash
```

Raw trajectories go to `/Users/chz/bench/experiments/swebench_verified/loc_agent/...`.
Normalized localization outputs go to `/Users/chz/bench/evals/swebench_verified/loc_agent/.../localization_predictions.jsonl`.

## Host CLI

The host CLI computes or reads one sanitized localization hint:

```zsh
/Users/chz/bench/adapters/tools/loc_agent/bin/locagent locate \
  --instance-id astropy__astropy-13033 \
  --dataset SWE-bench/SWE-bench_Verified \
  --split test \
  --model openai/DeepSeek-V4-Flash \
  --format markdown
```

Cached hints are stored under:

```text
/Users/chz/bench/experiments/loc_agent_cache/swebench_verified/<model>/<instance_id>
```

Use `--format json` for machine-readable output and `--refresh` to recompute an instance.
