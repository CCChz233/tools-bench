# Bench Server Migration

Use this after the directory reorganization or when moving assets to a new server.

Covers both:

- a server that can still reach the network
- a server that is fully offline and must receive images and caches from a connected machine

## Known Deployments

| Machine | `BENCH_HOME` |
|---------|--------------|
| Dev laptop | `/Users/chz/bench` |
| GPU server (this) | `/data1/tools-bench` |
| Offline server (legacy) | `/data/bench` |

## Local Assets

Canonical datasets:

```text
$BENCH_HOME/datasets/benchmarks/swebench_verified/full/test.jsonl
$BENCH_HOME/datasets/benchmarks/multi_swe_mini/full/train.jsonl
```

Dataset cache:

```text
$BENCH_HOME/datasets/benchmarks/cache/hf
```

Repository cache for offline Multi-SWE:

```text
$BENCH_HOME/datasets/repos/cache/repos/multi-swe
```

Docker manifests:

```text
$BENCH_HOME/docker/manifests
```

## Choose a Mode

**Online path** — server can pull Docker images and clone repos.

**Offline path** — Docker pulls, GitHub, or HF are blocked; prewarm assets locally and sync.

## Local Preparation

### Transfer metadata

```bash
export BENCH_HOME=/Users/chz/bench
cd "$BENCH_HOME"
python adapters/mini_swe_agent/internal/docker/prepare_server_transfer.py
```

### Multi-SWE offline assets

```bash
./adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh
```

Smaller subset:

```bash
./adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh \
  datasets/benchmarks/multi_swe_mini/ids/multi_swe_mini_smoke_1_ids.txt
```

This downloads the canonical dataset, clones required repositories into `datasets/repos/cache/repos/multi-swe`, writes a Docker image manifest, and rewrites the Multi-SWE eval config with `need_clone=false`.

### SWE-bench image lists

| Slice | Manifest |
|-------|----------|
| smoke 10 | `docker/manifests/swebench_verified__verified_test_10_ids.images.txt` |
| verified 50 | `docker/manifests/swebench_verified__verified_test_50_ids.images.txt` |
| all 500 | `docker/manifests/swebench_verified__all.images.txt` |

### Multi-SWE image lists

| Slice | Manifest |
|-------|----------|
| smoke 1 | `docker/manifests/multi_swe_mini__multi_swe_mini_smoke_1_ids.images.txt` |
| all 400 | `docker/manifests/multi_swe_mini__all.images.txt` |

## Sync to Server

```bash
./adapters/mini_swe_agent/bin/docker/sync-bench-data-to-server.sh \
  user@server \
  /data1/tools-bench
```

Use `--canonical-only` when the server will rebuild or redownload caches itself.

## Docker Images

### Online server: pull on the server

```bash
"$BENCH_HOME/adapters/mini_swe_agent/bin/docker/pull-docker-images-from-list.sh" \
  "$BENCH_HOME/docker/manifests/swebench_verified__verified_test_10_ids.images.txt"
```

Large lists require an explicit guard:

```bash
ALLOW_LARGE_PULL=1 "$BENCH_HOME/adapters/mini_swe_agent/bin/docker/pull-docker-images-from-list.sh" \
  "$BENCH_HOME/docker/manifests/swebench_verified__all.images.txt"
```

### Offline server: relay from local machine

```bash
"$BENCH_HOME/adapters/mini_swe_agent/bin/docker/relay-docker-images-to-server.sh" \
  user@server \
  docker/manifests/swebench_verified__verified_test_50_ids.images.txt
```

### Offline server: export one archive

```bash
FORCE_OVERWRITE=1 "$BENCH_HOME/adapters/mini_swe_agent/bin/docker/save-docker-images-from-list.sh" \
  docker/manifests/swebench_verified__verified_test_50_ids.images.txt
```

Produces under `docker/exports/`:

- `swebench_verified__verified_test_50_ids.docker-save.tar.gz`
- `swebench_verified__verified_test_50_ids.docker-save.metadata.json`
- `swebench_verified__verified_test_50_ids.resolved-images.txt`

Copy to server:

```bash
rsync -avh --progress \
  docker/exports/swebench_verified__verified_test_50_ids.docker-save.tar.gz \
  docker/exports/swebench_verified__verified_test_50_ids.docker-save.metadata.json \
  docker/exports/swebench_verified__verified_test_50_ids.resolved-images.txt \
  root@118.196.65.176:/data1/docker/
```

Load on server:

```bash
gzip -dc /data1/docker/swebench_verified__verified_test_50_ids.docker-save.tar.gz | docker load
```

Expected SHA256 for the current verified-50 archive:

```text
38e5925ac8bd29679a0fcb7cc38af7b26fda055cf11e562cf19425c69db9b56e
```

## Verify on Server

```bash
export BENCH_HOME=/data1/tools-bench
cd "$BENCH_HOME"
conda activate repomem

python adapters/mini_swe_agent/internal/multi_swe/verify_offline_datasets.py
```

Confirm Multi-SWE eval config:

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

Expected:

```text
False
/data1/tools-bench/datasets/repos/cache/repos/multi-swe
```

## Run on Server

SWE-bench Verified baseline (platform):

```bash
export BENCH_HOME=/data1/tools-bench
cd "$BENCH_HOME"
source adapters/mini_swe_agent/config/secrets.env

RUN_ID=server_verified_10 ./adapters/mini_swe_agent/bin/run-mini.sh baseline first_10 openai/DeepSeek-V4-Flash
```

SWE-bench Verified (native):

```bash
mini-extra swebench \
  --subset "$BENCH_HOME/datasets/benchmarks/swebench_verified/full" \
  --split test \
  --slice 0:10 \
  -o /data1/experiments/server_run \
  -m openai/DeepSeek-V4-Flash
```

Multi-SWE evaluator:

```bash
./adapters/mini_swe_agent/bin/multi_swe/run-multi-swe-mini-eval.sh
```
