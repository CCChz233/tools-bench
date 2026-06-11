# Tool CLI Development Plan

This is the active plan for structure-aware tools exposed to mini-SWE-agent as
optional shell commands.

## Principle

```text
same mini-SWE-agent + same benchmark + same model + same id list
only change the mounted available_cli toolset
```

Tools are hints. The agent must still verify files with normal shell commands
before editing.

## Current Matrix

| Group | Configuration | Toolset | Status |
|---|---|---|---|
| A0 | mini-SWE-agent only | none | local smoke passed |
| A1 | + Aider RepoMap | `aider_repomap_available_cli` | adapter + materializer smoke passed; full smoke waits for model API |
| A2 | + RepoGraph CLI | `repo_graph_available_cli` | local smoke passed |
| A3 | + LocAgent CLI | `loc_agent_available_cli` | adapter exists; re-smoke next |
| A4 | + LocAgent + RepoGraph | `loc_agent_repo_graph_available_cli` | toolset exists; re-smoke next |

Scope:

| Benchmark | A0 | A1-A4 |
|---|---:|---:|
| SWE-bench Verified | yes | yes, Python only |
| Multi-SWE mini | yes | no, until per-language support is validated |

## Directory Contract

```text
tools/<tool_id>/source/        upstream clone, ignored by git
adapters/tools/<tool_id>/      our CLI wrapper and prompt text
adapters/registry/tools/       tool metadata
adapters/registry/toolsets/    runnable tool combinations
adapters/mini_swe_agent/       runner/materializer/config glue
```

Do not commit upstream clones, generated datasets, experiments, evals, or Docker
archives.

## Runtime Contract

Each tool-enabled instance materializes:

```text
experiments/.../<run_id>/
  configs/<instance_id>.tools.yaml
  datasets/<instance_id>/test.jsonl
  tool_runtime/<instance_id>/
    bin/<command>
    <tool_id>/...
  tool_manifests/<instance_id>.json
  tool_outputs/<tool_id>/<instance_id>/
```

The container sees:

```text
/bench_tools/bin on PATH
/bench_tools mounted read-only
```

Tool-specific env:

```text
AIDER_REPOMAP_DIR=/bench_tools/aider_repomap
REPOGRAPH_REPO=/testbed
LOCAGENT_HINT_JSON=/bench_tools/loc_agent/result.json
```

## Implemented Tools

### Aider RepoMap

Files:

```text
adapters/tools/aider_repomap/
adapters/registry/tools/aider_repomap.json
adapters/registry/toolsets/aider_repomap_available_cli.json
```

Commands:

```bash
repomap show
repomap show --full
repomap search <term>
repomap search <term> --format json
```

Behavior:

- Host extracts `/testbed` from the SWE-bench Docker image.
- Host calls Aider `aider.repomap.RepoMap.get_repo_map()`.
- Runtime only mounts `map.md`, `map_meta.json`, and the read-only CLI.
- No fallback AST implementation; missing Aider fails closed.

### RepoGraph

Files:

```text
adapters/tools/repo_graph/
adapters/registry/tools/repo_graph.json
adapters/registry/toolsets/repo_graph_available_cli.json
```

Commands:

```bash
repograph search <term>
repograph search <term> --format json
search_repo <term>
```

### LocAgent

Files:

```text
adapters/tools/loc_agent/
adapters/registry/tools/loc_agent.json
adapters/registry/toolsets/loc_agent_available_cli.json
```

Commands:

```bash
locagent locate --format markdown
locagent locate --format json
```

## Server Smoke Order

Use `smoke_2` first:

```bash
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list smoke_2 \
  --model openai/DeepSeek-V4-Flash \
  --run-id server_smoke_baseline_2 \
  --workers 1

python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_tools \
  --toolset aider_repomap_available_cli \
  --id-list smoke_2 \
  --model openai/DeepSeek-V4-Flash \
  --run-id server_smoke_aider_repomap_2 \
  --workers 1

python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_tools \
  --toolset repo_graph_available_cli \
  --id-list smoke_2 \
  --model openai/DeepSeek-V4-Flash \
  --run-id server_smoke_repograph_2 \
  --workers 1
```

Full server setup is in [github_server_runbook.md](github_server_runbook.md).

## Next Work

1. Run A0/A1/A2 smoke on the server once the model API is reachable.
2. Re-smoke LocAgent and combined LocAgent+RepoGraph.
3. Run a fixed 50-instance SWE-bench Verified slice for A0-A4.
4. Only after Verified is stable, evaluate extension tools: Serena,
   Codebase-Memory MCP, GitNexus.
