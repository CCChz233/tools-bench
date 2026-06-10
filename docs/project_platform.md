# Benchmark Platform

This workspace runs:

```text
agent × benchmark × model × id-list → experiments → evals
```

Set the workspace root:

```bash
export BENCH_HOME=/data1/tools-bench
cd "$BENCH_HOME"
```

## Core Directories

| Directory | Purpose |
|-----------|---------|
| `docs` | Runbooks and project notes |
| `datasets` | Benchmark data in `benchmarks/` and repo caches in `repos/` |
| `docker` | Docker image manifests, pull logs, and transfer records |
| `agents` | Agent source trees |
| `adapters` | Agent × benchmark adapters, harnesses, and registry metadata |
| `experiments` | Raw run artifacts: trajectories, logs, raw predictions |
| `evals` | Normalized predictions, official harness output, scores, and reports |

## Two Run Modes

### Native mini-SWE-agent

Direct CLI, no platform metadata. See [native_mini_swe_agent.md](native_mini_swe_agent.md).

```bash
mini-extra swebench --subset verified --split test --slice 0:10 -o /path/to/output -m MODEL
```

### Platform (`benchctl`)

Tracked experiments with profiles, registry, and eval normalization. See [swebench_runbook.md](swebench_runbook.md).

```bash
python "$BENCH_HOME/adapters/mini_swe_agent/bin/benchctl.py" run \
  --profile swebench_verified_baseline \
  --id-list first_10 \
  --model openai/DeepSeek-V4-Flash \
  --try 1
```

## Run Identity

Platform run IDs include agent, benchmark, data slice, model, and attempt:

```text
<agent>__<bench>__<ids-or-slice>__model-<model>__try<n>
```

Example:

```text
mini_swe_agent__swebench_verified__ids-verified_test_50_ids__model-openai_DeepSeek-V4-Flash__try1
```

## Output Layout

Raw run artifacts:

```text
experiments/<bench_id>/<agent_id>/<model_id>/<run_id>/
```

Evaluation artifacts:

```text
evals/<bench_id>/<agent_id>/<model_id>/<run_id>/
```

Each platform run writes `experiment.json` in the run directory.

## Registry

Machine-readable definitions live under `adapters/registry/`.

List current definitions:

```bash
python "$BENCH_HOME/adapters/mini_swe_agent/bin/benchctl.py" list-benchmarks
python "$BENCH_HOME/adapters/mini_swe_agent/bin/benchctl.py" list-agents
python "$BENCH_HOME/adapters/mini_swe_agent/bin/benchctl.py" list-profiles
```

## Current Support

| Component | Status |
|-----------|--------|
| `mini_swe_agent` | Repair baseline for `swebench_verified` |
| `loc_agent` | Localization baseline for `swebench_verified` |
| `my_agent` | Local placeholder scaffold |
| `swebench_verified` | 500 test rows, ready locally |
| `multi_swe_mini` | 400 rows; offline prep and evaluator wired; repair comparison flows still expanding |
