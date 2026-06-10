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

## Quick Start

Set the workspace root once per shell:

```bash
export BENCH_HOME=/data1/tools-bench   # this server; see docs/README.md for other machines
cd "$BENCH_HOME"
conda activate repomem
source adapters/mini_swe_agent/config/secrets.env
```

### Option A: Native mini-SWE-agent (direct CLI)

Use this for quick smoke tests and debugging. Output goes to any directory you choose with `-o`.

```bash
mini-extra swebench \
  --subset "$BENCH_HOME/datasets/benchmarks/swebench_verified/full" \
  --split test \
  --slice 0:10 \
  -o /data1/experiments/my_run \
  -m openai/DeepSeek-V4-Flash \
  -w 1
```

See [docs/native_mini_swe_agent.md](docs/native_mini_swe_agent.md).

### Option B: Platform runner (`benchctl`)

Use this for tracked experiments with registry metadata, profiles, and normalized eval outputs.

```bash
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list first_10 \
  --model openai/DeepSeek-V4-Flash \
  --try 1
```

Shortcut wrapper:

```bash
./adapters/mini_swe_agent/bin/run-mini.sh baseline first_10 openai/DeepSeek-V4-Flash
```

See [docs/swebench_runbook.md](docs/swebench_runbook.md).

## Current Components

**Agents**

- `mini_swe_agent`: repair baseline for SWE-bench Verified.
- `my_agent`: local placeholder scaffold.

**Tools** (upstream under `tools/<id>/source/`; see [tools/README.md](tools/README.md))

| Tool | Languages (today) | Benchmarks | Adapter |
|------|-----------------|------------|---------|
| `aider_repomap` | Python (planned) | Verified (planned) | upstream only |
| `repo_graph` | **Python only** | **Verified only** | ✅ |
| `loc_agent` | **Python only** | **Verified only** | ✅ |
| `serena` | multi (TBD) | TBD | upstream only |
| `codebase_memory_mcp` | multi (TBD) | TBD | upstream only |
| `gitnexus` | multi (TBD) | TBD | upstream only |

**Multi-SWE mini:** agent baseline only — structure tools are **not** supported. See [docs/paper_baseline_comparison.md](docs/paper_baseline_comparison.md#语言与-benchmark-支持必读).

**Benchmarks**

- `swebench_verified`: ready locally (500 test rows).
- `multi_swe_mini`: dataset, repo prefetch, offline prep, and evaluator wiring are present; end-to-end repair-agent experiments are still being expanded.

## Documentation

| Doc | Purpose |
|-----|---------|
| [docs/README.md](docs/README.md) | Doc index and `$BENCH_HOME` setup |
| [docs/file_layout.md](docs/file_layout.md) | Directory layout and important paths |
| [docs/project_platform.md](docs/project_platform.md) | Platform model: agent × benchmark × model |
| [docs/native_mini_swe_agent.md](docs/native_mini_swe_agent.md) | Native `mini-extra swebench` usage |
| [docs/swebench_runbook.md](docs/swebench_runbook.md) | SWE-bench Verified via `benchctl` |
| [docs/multi_swe_bench_runbook.md](docs/multi_swe_bench_runbook.md) | Multi-SWE mini prep and eval |
| [docs/server_migration.md](docs/server_migration.md) | Move assets to a remote server |
| [docs/offline_server_runbook.md](docs/offline_server_runbook.md) | Fully offline server workflow |

## Tool Entrypoints

LocAgent:

```bash
"$BENCH_HOME/adapters/tools/loc_agent/swebench_verified/prepare-indexes.sh" \
  "$BENCH_HOME/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt"

"$BENCH_HOME/adapters/tools/loc_agent/bin/locagent" locate \
  --instance-id astropy__astropy-13033 \
  --format markdown
```

RepoGraph (via mini-SWE-agent tools profile):

```bash
TOOLS=repo_graph ./adapters/mini_swe_agent/bin/run-mini.sh tools first_10 openai/DeepSeek-V4-Flash
```

Multi-SWE mini offline preparation:

```bash
./adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh
```

SWE-bench Verified Docker export:

```bash
FORCE_OVERWRITE=1 ./adapters/mini_swe_agent/bin/docker/save-docker-images-from-list.sh \
  docker/manifests/swebench_verified__verified_test_50_ids.images.txt
```
