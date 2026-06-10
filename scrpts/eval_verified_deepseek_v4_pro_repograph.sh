cd /data1/tools-bench
export PATH="/nas/henry/miniconda3/envs/repomem/bin:$PATH"
export BENCH_HOME=/data1/tools-bench

export SLICE="${SLICE:-verified_mini}"
export VARIANT="${VARIANT:-repograph}"
eval "$(python adapters/mini_swe_agent/bin/resolve-slice.py "$SLICE" --variant "$VARIANT" --shell)"
PREDS=/data1/tools-bench/experiments/swebench_verified/mini_swe_agent/openai__data1_models_llm_DeepSeek-V4-Pro/${RUN_ID}/preds.json
PREDICTIONS=/data1/tools-bench/evals/swebench_verified/mini_swe_agent/openai__data1_models_llm_DeepSeek-V4-Pro/${RUN_ID}/predictions.jsonl

python adapters/mini_swe_agent/swebench_verified/normalize_predictions.py \
  "$PREDS" \
  "$PREDICTIONS"

python -m swebench.harness.run_evaluation \
  --dataset_name princeton-nlp/SWE-bench_Verified \
  --split test \
  --predictions_path "$PREDICTIONS" \
  --max_workers 4 \
  --run_id "${HARNESS_RUN_ID:-deepseek_v4_pro_${RUN_ID}}"
