# Bench Server Migration

Use this after the directory reorganization.

## Local Assets

Canonical datasets:

```text
/Users/chz/bench/datasets/swebench_verified/full/test.jsonl
/Users/chz/bench/datasets/multi_swe_mini/full/train.jsonl
```

Dataset cache:

```text
/Users/chz/bench/datasets/cache/hf
```

Docker manifests:

```text
/Users/chz/bench/docker/manifests
```

## Prepare Transfer Metadata

```zsh
cd /Users/chz/bench
python /Users/chz/bench/adapters/mini_swe_agent/bin/prepare_server_transfer.py
```

## Sync To Server

Canonical data and adapters only:

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/sync-bench-data-to-server.sh \
  user@server \
  /data/bench \
  --canonical-only
```

Include dataset cache:

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/sync-bench-data-to-server.sh \
  user@server \
  /data/bench
```

## Verify On Server

```zsh
cd /data/bench
conda activate repomem
python /data/bench/adapters/mini_swe_agent/bin/verify_offline_datasets.py
```

## Pull Docker Images

Smoke lists:

```zsh
/data/bench/adapters/mini_swe_agent/bin/pull-docker-images-from-list.sh \
  /data/bench/docker/manifests/swebench_verified__verified_test_10_ids.images.txt
```

Large lists require an explicit guard:

```zsh
ALLOW_LARGE_PULL=1 /data/bench/adapters/mini_swe_agent/bin/pull-docker-images-from-list.sh \
  /data/bench/docker/manifests/swebench_verified__all.images.txt
```
