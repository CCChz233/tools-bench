cd /data1/tools-bench
export PATH="/nas/henry/miniconda3/envs/repomem/bin:$PATH"

export OPENAI_API_KEY="EMPTY"
export OPENAI_API_BASE="http://127.0.0.1:8000/v1"
export OPENAI_BASE_URL="http://127.0.0.1:8000/v1"
export MSWEA_COST_TRACKING="ignore_errors"

export HF_HOME=/data1/tools-bench/datasets/benchmarks/cache/hf
export HF_DATASETS_CACHE=/data1/tools-bench/datasets/benchmarks/cache/hf/datasets

python adapters/mini_swe_agent/internal/multi_swe/run_multi_swe_agent.py \
  --dataset /data1/tools-bench/datasets/benchmarks/multi_swe_mini/subsets/multi_swe_mini_local_docker_c_go/train.jsonl \
  --output /data1/experiments/multi_swe_mini/mini_swe_agent/deepseek_v4_pro/local_docker_c_go \
  --model openai//data1/models/llm/DeepSeek-V4-Pro \
  --config /data1/tools-bench/adapters/mini_swe_agent/config/multi_swe.yaml \
  --workers 2
