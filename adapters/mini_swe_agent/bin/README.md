# mini-SWE-agent Adapter Scripts

## You run these

| Script | Purpose |
|--------|---------|
| `benchctl.py` | Main CLI: `run`, `create`, `list-profiles`, `list-runs`, `show`, `summarize` |
| `run-mini.sh` | Shortcut wrapper around `benchctl run` for SWE-bench Verified |
| `analyze_swebench_verified_run.py` | Post-run analysis and prediction export |

## Subdirectories

| Directory | Purpose |
|-----------|---------|
| `multi_swe/` | Multi-SWE-bench mini dataset prep and evaluation |
| `docker/` | Image lists, pull, relay, server sync |

## Internal (do not call directly)

Python helpers live under `../internal/`:

- `internal/datasets/` — SWE-bench subset builders
- `internal/tools/` — LocAgent/RepoGraph materialization
- `internal/multi_swe/` — Multi-SWE download, index, prefetch
- `internal/docker/` — image manifests and transfer manifests

Profiles (run defaults) live in `../profiles/`.
