# Benchmark Platform

This workspace runs:

```text
agent x benchmark x model x id-list -> experiments -> evals
```

## Core Directories

- `docs`: runbooks and project notes
- `datasets`: benchmark data in `benchmarks/` and repo caches in `repos/`
- `docker`: Docker image manifests, pull logs, and transfer records
- `agents`: agent source trees
- `adapters`: agent x benchmark adapters, harnesses, and registry metadata
- `experiments`: raw run artifacts such as trajectories, logs, and raw predictions
- `evals`: normalized predictions, official harness output, scores, and reports

## Run Identity

Use a run ID that includes agent, benchmark, data slice, model, and attempt:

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
experiments/<bench_id>/<agent_id>/<model_id>/<run_id>
```

Evaluation artifacts:

```text
evals/<bench_id>/<agent_id>/<model_id>/<run_id>
```

## Registry

Machine-readable definitions live under:

```text
adapters/registry
```

List current definitions:

```zsh
/Users/chz/bench/adapters/mini_swe_agent/bin/benchctl.py list-benchmarks
/Users/chz/bench/adapters/mini_swe_agent/bin/benchctl.py list-agents
```

## Current Support

- `mini_swe_agent` supports `swebench_verified` as a repair baseline.
- `loc_agent` supports `swebench_verified` as a localization baseline.
- `my_agent` is a local placeholder scaffold.
- `swebench_verified` is ready locally with 500 test rows.
- `multi_swe_mini` has local data, image manifests, repo-prefetch support, offline transfer support, and evaluator wiring. Repair-agent comparison flows are still being expanded.
