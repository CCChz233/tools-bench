cd /data1/tools-bench
export PATH="/nas/henry/miniconda3/bin:/nas/henry/miniconda3/envs/repomem/bin:$PATH"
export BENCH_HOME=/data1/tools-bench

export OPENAI_API_KEY="EMPTY"
export OPENAI_API_BASE="http://127.0.0.1:8000/v1"
export OPENAI_BASE_URL="http://127.0.0.1:8000/v1"
export MSWEA_COST_TRACKING="ignore_errors"

export HF_HOME=/data1/tools-bench/datasets/benchmarks/cache/hf
export HF_DATASETS_CACHE=/data1/tools-bench/datasets/benchmarks/cache/hf/datasets

export TOOLS=repo_graph
export SLICE="${SLICE:-verified_mini}"
export VARIANT="${VARIANT:-repograph}"
export WORKERS="${WORKERS:-2}"
eval "$(python adapters/mini_swe_agent/bin/resolve-slice.py "$SLICE" --variant "$VARIANT" --shell)"

adapters/mini_swe_agent/bin/run-mini.sh tools "$ID_LIST" openai//data1/models/llm/DeepSeek-V4-Pro
