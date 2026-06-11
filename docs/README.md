# Documentation

Start here after cloning the repo.

## Setup

```bash
export BENCH_HOME=/data1/tools-bench
export BENCH_CONDA_ENV=miniswe
cd "$BENCH_HOME"
conda activate "$BENCH_CONDA_ENV"
source adapters/mini_swe_agent/config/secrets.env
```

## Main Docs

| Doc | Use |
|---|---|
| [github_server_runbook.md](github_server_runbook.md) | Fresh GitHub clone on a server: data, Docker, Aider, smoke runs |
| [swebench_runbook.md](swebench_runbook.md) | SWE-bench Verified commands for A0/A1/A2/A3 |
| [multi_swe_bench_runbook.md](multi_swe_bench_runbook.md) | Multi-SWE mini prep and baseline runs |
| [tool_cli_development_plan.md](tool_cli_development_plan.md) | Current tool integration plan and status |
| [paper_baseline_comparison.md](paper_baseline_comparison.md) | Experiment matrix and paper-facing baseline story |
| [platform_reference.md](platform_reference.md) | Directory layout, registry, output structure |

## Current Experiment Groups

| Group | Configuration | Status |
|---|---|---|
| A0 | mini-SWE-agent only | smoke passed locally |
| A1 | mini-SWE-agent + Aider RepoMap | adapter/materializer passed; full smoke needs live model API |
| A2 | mini-SWE-agent + RepoGraph CLI | smoke passed locally |
| A3 | mini-SWE-agent + LocAgent CLI | adapter exists; re-smoke next |
| A4 | mini-SWE-agent + LocAgent + RepoGraph | toolset exists; re-smoke next |

Use `smoke_2` for quick server checks before larger runs.
