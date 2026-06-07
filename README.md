# Code Agent Benchmark Workspace

This workspace runs baseline and comparison experiments for code agents across multiple benchmarks.

```text
docs/          documentation
datasets/      benchmark data, ID lists, subsets, and dataset caches
docker/        benchmark Docker manifests and pull/transfer records
agents/        agent source trees
tools/         reusable CLI tools exposed to runner agents
adapters/      agent x benchmark adapters, harnesses, and registry metadata
experiments/   raw trajectories, logs, and generated patches
evals/         official evaluator inputs, outputs, and reports
```

Current agents:

- `mini_swe_agent`: repair baseline for SWE-bench Verified.
- `my_agent`: local placeholder scaffold.

Current tools:

- `loc_agent`: optional localization CLI for mini-SWE-agent in `available_cli` mode.
- `repo_graph`: optional repository search CLI for mini-SWE-agent in `available_cli` mode.

Current benchmarks:

- `swebench_verified`: ready locally.
- `multi_swe_mini`: dataset and harness are present; agent adapters are still partial.

mini-SWE-agent baseline entrypoint:

```zsh
/Users/chz/bench/adapters/mini_swe_agent/bin/run-mini-verified-ids-sequential.sh \
  /Users/chz/bench/datasets/swebench_verified/ids/verified_test_10_ids.txt \
  openai/DeepSeek-V4-Flash
```

mini-SWE-agent with available CLI tools:

```zsh
/Users/chz/bench/adapters/mini_swe_agent/bin/run-mini-verified-ids-with-tools.sh \
  /Users/chz/bench/datasets/swebench_verified/ids/verified_test_10_ids.txt \
  openai/DeepSeek-V4-Flash
```

Select a toolset with `TOOLS`:

```zsh
TOOLS=repo_graph /Users/chz/bench/adapters/mini_swe_agent/bin/run-mini-verified-ids-with-tools.sh \
  /Users/chz/bench/datasets/swebench_verified/ids/verified_test_10_ids.txt \
  openai/DeepSeek-V4-Flash

TOOLS=loc_agent,repo_graph /Users/chz/bench/adapters/mini_swe_agent/bin/run-mini-verified-ids-with-tools.sh \
  /Users/chz/bench/datasets/swebench_verified/ids/verified_test_10_ids.txt \
  openai/DeepSeek-V4-Flash
```

LocAgent tool entrypoints:

```zsh
/Users/chz/bench/adapters/tools/loc_agent/swebench_verified/prepare-indexes.sh \
  /Users/chz/bench/datasets/swebench_verified/ids/verified_test_10_ids.txt

/Users/chz/bench/adapters/tools/loc_agent/bin/locagent locate \
  --instance-id astropy__astropy-13033 \
  --format markdown
```

RepoGraph tool entrypoints:

```zsh
/Users/chz/bench/adapters/tools/repo_graph/bin/repograph search <term> \
  --repo /path/to/repo
```
