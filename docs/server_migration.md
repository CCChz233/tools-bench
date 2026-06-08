# Bench Server Migration

Use this after the directory reorganization.

This document covers both:

- a server that can still reach the network
- a server that is fully offline and must receive images and caches from the local machine

## Local Assets

Canonical datasets:

```text
/Users/chz/bench/datasets/benchmarks/swebench_verified/full/test.jsonl
/Users/chz/bench/datasets/benchmarks/multi_swe_mini/full/train.jsonl
```

Dataset cache:

```text
/Users/chz/bench/datasets/benchmarks/cache/hf
```

Repository cache for offline Multi-SWE:

```text
/Users/chz/bench/datasets/repos/cache/repos/multi-swe
```

Docker manifests:

```text
/Users/chz/bench/docker/manifests
```

## Choose A Mode

Use the online path when the server can still pull Docker images and clone repos.

Use the offline path when:

- Docker pulls are blocked
- GitHub is blocked
- you want deterministic, prewarmed benchmark assets

## Local Preparation

### Shared step: transfer metadata

```zsh
cd /Users/chz/bench
python /Users/chz/bench/adapters/mini_swe_agent/internal/docker/prepare_server_transfer.py
```

### Multi-SWE offline assets

If the target server has no network, prepare the Multi-SWE offline assets locally first:

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh
```

For a smaller offline subset:

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh \
  /Users/chz/bench/datasets/benchmarks/multi_swe_mini/ids/multi_swe_mini_smoke_1_ids.txt
```

This downloads the canonical dataset, clones the required repositories into
`/Users/chz/bench/datasets/repos/cache/repos/multi-swe`, writes a Docker image
manifest, and rewrites the local Multi-SWE eval config with `need_clone=false`.

### SWE-bench image relay inputs

For SWE-bench Verified, choose the exact image list you want to move:

- smoke 10: `/Users/chz/bench/docker/manifests/swebench_verified__verified_test_10_ids.images.txt`
- verified 50: `/Users/chz/bench/docker/manifests/swebench_verified__verified_test_50_ids.images.txt`
- all 500: `/Users/chz/bench/docker/manifests/swebench_verified__all.images.txt`

### Multi-SWE image relay inputs

- smoke 1: `/Users/chz/bench/docker/manifests/multi_swe_mini__multi_swe_mini_smoke_1_ids.images.txt`
- all 400: `/Users/chz/bench/docker/manifests/multi_swe_mini__all.images.txt`

## Sync To Server

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/docker/sync-bench-data-to-server.sh \
  user@server \
  /data/bench
```

Use `--canonical-only` only when the server will rebuild or redownload caches itself:

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/docker/sync-bench-data-to-server.sh \
  user@server \
  /data/bench \
  --canonical-only
```

## Docker Images

### Online server: pull on the server

SWE-bench Verified smoke 10:

```zsh
/data/bench/adapters/mini_swe_agent/bin/docker/pull-docker-images-from-list.sh \
  /data/bench/docker/manifests/swebench_verified__verified_test_10_ids.images.txt
```

Large lists require an explicit guard:

```zsh
ALLOW_LARGE_PULL=1 /data/bench/adapters/mini_swe_agent/bin/docker/pull-docker-images-from-list.sh \
  /data/bench/docker/manifests/swebench_verified__all.images.txt
```

Multi-SWE mini all:

```zsh
ALLOW_LARGE_PULL=1 /data/bench/adapters/mini_swe_agent/bin/docker/pull-docker-images-from-list.sh \
  /data/bench/docker/manifests/multi_swe_mini__all.images.txt
```

### Offline server: relay from the local machine

SWE-bench Verified verified 50:

```zsh
/Users/chz/bench/adapters/mini_swe_agent/bin/docker/relay-docker-images-to-server.sh \
  user@server \
  /Users/chz/bench/docker/manifests/swebench_verified__verified_test_50_ids.images.txt
```

Multi-SWE mini all:

```zsh
ALLOW_LARGE_TRANSFER=1 /Users/chz/bench/adapters/mini_swe_agent/bin/docker/relay-docker-images-to-server.sh \
  user@server \
  /Users/chz/bench/docker/manifests/multi_swe_mini__all.images.txt
```

### Offline server: export one archive, then copy it

Use this path when you want one reproducible tarball instead of relaying each image directly into the remote Docker daemon.

Create the archive locally:

```zsh
cd /Users/chz/bench
FORCE_OVERWRITE=1 /Users/chz/bench/adapters/mini_swe_agent/bin/docker/save-docker-images-from-list.sh \
  /Users/chz/bench/docker/manifests/swebench_verified__verified_test_50_ids.images.txt
```

This writes:

- `/Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.docker-save.tar.gz`
- `/Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.docker-save.metadata.json`
- `/Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.resolved-images.txt`

Copy the files to the server:

```zsh
rsync -avh --progress \
  /Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.docker-save.tar.gz \
  /Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.docker-save.metadata.json \
  /Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.resolved-images.txt \
  user@server:/data1/docker/
```

Load the archive on the server:

```zsh
gzip -dc /data1/docker/swebench_verified__verified_test_50_ids.docker-save.tar.gz | docker load
```

GPU176 example:

```zsh
rsync -avh --progress \
  /Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.docker-save.tar.gz \
  /Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.docker-save.metadata.json \
  /Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.resolved-images.txt \
  root@118.196.65.176:/data1/docker/

ssh root@118.196.65.176 \
  "sha256sum /data1/docker/swebench_verified__verified_test_50_ids.docker-save.tar.gz"
```

Expected SHA256 for the current verified-50 archive:

```text
38e5925ac8bd29679a0fcb7cc38af7b26fda055cf11e562cf19425c69db9b56e
```

## Verify On Server

```zsh
cd /data/bench
conda activate repomem
python /data/bench/adapters/mini_swe_agent/internal/multi_swe/verify_offline_datasets.py
```

Confirm the Multi-SWE eval config is offline-safe:

```zsh
python - <<'PY'
import json
from pathlib import Path
path = Path('/data/bench/evals/multi_swe_mini/mini_swe_agent/default/config.json')
config = json.loads(path.read_text())
print(config['need_clone'])
print(config['repo_dir'])
PY
```

Expected output:

```text
False
/data/bench/datasets/repos/cache/repos/multi-swe
```

## Run On Server

SWE-bench Verified baseline smoke 10:

```zsh
cd /data/bench
RUN_ID=server_verified_10 \
/data/bench/adapters/mini_swe_agent/bin/run-mini.sh baseline \
  /data/bench/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt \
  openai/DeepSeek-V4-Flash
```

Multi-SWE evaluator:

```zsh
cd /data/bench
/data/bench/adapters/mini_swe_agent/bin/multi_swe/run-multi-swe-mini-eval.sh
```
