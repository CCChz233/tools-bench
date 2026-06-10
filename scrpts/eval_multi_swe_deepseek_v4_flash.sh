cd /data1/tools-bench
export PATH="/nas/henry/miniconda3/envs/repomem/bin:$PATH"
export BENCH_HOME=/data1/tools-bench

DATASET=/data1/tools-bench/datasets/benchmarks/multi_swe_mini/subsets/multi_swe_mini_local_docker_c_go/train.jsonl
PREDS=/data1/experiments/multi_swe_mini/mini_swe_agent/deepseek_v4_flash/local_docker_c_go/preds.json
PREDICTIONS=/data1/experiments/multi_swe_mini/mini_swe_agent/deepseek_v4_flash/local_docker_c_go/predictions.jsonl
EVAL_DIR=/data1/tools-bench/evals/multi_swe_mini/mini_swe_agent/deepseek_v4_flash/local_docker_c_go

mkdir -p "$EVAL_DIR/workdir" "$EVAL_DIR/logs" "$EVAL_DIR/harness-output"

python adapters/mini_swe_agent/internal/multi_swe/convert_multi_swe_predictions.py \
  "$PREDS" \
  "$PREDICTIONS" \
  "$DATASET"

python -u -m multi_swe_bench.harness.run_evaluation \
  --config "$EVAL_DIR/config.json"
