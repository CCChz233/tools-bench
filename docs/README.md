# Documentation Index

## Set Up `$BENCH_HOME`

All docs use `$BENCH_HOME` as the workspace root. Set it once per shell:

```bash
export BENCH_HOME=/data1/tools-bench   # this GPU server
cd "$BENCH_HOME"
conda activate repomem
```

Known deployments:

| Machine | `BENCH_HOME` | Notes |
|---------|--------------|-------|
| Dev laptop | `/Users/chz/bench` | Original development path |
| GPU server (this) | `/data1/tools-bench` | Primary benchmark server |
| Offline server | `/data/bench` | Legacy path after rsync migration |

Optional Hugging Face cache (recommended on servers):

```bash
export HF_HOME="$BENCH_HOME/datasets/benchmarks/cache/hf"
export HF_DATASETS_CACHE="$HF_HOME/datasets"
export HUGGINGFACE_HUB_CACHE="$HF_HOME/hub"
```

Model API credentials load from:

```bash
source "$BENCH_HOME/adapters/mini_swe_agent/config/secrets.env"
```

Copy `adapters/mini_swe_agent/config/secrets.env.example` to `secrets.env` on a new machine.

## Research & Experiments

| Doc | When to use |
|-----|-------------|
| [experiment_purpose.md](experiment_purpose.md) | **Why we run these experiments** — goals, CLI-plugin design, success criteria |
| [paper_baseline_comparison.md](paper_baseline_comparison.md) | Tool priority roadmap, **language / benchmark matrix**, ablation groups (A0–A4, E1–E3) |
| [../tools/README.md](../tools/README.md) | Cloned tool upstream repos under `tools/*/source/` |

## Run Guides

| Doc | When to use |
|-----|-------------|
| [native_mini_swe_agent.md](native_mini_swe_agent.md) | Direct `mini-extra swebench` — smoke tests, debugging |
| [swebench_runbook.md](swebench_runbook.md) | Platform `benchctl` runs on SWE-bench Verified |
| [multi_swe_bench_runbook.md](multi_swe_bench_runbook.md) | Multi-SWE mini dataset prep and evaluation |
| [server_migration.md](server_migration.md) | Sync repo, datasets, and Docker images to a server |
| [offline_server_runbook.md](offline_server_runbook.md) | Server with no Docker/GitHub/HF access |

## Reference

| Doc | Contents |
|-----|----------|
| [file_layout.md](file_layout.md) | Directory tree and path conventions |
| [experiment_output_layout.md](experiment_output_layout.md) | **Run output layout**, `RUN_ID` naming, experiments vs evals |
| [project_platform.md](project_platform.md) | Run identity, output layout, registry |
| [../adapters/registry/README.md](../adapters/registry/README.md) | Machine-readable agent/benchmark definitions |
| [../adapters/mini_swe_agent/profiles/README.md](../adapters/mini_swe_agent/profiles/README.md) | `benchctl` run profiles |
| [../evals/reports/platform_status.md](../evals/reports/platform_status.md) | Current platform status snapshot |

## Two Ways to Run mini-SWE-agent

| | Native `mini-extra swebench` | Platform `benchctl run` |
|---|---|---|
| Entry | `mini-extra swebench` | `benchctl.py run --profile ...` |
| Output | Any path via `-o` | `$BENCH_HOME/experiments/...` + `evals/...` |
| Config | `-c swebench.yaml` + CLI flags | Profile YAML + registry |
| Tools | Not integrated | LocAgent / RepoGraph via toolsets; four more upstreams cloned, adapters pending |
| Best for | Quick validation, debugging | Tracked experiments, model comparison |
