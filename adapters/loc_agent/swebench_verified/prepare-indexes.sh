#!/usr/bin/env zsh
set -euo pipefail

export BENCH_HOME="${BENCH_HOME:-$HOME/bench}"
exec "$BENCH_HOME/adapters/tools/loc_agent/swebench_verified/prepare-indexes.sh" "$@"
