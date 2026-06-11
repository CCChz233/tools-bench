# Platform Reference

This repo is organized around one comparison rule:

```text
same benchmark + same model + same mini-SWE-agent backbone
only change the optional CLI toolset mounted into the container
```

## Core Layout

```text
adapters/      runner glue, registry metadata, harness adapters
agents/        agent source trees
tools/         upstream tool clones under tools/<id>/source
datasets/      benchmark data and id lists
docker/        image manifests and transfer metadata
experiments/   raw trajectories, logs, generated datasets, tool runtime files
evals/         normalized predictions and evaluator reports
docs/          runbooks and project notes
```

`tools/*/source/`, `datasets/**/full/`, `experiments/`, and `evals/` are local
state and are intentionally not committed.

## Run Modes

| Mode | Entry | Use |
|---|---|---|
| Platform | `python adapters/mini_swe_agent/bin/benchctl.py run ...` | Tracked experiments, toolsets, normalized output |
| Native | `mini-extra swebench ...` | Quick debugging without registry/tool integration |

For this project, prefer the platform runner unless you are debugging
mini-SWE-agent itself.

## Output Layout

Platform runs write:

```text
experiments/<benchmark>/<agent>/<model_slug>/<run_id>/
  experiment.json
  preds.json
  <instance_id>/<instance_id>.traj.json
  per-instance-logs/<instance_id>.console.log
  datasets/<instance_id>/test.jsonl
  configs/<instance_id>.tools.yaml
  tool_runtime/<instance_id>/
  tool_manifests/<instance_id>.json
  tool_outputs/<tool_id>/<instance_id>/

evals/<benchmark>/<agent>/<model_slug>/<run_id>/
```

For a normal check, read these first:

```text
experiment.json
preds.json
per-instance-logs/
tool_manifests/
```

## Registry

Machine-readable metadata lives under:

```text
adapters/registry/benchmarks/
adapters/registry/agents/
adapters/registry/tools/
adapters/registry/toolsets/
```

Important toolsets today:

| Toolset | Meaning |
|---|---|
| `aider_repomap_available_cli` | mini-SWE-agent + static Aider RepoMap |
| `repo_graph_available_cli` | mini-SWE-agent + RepoGraph CLI |
| `loc_agent_available_cli` | mini-SWE-agent + LocAgent CLI |
| `loc_agent_repo_graph_available_cli` | combined LocAgent + RepoGraph |

## Run IDs

Use explicit `--run-id` for paper/comparison runs:

```text
server_smoke_baseline_2
server_smoke_aider_repomap_2
server_smoke_repograph_2
```

Keep one id list across all ablations. For current smoke tests that is:

```text
datasets/benchmarks/swebench_verified/ids/verified_smoke_2_ids.txt
```

## Quick Commands

List profiles:

```bash
python adapters/mini_swe_agent/bin/benchctl.py list-profiles
```

Summarize a run:

```bash
python adapters/mini_swe_agent/bin/benchctl.py summarize <run_id>
```

Find tool usage in trajectories:

```bash
rg '"repomap (show|search)|repograph |locagent ' experiments/
```
