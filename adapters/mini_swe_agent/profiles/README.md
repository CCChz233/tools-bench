# Run Profiles

Versioned experiment defaults for `benchctl run`. Secrets (API keys) stay in `config/secrets.env`.

## Profiles

| Profile | Runner | Use case |
|---------|--------|----------|
| `swebench_verified_baseline` | sequential | Default repair baseline, per-instance docker pull |
| `swebench_verified_smoke` | sequential | Same as baseline, `first_10` id list |
| `swebench_verified_tools` | sequential | LocAgent / RepoGraph via registry toolsets |
| `swebench_verified_parallel` | parallel | Multi-worker batch on an id list |
| `swebench_verified_full` | parallel | All 500 instances |
| `swebench_verified_slice` | parallel | Slice of full dataset (default `0:5`) |
| `swebench_verified_single` | single | One instance debug (`swebench-single`) |

## Example

```zsh
conda activate repomem
cd /Users/chz/bench

python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list first_10 \
  --model openai/DeepSeek-V4-Flash \
  --try 1
```

Override limits for one run:

```zsh
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list first_50 \
  --step-limit 300
```

Each run writes `experiments/<bench>/<agent>/<model_slug>/<run_id>/experiment.json`.
