# Run Profiles

Versioned experiment defaults for `benchctl run`. Secrets (API keys) stay in `config/secrets.env`.

## Profiles

| Profile | Runner | Use case |
|---------|--------|----------|
| `swebench_verified_baseline` | sequential | Default repair baseline, per-instance docker pull |
| `swebench_verified_smoke` | sequential | Same as baseline, `first_10` id list |
| `swebench_verified_tools` | sequential (`--workers N`) | LocAgent / RepoGraph / any registry `available_cli` toolset |
| `swebench_verified_parallel` | parallel | Multi-worker batch on an id list |
| `swebench_verified_full` | parallel | All 500 instances |
| `swebench_verified_slice` | parallel | Slice of full dataset (default `0:5`) |
| `swebench_verified_single` | single | One instance debug (`swebench-single`) |

## Example

```bash
export BENCH_HOME=/data1/tools-bench
cd "$BENCH_HOME"
export BENCH_CONDA_ENV=miniswe
conda activate "$BENCH_CONDA_ENV"
source adapters/mini_swe_agent/config/secrets.env

python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list first_10 \
  --model openai/DeepSeek-V4-Flash \
  --try 1
```

Override limits for one run:

```bash
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list first_50 \
  --step-limit 300
```

Tools profile with parallel instances (any registry `available_cli` toolset):

```bash
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_tools \
  --toolset repo_graph_available_cli \
  --id-list first_50 \
  --workers 4
```

Or via `run-mini.sh`: `WORKERS=4 TOOLS=repo_graph ./adapters/mini_swe_agent/bin/run-mini.sh tools first_50 MODEL`

Aider RepoMap smoke:

```bash
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_tools \
  --toolset aider_repomap_available_cli \
  --id-list smoke_2 \
  --workers 1
```

Each run writes `experiments/<bench>/<agent>/<model_slug>/<run_id>/experiment.json`.
