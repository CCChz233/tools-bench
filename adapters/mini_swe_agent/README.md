# mini-SWE-agent Adapter

This adapter runs `agents/mini_swe_agent/source` against supported benchmarks.

## Layout

- Scripts: `/Users/chz/bench/adapters/mini_swe_agent/bin`
- Config: `/Users/chz/bench/adapters/mini_swe_agent/config`
- SWE-bench adapter: `/Users/chz/bench/adapters/mini_swe_agent/swebench_verified`
- Multi-SWE adapter: `/Users/chz/bench/adapters/mini_swe_agent/multi_swe_mini`

## SWE-bench Verified Baseline

```zsh
cd /Users/chz/bench
RUN_ID=baseline_deepseek_verified_10 \
/Users/chz/bench/adapters/mini_swe_agent/bin/run-mini-verified-ids-sequential.sh \
  /Users/chz/bench/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt \
  openai/DeepSeek-V4-Flash
```

Raw trajectories land under:

```text
/Users/chz/bench/experiments/swebench_verified/mini_swe_agent/<model>/<run_id>
```

Analyze a run:

```zsh
python /Users/chz/bench/adapters/mini_swe_agent/bin/analyze_swebench_verified_run.py \
  /Users/chz/bench/experiments/swebench_verified/mini_swe_agent/<model>/<run_id>
```

Analysis output lands under:

```text
/Users/chz/bench/evals/swebench_verified/mini_swe_agent/<model>/<run_id>
```

## SWE-bench Verified with Available CLI Tools

This adapter precomputes tool outputs on the host, mounts read-only CLI shims into each SWE-bench container, and tells mini-SWE-agent that the CLIs are available. The only supported mode is `available_cli`: mini-SWE-agent may call the tools, but it is not forced to.

```zsh
/Users/chz/bench/adapters/mini_swe_agent/bin/run-mini-verified-ids-with-tools.sh \
  /Users/chz/bench/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt \
  openai/DeepSeek-V4-Flash
```

Default `TOOLS=loc_agent`. Use `TOOLS=repo_graph` to expose only RepoGraph, or `TOOLS=loc_agent,repo_graph` to expose both tools. Set `LOCAGENT_REFRESH=1` to force LocAgent to recompute cached hints before launching mini-SWE-agent.

Inside the SWE-bench container, RepoGraph exposes:

```zsh
repograph search <term>
search_repo <term>
```

Outputs land under:

```text
/Users/chz/bench/experiments/swebench_verified/mini_swe_agent/available_cli/<toolset>/<model>/<run_id>
/Users/chz/bench/evals/swebench_verified/mini_swe_agent/available_cli/<toolset>/<model>/<run_id>
```

## Multi-SWE Mini Offline Preparation

Prepare the dataset, repo cache, image manifests, and offline evaluator config:

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/prepare-multi-swe-mini-offline.sh
```

This writes:

- dataset under `/Users/chz/bench/datasets/benchmarks/multi_swe_mini`
- repo cache under `/Users/chz/bench/datasets/repos/cache/repos/multi-swe`
- image manifests under `/Users/chz/bench/docker/manifests`
- eval config under `/Users/chz/bench/evals/multi_swe_mini/mini_swe_agent/default/config.json`

For server transfer and offline execution, use:

- [server migration runbook](/Users/chz/bench/docs/server_migration.md)
- [offline server runbook](/Users/chz/bench/docs/offline_server_runbook.md)
