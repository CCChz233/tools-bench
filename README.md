# Code Agent Benchmark Workspace

This workspace runs baseline and comparison experiments for code agents across multiple benchmarks.

```text
docs/          documentation
datasets/      benchmark datasets in benchmarks/ and code repos in repos/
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
- `multi_swe_mini`: dataset, repo prefetch, offline prep, and evaluator wiring are present; end-to-end repair-agent experiments are still being expanded.

Docs:

- [Workspace layout](/Users/chz/bench/docs/file_layout.md)
- [Platform overview](/Users/chz/bench/docs/project_platform.md)
- [SWE-bench Verified runbook](/Users/chz/bench/docs/swebench_runbook.md)
- [Multi-SWE mini runbook](/Users/chz/bench/docs/multi_swe_bench_runbook.md)
- [Server and offline runbook](/Users/chz/bench/docs/server_migration.md)

mini-SWE-agent canonical entrypoint (`benchctl`):

```zsh
cd /Users/chz/bench
conda activate repomem

python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list first_10 \
  --model openai/DeepSeek-V4-Flash \
  --try 1
```

mini-SWE-agent with available CLI tools:

```zsh
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_tools \
  --toolset loc_agent_available_cli \
  --id-list first_10 \
  --model openai/DeepSeek-V4-Flash
```

Shortcut wrapper:

```zsh
./adapters/mini_swe_agent/bin/run-mini.sh baseline first_10 openai/DeepSeek-V4-Flash
TOOLS=repo_graph ./adapters/mini_swe_agent/bin/run-mini.sh tools first_10 openai/DeepSeek-V4-Flash
```

LocAgent tool entrypoints:

```zsh
/Users/chz/bench/adapters/tools/loc_agent/swebench_verified/prepare-indexes.sh \
  /Users/chz/bench/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt

/Users/chz/bench/adapters/tools/loc_agent/bin/locagent locate \
  --instance-id astropy__astropy-13033 \
  --format markdown
```

RepoGraph tool entrypoints:

```zsh
/Users/chz/bench/adapters/tools/repo_graph/bin/repograph search <term> \
  --repo /path/to/repo
```

Multi-SWE mini offline preparation:

```zsh
/Users/chz/bench/adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh
```

SWE-bench Verified export as one Docker archive:

```zsh
FORCE_OVERWRITE=1 /Users/chz/bench/adapters/mini_swe_agent/bin/docker/save-docker-images-from-list.sh \
  /Users/chz/bench/docker/manifests/swebench_verified__verified_test_50_ids.images.txt
```
