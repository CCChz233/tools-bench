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

Secrets (API keys, endpoints) load from:

```text
/Users/chz/bench/adapters/mini_swe_agent/config/secrets.env
```

Legacy `config/.env` is still supported. Run limits and defaults live in `adapters/mini_swe_agent/profiles/`.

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
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list first_10 \
  --model openai/DeepSeek-V4-Flash \
  --try 1
```

Baseline 50:

```zsh
cd /Users/chz/bench
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list first_50 \
  --model openai/DeepSeek-V4-Flash \
  --try 1
```

All 500:

```zsh
cd /Users/chz/bench
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_full \
  --workers 1 \
  --model openai/DeepSeek-V4-Flash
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
/Users/chz/bench/adapters/mini_swe_agent/bin/docker/relay-docker-images-to-server.sh \
  user@server \
  /Users/chz/bench/docker/manifests/swebench_verified__verified_test_10_ids.images.txt
```

If you prefer a single archive that can be copied and loaded later:

```zsh
cd /Users/chz/bench
FORCE_OVERWRITE=1 /Users/chz/bench/adapters/mini_swe_agent/bin/docker/save-docker-images-from-list.sh \
  /Users/chz/bench/docker/manifests/swebench_verified__verified_test_50_ids.images.txt
```

This produces:

- `/Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.docker-save.tar.gz`
- `/Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.docker-save.metadata.json`
- `/Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.resolved-images.txt`

Load it on the target machine:

```zsh
gzip -dc /data1/docker/swebench_verified__verified_test_50_ids.docker-save.tar.gz | docker load
```

Current verified-50 archive SHA256:

```text
38e5925ac8bd29679a0fcb7cc38af7b26fda055cf11e562cf19425c69db9b56e
```

SWE-bench Verified itself does not require a local repo cache unless you are using a host-side tool such as LocAgent.
