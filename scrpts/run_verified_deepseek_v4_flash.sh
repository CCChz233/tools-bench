cd /data1/tools-bench
export PATH="/nas/henry/miniconda3/envs/repomem/bin:$PATH"

export OPENAI_API_KEY="EMPTY"
export OPENAI_API_BASE="http://118.196.65.175:8008/v1"
export OPENAI_BASE_URL="http://118.196.65.175:8008/v1"
export MSWEA_COST_TRACKING="ignore_errors"

export HF_HOME=/data1/tools-bench/datasets/benchmarks/cache/hf
export HF_DATASETS_CACHE=/data1/tools-bench/datasets/benchmarks/cache/hf/datasets

mini-extra swebench \
  --subset /data1/tools-bench/datasets/benchmarks/swebench_verified/full \
  --split test \
  --slice 0:50 \
  -o /data1/experiments/swebench_verified/mini_swe_agent/deepseek_v4_flash/verified_50 \
  -m openai/DeepSeek-V4-Flash \
  -w 4
