# Tool Upstream Sources

Reusable CLI / MCP tools for structure-aware agent experiments. Each tool keeps upstream code under `tools/<tool_id>/source/` (shallow `git clone`).

```bash
export BENCH_HOME=/data1/tools-bench
```

## Language & benchmark support (`tools-bench` today)

| | SWE-bench Verified (Python) | Multi-SWE mini (multi-lang) |
|---|---------------------------|----------------------------|
| **mini-swe-agent only** | ✅ | ✅ |
| **Aider RepoMap / RepoGraph / LocAgent** | ✅ | ❌ **not supported** |

See [docs/paper_baseline_comparison.md](../docs/paper_baseline_comparison.md#语言与-benchmark-支持必读) for the full matrix.

## Cloned repositories (2026-06-10)

| `tool_id` | Languages (here) | Benchmarks | Upstream | Pin | Adapter | `available_cli` |
|-----------|------------------|------------|----------|-----|---------|-----------------|
| `aider_repomap` | **Python only** | **Verified only** | [Aider-AI/aider](https://github.com/Aider-AI/aider) | `5dc9490` | ✅ | ✅ |
| `repo_graph` | **Python only** | **Verified only** | [ozyyshr/RepoGraph](https://github.com/ozyyshr/RepoGraph) | `6c3977d` | ✅ | ✅ |
| `loc_agent` | **Python only** | **Verified only** | [gersteinlab/LocAgent](https://github.com/gersteinlab/LocAgent) | `ef17054` | ✅ | ✅ |
| `serena` | Multi (TBD) | TBD | [oraios/serena](https://github.com/oraios/serena) | `1d020b9` | — | ❌ |
| `codebase_memory_mcp` | Multi (TBD) | TBD | [DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | `359f37c` | — | ❌ |
| `gitnexus` | Multi (TBD) | TBD | [abhigyanpatwari/GitNexus](https://github.com/abhigyanpatwari/GitNexus) | `4f9d595` | — | ❌ |

**Notes**

- **Aider RepoMap** lives inside the full [aider](https://github.com/Aider-AI/aider) tree (`aider/repomap.py`, etc.); there is no separate RepoMap repo.
- **RepoGraph / LocAgent** were re-cloned with git on 2026-06-10. Previous vendor copies are kept as `source.bak.20260610155313` / `source.bak.20260610155315` until adapters are re-validated; safe to delete after smoke tests.

## Refresh upstream

```bash
git -C "$BENCH_HOME/tools/<tool_id>/source" pull --ff-only
```

For a clean re-clone:

```bash
tool=aider_repomap
url=https://github.com/Aider-AI/aider.git
mv "$BENCH_HOME/tools/$tool/source" "$BENCH_HOME/tools/$tool/source.bak.$(date +%Y%m%d%H%M%S)"
git clone --depth 1 "$url" "$BENCH_HOME/tools/$tool/source"
```

## Integration status

| Layer | Meaning |
|-------|---------|
| **上游已克隆** | Source under `tools/<id>/source/` |
| **Adapter 就绪** | `adapters/tools/<id>/` with CLI / benchmark scripts |
| **`available_cli`** | Wired into mini-SWE-agent via `benchctl` / `run-mini.sh tools` |

See [docs/paper_baseline_comparison.md](../docs/paper_baseline_comparison.md) for experiment priority (必做 / 强烈建议 / 建议试) and ablation groups A0–A4, E1–E3.
