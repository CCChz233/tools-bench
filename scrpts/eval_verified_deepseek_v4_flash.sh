cd /data1/tools-bench
export PATH="/nas/henry/miniconda3/envs/repomem/bin:$PATH"

PREDS=/data1/experiments/swebench_verified/mini_swe_agent/deepseek_v4_flash/verified_50/preds.json
PREDICTIONS=/data1/experiments/swebench_verified/mini_swe_agent/deepseek_v4_flash/verified_50/predictions.jsonl

python3 -c "
import json
from pathlib import Path
preds = json.loads(Path('$PREDS').read_text())
Path('$PREDICTIONS').write_text(
    ''.join(json.dumps(v, ensure_ascii=False) + '\n' for v in preds.values())
)
print('wrote predictions.jsonl, rows:', len(preds))
"

python -m swebench.harness.run_evaluation \
  --dataset_name princeton-nlp/SWE-bench_Verified \
  --split test \
  --predictions_path "$PREDICTIONS" \
  --max_workers 4 \
  --run_id deepseek_v4_flash_verified_50
