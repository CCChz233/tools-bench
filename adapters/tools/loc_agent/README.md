# LocAgent Tool Adapter

LocAgent is wired as a reusable CLI tool for SWE-bench Verified. It predicts files/modules/entities to inspect; it does not produce SWE-bench repair patches by itself.

> **Scope:** **Python only** · **SWE-bench Verified only**. Indexes and adapters target Verified instances; not for Multi-SWE multi-language subsets.

```bash
export BENCH_HOME=/data1/tools-bench
```

Canonical paths:

```text
$BENCH_HOME/tools/loc_agent/source
$BENCH_HOME/adapters/tools/loc_agent
```

## Configure

```bash
cp "$BENCH_HOME/adapters/tools/loc_agent/config/.env.example" \
   "$BENCH_HOME/adapters/tools/loc_agent/config/.env"
```

Edit `.env` if the model endpoint or model name differs from `secrets.env`.

## Prepare Indexes

LocAgent needs graph and BM25 indexes before a run:

```bash
"$BENCH_HOME/adapters/tools/loc_agent/swebench_verified/prepare-indexes.sh" \
  "$BENCH_HOME/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt"
```

Indexes are stored under `$BENCH_HOME/datasets/repos/loc_agent`.

## Run

```bash
"$BENCH_HOME/adapters/tools/loc_agent/swebench_verified/run.sh" \
  "$BENCH_HOME/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt" \
  openai/DeepSeek-V4-Flash
```

Raw trajectories: `experiments/swebench_verified/loc_agent/...`
Normalized outputs: `evals/swebench_verified/loc_agent/.../localization_predictions.jsonl`

## Host CLI

```bash
"$BENCH_HOME/adapters/tools/loc_agent/bin/locagent" locate \
  --instance-id astropy__astropy-13033 \
  --dataset SWE-bench/SWE-bench_Verified \
  --split test \
  --model openai/DeepSeek-V4-Flash \
  --format markdown
```

Cached hints: `experiments/loc_agent_cache/swebench_verified/<model>/<instance_id>`

Use `--format json` for machine-readable output and `--refresh` to recompute an instance.

## Use with mini-SWE-agent

```bash
python "$BENCH_HOME/adapters/mini_swe_agent/bin/benchctl.py" run \
  --profile swebench_verified_tools \
  --toolset loc_agent_available_cli \
  --id-list first_10 \
  --model openai/DeepSeek-V4-Flash
```
