# Offline Server Runbook

Use this when the target server cannot reach Docker registries, GitHub, or Hugging Face.

On this GPU server, the workspace lives at `/data1/tools-bench`. Legacy offline servers may use `/data/bench` after rsync.

## Local Machine (has network)

Set the source workspace:

```bash
export BENCH_HOME=/Users/chz/bench   # or wherever the canonical repo lives
cd "$BENCH_HOME"
```

Prepare transfer metadata:

```bash
python adapters/mini_swe_agent/internal/docker/prepare_server_transfer.py
```

Prepare Multi-SWE mini offline assets:

```bash
./adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh
```

Sync repo files and benchmark data to the server:

```bash
./adapters/mini_swe_agent/bin/docker/sync-bench-data-to-server.sh \
  user@server \
  /data1/tools-bench
```

Relay benchmark images:

```bash
./adapters/mini_swe_agent/bin/docker/relay-docker-images-to-server.sh \
  user@server \
  docker/manifests/swebench_verified__verified_test_50_ids.images.txt

ALLOW_LARGE_TRANSFER=1 ./adapters/mini_swe_agent/bin/docker/relay-docker-images-to-server.sh \
  user@server \
  docker/manifests/multi_swe_mini__all.images.txt
```

Export one archive instead of direct relay:

```bash
FORCE_OVERWRITE=1 ./adapters/mini_swe_agent/bin/docker/save-docker-images-from-list.sh \
  docker/manifests/swebench_verified__verified_test_50_ids.images.txt

rsync -avh --progress \
  docker/exports/swebench_verified__verified_test_50_ids.docker-save.tar.gz \
  docker/exports/swebench_verified__verified_test_50_ids.docker-save.metadata.json \
  docker/exports/swebench_verified__verified_test_50_ids.resolved-images.txt \
  root@118.196.65.176:/data1/docker/
```

## Server (this GPU server)

```bash
export BENCH_HOME=/data1/tools-bench
cd "$BENCH_HOME"
conda activate repomem
source adapters/mini_swe_agent/config/secrets.env
```

Verify the offline dataset cache:

```bash
python adapters/mini_swe_agent/internal/multi_swe/verify_offline_datasets.py
```

Verify the Multi-SWE evaluator config:

```bash
python - <<'PY'
import json
from pathlib import Path
path = Path("/data1/tools-bench/evals/multi_swe_mini/mini_swe_agent/default/config.json")
config = json.loads(path.read_text())
print(config["need_clone"])
print(config["repo_dir"])
PY
```

### Run SWE-bench Verified (platform)

```bash
./adapters/mini_swe_agent/bin/run-mini.sh baseline first_10 openai/DeepSeek-V4-Flash
```

### Run SWE-bench Verified (native)

```bash
mini-extra swebench \
  --subset "$BENCH_HOME/datasets/benchmarks/swebench_verified/full" \
  --split test \
  --slice 0:10 \
  -o /data1/experiments/my_run \
  -m openai/DeepSeek-V4-Flash
```

### Run Multi-SWE evaluator

```bash
./adapters/mini_swe_agent/bin/multi_swe/run-multi-swe-mini-eval.sh
```

## Notes

Import a packaged SWE-bench export:

```bash
gzip -dc /data1/docker/swebench_verified__verified_test_50_ids.docker-save.tar.gz | docker load
```

- SWE-bench Verified does not need a local repo cache unless using a host-side tool such as LocAgent.
- Multi-SWE mini offline mode needs a repo cache under `$BENCH_HOME/datasets/repos/cache/repos/multi-swe`.
- For full image lists, expect large disk and transfer costs. Start with smoke or 10/50 slices.
