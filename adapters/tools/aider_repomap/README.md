# Aider RepoMap Tool Adapter

Aider RepoMap is integrated as an optional `available_cli` tool for
mini-SWE-agent.

Scope: Python-first SWE-bench Verified smoke and comparison runs.

The adapter precomputes a static repo map on the host before the agent starts.
Inside the SWE-bench container, the agent receives a read-only `repomap` command
on `PATH`.

## Runtime Commands

```bash
repomap show
repomap show --full
repomap show --max-chars 12000
repomap search <term>
repomap search <term> --format json
```

## Upstream

RepoMap lives inside the Aider repository:

```text
tools/aider_repomap/source/aider/repomap.py
```

The generator imports `aider.repomap.RepoMap` from the pinned upstream source.
If Aider or its dependencies are missing, materialization fails instead of
falling back to a different implementation.

## Setup

```bash
git -C "$BENCH_HOME/tools/aider_repomap/source" rev-parse --short HEAD
conda run --no-capture-output -n miniswe \
  python -m pip install -e "$BENCH_HOME/tools/aider_repomap/source"
```

The current pin is `5dc9490`. Aider's pinned dependencies can conflict with
packages already present in `miniswe` (`packaging`, `sympy`,
`huggingface-hub`). Keep this in mind before large runs.

## Run

```bash
python "$BENCH_HOME/adapters/mini_swe_agent/bin/benchctl.py" run \
  --profile swebench_verified_tools \
  --toolset aider_repomap_available_cli \
  --id-list smoke_2 \
  --model openai/DeepSeek-V4-Flash \
  --run-id smoke_aider_repomap_2 \
  --workers 1
```
