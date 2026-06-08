# Offline Server Runbook

Use this when the target server cannot reach Docker registries, GitHub, or Hugging Face.

## Local Machine

Prepare the repo metadata:

```zsh
cd /Users/chz/bench
python /Users/chz/bench/adapters/mini_swe_agent/internal/docker/prepare_server_transfer.py
```

Prepare Multi-SWE mini offline assets:

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh
```

Sync repo files and benchmark data to the server:

```zsh
cd /Users/chz/bench
/Users/chz/bench/adapters/mini_swe_agent/bin/docker/sync-bench-data-to-server.sh \
  user@server \
  /data/bench
```

Relay benchmark images:

```zsh
/Users/chz/bench/adapters/mini_swe_agent/bin/docker/relay-docker-images-to-server.sh \
  user@server \
  /Users/chz/bench/docker/manifests/swebench_verified__verified_test_50_ids.images.txt

ALLOW_LARGE_TRANSFER=1 /Users/chz/bench/adapters/mini_swe_agent/bin/docker/relay-docker-images-to-server.sh \
  user@server \
  /Users/chz/bench/docker/manifests/multi_swe_mini__all.images.txt
```

If you want one export archive instead of a direct relay:

```zsh
cd /Users/chz/bench
FORCE_OVERWRITE=1 /Users/chz/bench/adapters/mini_swe_agent/bin/docker/save-docker-images-from-list.sh \
  /Users/chz/bench/docker/manifests/swebench_verified__verified_test_50_ids.images.txt

rsync -avh --progress \
  /Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.docker-save.tar.gz \
  /Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.docker-save.metadata.json \
  /Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.resolved-images.txt \
  user@server:/data1/docker/
```

GPU176 example:

```zsh
rsync -avh --progress \
  /Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.docker-save.tar.gz \
  /Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.docker-save.metadata.json \
  /Users/chz/bench/docker/exports/swebench_verified__verified_test_50_ids.resolved-images.txt \
  root@118.196.65.176:/data1/docker/
```

## Server

Verify the offline dataset cache:

```zsh
cd /data/bench
conda activate repomem
python /data/bench/adapters/mini_swe_agent/internal/multi_swe/verify_offline_datasets.py
```

Verify the Multi-SWE evaluator config:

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

Run SWE-bench Verified:

```zsh
cd /data/bench
/data/bench/adapters/mini_swe_agent/bin/run-mini.sh baseline \
  /data/bench/datasets/benchmarks/swebench_verified/ids/verified_test_10_ids.txt \
  openai/DeepSeek-V4-Flash
```

Run the Multi-SWE evaluator:

```zsh
cd /data/bench
/data/bench/adapters/mini_swe_agent/bin/multi_swe/run-multi-swe-mini-eval.sh
```

## Notes

- To import a packaged SWE-bench export, run:

```zsh
gzip -dc /data1/docker/swebench_verified__verified_test_50_ids.docker-save.tar.gz | docker load
```

- SWE-bench Verified does not need a local repo cache unless you are using a host-side tool such as LocAgent.
- Multi-SWE mini offline mode does need a repo cache under `/data/bench/datasets/repos/cache/repos/multi-swe`.
- For full image lists, expect large disk and transfer costs. Start with smoke or 10/50 slices on shared infrastructure.
