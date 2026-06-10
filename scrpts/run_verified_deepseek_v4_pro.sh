cd /data1/tools-bench
export PATH="/nas/henry/miniconda3/envs/repomem/bin:$PATH"

export OPENAI_API_KEY="EMPTY"
export OPENAI_API_BASE="http://127.0.0.1:8000/v1"
export OPENAI_BASE_URL="http://127.0.0.1:8000/v1"
export MSWEA_COST_TRACKING="ignore_errors"

export HF_HOME=/data1/tools-bench/datasets/benchmarks/cache/hf
export HF_DATASETS_CACHE=/data1/tools-bench/datasets/benchmarks/cache/hf/datasets

mini-extra swebench \
  --subset /data1/tools-bench/datasets/benchmarks/swebench_verified/full \
  --split test \
  --slice 0:50 \
  -o /data1/experiments/swebench_verified/mini_swe_agent/deepseek_v4_pro/verified_50 \
  -m openai//data1/models/llm/DeepSeek-V4-Pro \
  --redo-existing \
  -w 2
