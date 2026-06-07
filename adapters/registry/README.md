# Registry

This directory makes the project usable as a multi-agent, multi-benchmark experiment platform.

## Benchmarks

- `benchmarks/swebench_verified.json`
- `benchmarks/multi_swe_mini.json`

## Agents

- `agents/mini_swe_agent.json`
- `agents/my_agent.json`

## Tools

- `tools/loc_agent.json`
- `tools/repo_graph.json`

## Toolsets

- `toolsets/loc_agent_available_cli.json`
- `toolsets/repo_graph_available_cli.json`
- `toolsets/loc_agent_repo_graph_available_cli.json`

The current mini-SWE tool integration mode is `available_cli`: the runtime container receives optional CLI commands on `PATH`, and the problem statement only tells the model that those commands are available.

## Experiment Specs

Runtime experiment specs are created under:

```text
$BENCH_HOME/experiments/active/<run_id>/experiment.json
```

Create specs with:

```zsh
$BENCH_HOME/adapters/mini_swe_agent/bin/benchctl.py create \
  --agent my_agent \
  --benchmark multi_swe_mini \
  --id-list python \
  --model openai/DeepSeek-V4-Flash
```
