# RepoGraph Tool Adapter

RepoGraph is integrated as an optional `available_cli` tool for mini-SWE-agent.

Canonical paths:

```text
/Users/chz/bench/tools/repo_graph/source
/Users/chz/bench/adapters/tools/repo_graph
```

Runtime commands exposed inside SWE-bench containers:

```zsh
repograph search <term>
repograph search <term> --format json
search_repo <term>
```

The cloned upstream repository is kept under `tools/repo_graph/source`. The runtime CLI is intentionally lightweight and uses Python standard-library AST scanning so it works in SWE-bench containers without installing RepoGraph dependencies.

Run mini-SWE-agent with only this tool:

```zsh
TOOLS=repo_graph /Users/chz/bench/adapters/mini_swe_agent/bin/run-mini-verified-ids-with-tools.sh \
  /Users/chz/bench/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt \
  openai/DeepSeek-V4-Flash
```
