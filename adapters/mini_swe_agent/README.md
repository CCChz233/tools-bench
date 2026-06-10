# mini-SWE-agent Adapter

Platform adapter for running mini-SWE-agent on SWE-bench Verified and Multi-SWE mini.

For direct `mini-extra swebench` usage without this wrapper, see [../../docs/native_mini_swe_agent.md](../../docs/native_mini_swe_agent.md).

## Layout

```text
bin/           benchctl.py, run-mini.sh, analyze_*.py
bin/multi_swe/ Multi-SWE dataset prep and eval
bin/docker/    image pull, relay, server sync
profiles/      versioned run defaults
internal/      implementation helpers (not invoked directly)
config/        secrets.env (API keys only)
```

## Setup

```bash
export BENCH_HOME=/data1/tools-bench
cd "$BENCH_HOME"
conda activate repomem
source adapters/mini_swe_agent/config/secrets.env
```

## Run SWE-bench Verified (platform)

```bash
# canonical
python adapters/mini_swe_agent/bin/benchctl.py run \
  --profile swebench_verified_baseline \
  --id-list first_10 \
  --model openai/DeepSeek-V4-Flash \
  --try 1

# shortcut
./adapters/mini_swe_agent/bin/run-mini.sh baseline first_10 openai/DeepSeek-V4-Flash
```

Profiles: run `benchctl.py list-profiles` — `baseline`, `smoke`, `tools`, `parallel`, `full`, `slice`, `single`.

Outputs: `experiments/swebench_verified/mini_swe_agent/<model_slug>/<run_id>/experiment.json`

## Analyze

```bash
python adapters/mini_swe_agent/bin/analyze_swebench_verified_run.py \
  experiments/swebench_verified/mini_swe_agent/<model_slug>/<run_id>
```

## Multi-SWE mini

```bash
./adapters/mini_swe_agent/bin/multi_swe/prepare-multi-swe-mini-offline.sh
./adapters/mini_swe_agent/bin/multi_swe/run-multi-swe-mini-eval.sh
```

See `bin/README.md` for the full script index.
