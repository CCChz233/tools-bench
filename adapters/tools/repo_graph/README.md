# RepoGraph Tool Adapter

RepoGraph is integrated as an optional `available_cli` tool for mini-SWE-agent.

> **Scope:** **Python only** · **SWE-bench Verified only** (`supported_benchmarks: swebench_verified`).  
> The runtime CLI scans `*.py` under `REPOGRAPH_REPO` (default `/testbed`). Not for Multi-SWE (C/Go/…).

```bash
export BENCH_HOME=/data1/tools-bench
```

Canonical paths:

```text
$BENCH_HOME/tools/repo_graph/source
$BENCH_HOME/adapters/tools/repo_graph
```

Runtime commands exposed inside SWE-bench containers:

```bash
repograph search <term>
repograph search <term> --format json
search_repo <term>
```

The cloned upstream repository is kept under `tools/repo_graph/source`. The runtime CLI uses Python standard-library AST scanning so it works in SWE-bench containers without installing RepoGraph dependencies.

## Run with mini-SWE-agent

```bash
TOOLS=repo_graph "$BENCH_HOME/adapters/mini_swe_agent/bin/run-mini.sh" \
  tools first_10 openai/DeepSeek-V4-Flash
```

Or via `benchctl`:

```bash
python "$BENCH_HOME/adapters/mini_swe_agent/bin/benchctl.py" run \
  --profile swebench_verified_tools \
  --toolset repo_graph_available_cli \
  --id-list first_10 \
  --model openai/DeepSeek-V4-Flash
```
