# `/Users/chz/bench` File Layout

This workspace is organized for running many code agents across many benchmarks.

```text
/Users/chz/bench/
├── docs/          # Project docs and runbooks
├── datasets/      # Benchmark datasets under benchmarks/ and repo trees under repos/
├── docker/        # Benchmark Docker image manifests, pull logs, and transfer records
├── agents/        # Agent source trees
├── tools/         # Reusable CLI tools exposed to runner agents
├── adapters/      # Agent/tool adapters, harnesses, and registry metadata
├── experiments/   # Raw agent runs: trajectories, logs, raw predictions
└── evals/         # Evaluation inputs, official harness outputs, reports
```

## Important Paths

- Benchmark datasets root: `/Users/chz/bench/datasets/benchmarks`
- Code repository root: `/Users/chz/bench/datasets/repos`
- mini-SWE-agent source: `/Users/chz/bench/agents/mini_swe_agent/source`
- mini-SWE-agent adapter scripts: `/Users/chz/bench/adapters/mini_swe_agent/bin`
- LocAgent tool source: `/Users/chz/bench/tools/loc_agent/source`
- LocAgent tool adapter scripts: `/Users/chz/bench/adapters/tools/loc_agent`
- RepoGraph tool source: `/Users/chz/bench/tools/repo_graph/source`
- RepoGraph tool adapter scripts: `/Users/chz/bench/adapters/tools/repo_graph`
- Adapter registry: `/Users/chz/bench/adapters/registry`
- SWE-bench Verified dataset: `/Users/chz/bench/datasets/benchmarks/swebench_verified/full/test.jsonl`
- SWE-bench Verified IDs: `/Users/chz/bench/datasets/benchmarks/swebench_verified/ids`
- Multi-SWE mini dataset: `/Users/chz/bench/datasets/benchmarks/multi_swe_mini/full/train.jsonl`
- Multi-SWE mini IDs: `/Users/chz/bench/datasets/benchmarks/multi_swe_mini/ids`
- Hugging Face cache: `/Users/chz/bench/datasets/benchmarks/cache/hf`
- Docker manifests: `/Users/chz/bench/docker/manifests`
- Agent run output pattern: `/Users/chz/bench/experiments/<bench>/<agent>/<model>/<run_id>`
- Tool-assisted run output pattern: `/Users/chz/bench/experiments/<bench>/<agent>/<tool_mode>/<toolset>/<model>/<run_id>`
- Eval output pattern mirrors `experiments/` under `/Users/chz/bench/evals`.

## Rule Of Thumb

- Put benchmark datasets in `datasets/benchmarks/<bench_id>`.
- Put exported or cached code repositories in `datasets/repos/<bench_id>` or `datasets/repos/<tool_id>`.
- Put agent source in `agents/<agent_id>`.
- Put reusable CLI tool source in `tools/<tool_id>`.
- Put tool adapters in `adapters/tools/<tool_id>`.
- Put run glue in `adapters/<agent_id>/<bench_id>` or `adapters/<agent_id>/bin`.
- Put raw trajectories and logs in `experiments/<bench>/<agent>/<model>/<run_id>`.
- Put official scoring results in `evals/<bench>/<agent>/<model>/<run_id>`.
