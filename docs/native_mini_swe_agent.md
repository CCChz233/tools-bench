# Native mini-SWE-agent

Run mini-SWE-agent directly via its built-in CLI (`mini-extra swebench`), without the `benchctl` platform wrapper.

Use this path for smoke tests, debugging, and quick validation. For tracked experiments with normalized eval outputs, use [swebench_runbook.md](swebench_runbook.md) instead.

## Prerequisites

```bash
export BENCH_HOME=/data1/tools-bench
cd "$BENCH_HOME"
conda activate repomem
source adapters/mini_swe_agent/config/secrets.env

export HF_HOME="$BENCH_HOME/datasets/benchmarks/cache/hf"
export HF_DATASETS_CACHE="$HF_HOME/datasets"
```

Verify:

```bash
mini-extra swebench --help          # CLI available
curl -s "$OPENAI_API_BASE/models"   # model endpoint reachable
docker images | grep swebench       # SWE-bench images present
```

Current server defaults (in `secrets.env`):

- API: `http://118.196.65.175:8008/v1`
- Model: `openai/DeepSeek-V4-Flash`

## Batch Run (SWE-bench Verified)

Smoke 10 with local dataset:

```bash
mini-extra swebench \
  --subset "$BENCH_HOME/datasets/benchmarks/swebench_verified/full" \
  --split test \
  --slice 0:10 \
  -o /data1/experiments/my_run \
  -m openai/DeepSeek-V4-Flash \
  -w 1
```

Run 50:

```bash
mini-extra swebench \
  --subset "$BENCH_HOME/datasets/benchmarks/swebench_verified/full" \
  --split test \
  --slice 0:50 \
  -o /data1/experiments/run_50 \
  -m openai/DeepSeek-V4-Flash \
  -w 2
```

Use Hugging Face online dataset instead of local files:

```bash
mini-extra swebench \
  --subset verified \
  --split test \
  --slice 0:10 \
  -o /data1/experiments/my_run \
  -m openai/DeepSeek-V4-Flash
```

Filter by instance ID regex:

```bash
mini-extra swebench \
  --subset "$BENCH_HOME/datasets/benchmarks/swebench_verified/full" \
  --split test \
  --filter 'astropy__.*' \
  -o /data1/experiments/astropy_only \
  -m openai/DeepSeek-V4-Flash
```

Re-run instances that already have output:

```bash
mini-extra swebench \
  --subset "$BENCH_HOME/datasets/benchmarks/swebench_verified/full" \
  --split test \
  --slice 0:10 \
  -o /data1/experiments/my_run \
  -m openai/DeepSeek-V4-Flash \
  --redo-existing
```

## Single Instance (Debug)

```bash
mini-extra swebench-single \
  --subset "$BENCH_HOME/datasets/benchmarks/swebench_verified/full" \
  --split test \
  -i astropy__astropy-12907 \
  -m openai/DeepSeek-V4-Flash
```

Add `--exit-immediately` to skip the confirmation prompt at exit.

## Output Layout

Native runs write directly to the `-o` directory:

```text
<output_dir>/
├── minisweagent.log
├── preds.json                          # {instance_id: {model_patch, ...}}
├── exit_statuses_<timestamp>.yaml
└── <instance_id>/
    └── <instance_id>.traj.json
```

`preds.json` keys are instance IDs; each value has `model_name_or_path`, `instance_id`, and `model_patch`.

Exit statuses in `exit_statuses_*.yaml`:

| Status | Meaning |
|--------|---------|
| `Submitted` | Agent produced a patch |
| `LimitsExceeded` | Hit step or cost limit |
| `TimeExceeded` | Hit wall-time limit |

`Submitted` does not mean the issue is fixed. Official pass/fail requires the SWE-bench harness.

## Verified Run on This Server

On 2026-06-09, a native smoke run completed successfully:

```text
Output:  /data1/experiments/native_test/
Result:  10/10 Submitted (astropy instances, slice 0:10)
Model:   openai/DeepSeek-V4-Flash
```

## Native vs `benchctl`

| | Native | `benchctl` |
|---|---|---|
| Command | `mini-extra swebench` | `benchctl.py run --profile ...` |
| Output dir | Any `-o` path | `$BENCH_HOME/experiments/<bench>/<agent>/<model>/<run_id>/` |
| Experiment spec | None | `experiment.json` with full metadata |
| Eval normalization | Manual | `evals/<bench>/.../predictions.jsonl` |
| LocAgent / RepoGraph | Not available (Python / Verified tools) | `--toolset` profiles (Verified only) |
| Run ID convention | None | `<agent>__<bench>__ids-...__model-...__tryN` |

To convert a native `preds.json` into SWE-bench eval format, use `analyze_swebench_verified_run.py` or write predictions manually as JSONL with fields `instance_id`, `model_name_or_path`, `model_patch`.

## Common Issues

**Model API unreachable**

```bash
curl -s "$OPENAI_API_BASE/models"
```

Check `secrets.env` and that the vLLM server is running.

**Docker image missing**

mini-SWE-agent pulls images on demand. For offline servers, pre-load images from manifests under `docker/manifests/`. See [server_migration.md](server_migration.md).

**Re-run skips all instances**

Existing `preds.json` causes instances to be skipped. Use `--redo-existing` or a fresh `-o` directory.

**Wrong model name**

`-m` must match the model ID returned by the API. For local vLLM, this is typically `openai/<served-model-name>`.
