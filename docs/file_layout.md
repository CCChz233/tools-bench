# File Layout

This workspace is organized for running many code agents across many benchmarks.

Set the root once:

```bash
export BENCH_HOME=/data1/tools-bench   # adjust per machine; see docs/README.md
```

```text
$BENCH_HOME/
├── docs/          # Project docs and runbooks
├── datasets/      # Benchmark datasets under benchmarks/ and repo trees under repos/
├── docker/        # Benchmark Docker image manifests, pull logs, and transfer records
├── agents/        # Agent source trees
├── tools/         # Reusable CLI tools exposed to runner agents
├── adapters/      # Agent/tool adapters, harnesses, and registry metadata
├── experiments/   # Raw agent runs: trajectories, logs, raw predictions
└── evals/         # Evaluation inputs, official harness outputs, reports
```

Native mini-SWE-agent runs may write output outside `$BENCH_HOME/experiments/` (e.g. `/data1/experiments/` on this server). Platform `benchctl` runs always use the paths below.

## Important Paths

| Path | Purpose |
|------|---------|
| `$BENCH_HOME/datasets/benchmarks` | Benchmark datasets root |
| `$BENCH_HOME/datasets/repos` | Cached code repositories |
| `$BENCH_HOME/agents/mini_swe_agent/source` | mini-SWE-agent source |
| `$BENCH_HOME/adapters/mini_swe_agent/bin` | Platform CLI (`benchctl`, `run-mini.sh`) |
| `$BENCH_HOME/tools/README.md` | Tool upstream catalog (clone paths, commit pins) |
| `$BENCH_HOME/tools/aider_repomap/source` | Aider upstream (RepoMap lives in aider package) |
| `$BENCH_HOME/tools/repo_graph/source` | RepoGraph upstream |
| `$BENCH_HOME/adapters/tools/repo_graph` | RepoGraph adapter (`available_cli`) |
| `$BENCH_HOME/tools/loc_agent/source` | LocAgent upstream |
| `$BENCH_HOME/adapters/tools/loc_agent` | LocAgent adapter (`available_cli`) |
| `$BENCH_HOME/tools/serena/source` | Serena MCP upstream |
| `$BENCH_HOME/tools/codebase_memory_mcp/source` | Codebase-Memory MCP upstream |
| `$BENCH_HOME/tools/gitnexus/source` | GitNexus upstream |
| `$BENCH_HOME/adapters/registry` | Machine-readable agent/benchmark definitions |
| `$BENCH_HOME/datasets/benchmarks/swebench_verified/full/test.jsonl` | SWE-bench Verified (500 rows) |
| `$BENCH_HOME/datasets/benchmarks/swebench_verified/ids` | SWE-bench ID lists |
| `$BENCH_HOME/datasets/benchmarks/multi_swe_mini/full/train.jsonl` | Multi-SWE mini (400 rows) |
| `$BENCH_HOME/datasets/benchmarks/multi_swe_mini/ids` | Multi-SWE mini ID lists |
| `$BENCH_HOME/datasets/benchmarks/cache/hf` | Hugging Face cache |
| `$BENCH_HOME/docker/manifests` | Docker image lists per benchmark slice |
| `$BENCH_HOME/adapters/mini_swe_agent/config/secrets.env` | API keys and model endpoint |

## Output Patterns

Platform runs (`benchctl`):

```text
$BENCH_HOME/experiments/<bench>/<agent>/<model_slug>/<run_id>/
$BENCH_HOME/evals/<bench>/<agent>/<model_slug>/<run_id>/
```

**Full layout, `RUN_ID` naming, and tier-1 vs internal artifacts:** [experiment_output_layout.md](experiment_output_layout.md)

Tool-assisted platform runs use the same path pattern as above (`tool_mode` / `toolset` are recorded in `experiment.json`, not extra path segments).

Native runs (`mini-extra swebench -o <dir>`):

```text
<dir>/preds.json
<dir>/<instance_id>/<instance_id>.traj.json
<dir>/minisweagent.log
```

## Rules of Thumb

- Put benchmark datasets in `datasets/benchmarks/<bench_id>`.
- Put exported or cached code repositories in `datasets/repos/<bench_id>` or `datasets/repos/<tool_id>`.
- Put agent source in `agents/<agent_id>`.
- Put reusable CLI tool source in `tools/<tool_id>`.
- Put tool adapters in `adapters/tools/<tool_id>`.
- Put run glue in `adapters/<agent_id>/<bench_id>` or `adapters/<agent_id>/bin`.
- Put raw trajectories and logs in `experiments/<bench>/<agent>/<model>/<run_id>` (platform) or any `-o` path (native).
- Put official scoring results in `evals/<bench>/<agent>/<model>/<run_id>`.
