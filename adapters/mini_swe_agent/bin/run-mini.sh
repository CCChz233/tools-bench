#!/usr/bin/env zsh
set -euo pipefail

export BENCH_HOME="${BENCH_HOME:-$HOME/bench}"
AGENT_HOME="${AGENT_HOME:-$BENCH_HOME/adapters/mini_swe_agent}"
CONDA_ENV="${BENCH_CONDA_ENV:-repomem}"
BENCHCTL=(conda run --no-capture-output -n "$CONDA_ENV" python "$AGENT_HOME/bin/benchctl.py")

usage() {
  cat <<'EOF'
Unified SWE-bench Verified launcher (delegates to benchctl run).

Preferred:
  run-mini.sh --profile swebench_verified_baseline --id-list first_10 --model MODEL --try N

Legacy shortcuts:
  run-mini.sh baseline  <id_list_or_path> [model]
  run-mini.sh tools     <id_list_or_path> [model]     #   TOOLS=aider_repomap|loc_agent|repo_graph|loc_agent,repo_graph
  run-mini.sh tools     ...   # WORKERS=N (default 1) for parallel instances
  run-mini.sh parallel  <id_list_or_path> [workers] [model]
  run-mini.sh full      [workers] [model]
  run-mini.sh slice     [slice] [workers] [model]   # default slice 0:5
  run-mini.sh single    <instance_id> [model]

Environment:
  RUN_ID, TRY, WORKERS, STEP_LIMIT, WALL_TIME_LIMIT_SECONDS, MODEL_TIMEOUT, REDO_FAILED=1, LOCAGENT_REFRESH=1
EOF
}

toolset_from_tools() {
  case "${TOOLS:-loc_agent}" in
    aider_repomap) echo "aider_repomap_available_cli" ;;
    loc_agent) echo "loc_agent_available_cli" ;;
    repo_graph) echo "repo_graph_available_cli" ;;
    loc_agent,repo_graph|repo_graph,loc_agent) echo "loc_agent_repo_graph_available_cli" ;;
    *)
      echo "unsupported TOOLS=${TOOLS}; use aider_repomap, loc_agent, repo_graph, or loc_agent,repo_graph" >&2
      return 1
      ;;
  esac
}

run_benchctl() {
  local -a args=(run)
  args+=("$@")
  [[ -n "${RUN_ID:-}" ]] && args+=(--run-id "$RUN_ID")
  [[ -n "${TRY:-}" ]] && args+=(--try "$TRY")
  [[ -n "${WORKERS:-}" ]] && args+=(--workers "$WORKERS")
  [[ -n "${STEP_LIMIT:-}" ]] && args+=(--step-limit "$STEP_LIMIT")
  [[ -n "${WALL_TIME_LIMIT_SECONDS:-}" ]] && args+=(--wall-time-limit-seconds "$WALL_TIME_LIMIT_SECONDS")
  [[ -n "${MODEL_TIMEOUT:-}" ]] && args+=(--model-timeout "$MODEL_TIMEOUT")
  [[ "${REDO_FAILED:-0}" == "1" ]] && args+=(--redo-failed)
  exec "${BENCHCTL[@]}" "${args[@]}"
}

if [[ "${1:-}" == --help || "${1:-}" == -h || $# -eq 0 ]]; then
  usage
  exit 0
fi

if [[ "${1:-}" == --profile ]]; then
  shift
  run_benchctl --profile "$@"
fi

case "${1:-}" in
  baseline|sequential)
    shift
    id_list="${1:-first_10}"
    model="${2:-}"
    args=(--profile swebench_verified_baseline --id-list "$id_list")
    [[ -n "$model" ]] && args+=(--model "$model")
    run_benchctl "${args[@]}"
    ;;
  tools)
    shift
    id_list="${1:-first_10}"
    model="${2:-}"
    toolset="${TOOLSET:-$(toolset_from_tools)}"
    args=(--profile swebench_verified_tools --toolset "$toolset" --id-list "$id_list")
    [[ -n "$model" ]] && args+=(--model "$model")
    [[ "${LOCAGENT_REFRESH:-0}" == "1" ]] && args+=(--locagent-refresh)
    run_benchctl "${args[@]}"
    ;;
  parallel)
    shift
    id_list="${1:-first_10}"
    workers="${2:-}"
    model="${3:-}"
    if [[ -n "$workers" && "$workers" != *"/"* && "$workers" =~ '^[0-9]+$' ]]; then
      :
    elif [[ -n "$workers" ]]; then
      model="$workers"
      workers=""
    fi
    args=(--profile swebench_verified_parallel --id-list "$id_list")
    [[ -n "$workers" ]] && args+=(--workers "$workers")
    [[ -n "$model" ]] && args+=(--model "$model")
    run_benchctl "${args[@]}"
    ;;
  full)
    shift
    workers="${1:-}"
    model="${2:-}"
    if [[ -n "$workers" && ! "$workers" =~ '^[0-9]+$' ]]; then
      model="$workers"
      workers=""
    fi
    args=(--profile swebench_verified_full)
    [[ -n "$workers" ]] && args+=(--workers "$workers")
    [[ -n "$model" ]] && args+=(--model "$model")
    run_benchctl "${args[@]}"
    ;;
  slice)
    shift
    slice="${1:-0:5}"
    workers="${2:-}"
    model="${3:-}"
    if [[ -n "$workers" && ! "$workers" =~ '^[0-9]+$' ]]; then
      model="$workers"
      workers=""
    fi
    if [[ -n "$slice" && "$slice" == *"/"* ]]; then
      model="$slice"
      slice="0:5"
    fi
    args=(--profile swebench_verified_slice --slice "$slice")
    [[ -n "$workers" ]] && args+=(--workers "$workers")
    [[ -n "$model" ]] && args+=(--model "$model")
    run_benchctl "${args[@]}"
    ;;
  single)
    shift
    instance="${1:?instance_id required}"
    model="${2:-}"
    args=(--profile swebench_verified_single --instance-filter "$instance")
    [[ -n "$model" ]] && args+=(--model "$model")
    run_benchctl "${args[@]}"
    ;;
  *)
    echo "Unknown mode: $1" >&2
    usage
    exit 2
    ;;
esac
