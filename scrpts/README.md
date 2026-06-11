# `scrpts/` 脚本规范

本目录是一键跑数脚本。**原则：简单明了**——每个文件只做一件事，改参数直接编辑脚本里的常量，不引入 `lib/`、不封装多层入口。

Agent 推理与 harness 评测分两步：`run_*.sh` → `eval_*.sh`。

---

## 1. 命名

```text
run_<benchmark>_<model>_<变体>.sh    # 跑 agent，产出 preds / 轨迹
eval_<benchmark>_<model>_<变体>.sh   # 跑官方 harness 评测
```

| 字段 | 取值示例 |
|------|----------|
| `benchmark` | `verified`（SWE-bench Verified）、`multi_swe`（Multi-SWE mini 子集） |
| `model` | `deepseek_v4_flash`、`deepseek_v4_pro` |
| `变体` | 无后缀 = A0 baseline；`_repograph` = A2 + RepoGraph |

示例：`run_verified_deepseek_v4_flash_repograph.sh`

---

## 2. 文件结构（必须遵守）

每个脚本按下面顺序组织，**参考** [`run_multi_swe_deepseek_v4_flash.sh`](run_multi_swe_deepseek_v4_flash.sh)：

```bash
cd /data1/tools-bench
export PATH="..."                    # 见 §3

export OPENAI_API_KEY="EMPTY"
export OPENAI_API_BASE="..."
export OPENAI_BASE_URL="..."
export MSWEA_COST_TRACKING="ignore_errors"

export HF_HOME=/data1/tools-bench/datasets/benchmarks/cache/hf
export HF_DATASETS_CACHE=/data1/tools-bench/datasets/benchmarks/cache/hf/datasets

# （可选）本实验专用变量：RUN_ID、TOOLS、路径常量等

<一条主命令，可多行反斜杠续行>
```

**不要：**

- `#!/bin/bash`、`set -euo pipefail`（除非确有必要）
- 公共 `source lib/...`
- `run \| eval \| all` 子命令、环境变量覆盖层
- 在脚本里 `echo` 大段说明（改路径即可）

**要：**

- 路径写绝对路径或相对 `cd` 后的路径，一眼能改
- 评测脚本 `PATH` 含 `repomem`（见 §3），保证 `python -m swebench` 可用

---

## 3. 环境与 PATH

| 场景 | `PATH` |
|------|--------|
| 仅 `mini-extra` / `python` / harness | `/nas/henry/miniconda3/envs/repomem/bin:$PATH` |
| 需要 `benchctl` / `run-mini.sh tools` | `/nas/henry/miniconda3/bin:/nas/henry/miniconda3/envs/repomem/bin:$PATH` |

| 模型 | `OPENAI_API_BASE` | 模型 id |
|------|-------------------|---------|
| Flash | `http://118.196.65.175:8008/v1` | `openai/DeepSeek-V4-Flash` |
| Pro | `http://127.0.0.1:8000/v1` | `openai//data1/models/llm/DeepSeek-V4-Pro` |

---

## 4. 两类 Benchmark

### SWE-bench Verified（主实验 · 仅 Python）

| 消融 | Run | Eval | 说明 |
|------|-----|------|------|
| **A0** baseline | `run_verified_deepseek_v4_{flash,pro}.sh` | `eval_verified_*` | `mini-extra swebench`，`-w` 并行 |
| **A2** +RepoGraph | `run_verified_*_repograph.sh` | `eval_verified_*_repograph.sh` | `run-mini.sh tools`，`TOOLS=repo_graph` |

**A0 输出**（历史路径，slice 前 50）：

```text
/data1/experiments/swebench_verified/mini_swe_agent/deepseek_v4_flash/verified_50/
```

**A2 输出**（`BENCH_HOME` 下，与 benchctl 一致）：

```text
/data1/tools-bench/experiments/swebench_verified/mini_swe_agent/openai_DeepSeek-V4-Flash/<RUN_ID>/
/data1/tools-bench/evals/swebench_verified/mini_swe_agent/openai_DeepSeek-V4-Flash/<RUN_ID>/
```

目录结构与 `RUN_ID` 命名见 [platform_reference.md](../docs/platform_reference.md)。跑完后 run 目录会有 `experiment.json` + `preds.json`。

**跑数名单（slice）**：见 [datasets/benchmarks/swebench_verified/slices/README.md](../datasets/benchmarks/swebench_verified/slices/README.md)。默认 **`verified_mini`**（50 条 django+sphinx，与本地 Docker 一致）。

```bash
python adapters/mini_swe_agent/bin/resolve-slice.py --list
python adapters/mini_swe_agent/bin/resolve-slice.py verified_mini

./scrpts/run_verified_deepseek_v4_flash_repograph.sh
./scrpts/eval_verified_deepseek_v4_flash_repograph.sh
```

换名单 / 覆盖 run id：

```bash
SLICE=verified_smoke ./scrpts/run_verified_deepseek_v4_flash_repograph.sh
RUN_ID=my_rerun_v2 SLICE=verified_mini ./scrpts/run_verified_deepseek_v4_flash_repograph.sh
```

`SLICE`、`RUN_ID`、`WORKERS` 可环境变量覆盖；eval 的 harness `--run_id` 默认 `deepseek_v4_flash_${RUN_ID}`。

### Multi-SWE mini（扩展 · 仅 A0）

| | Flash | Pro |
|--|-------|-----|
| Run | `run_multi_swe_deepseek_v4_flash.sh` | `run_multi_swe_deepseek_v4_pro.sh` |
| Eval | `eval_multi_swe_deepseek_v4_flash.sh` | `eval_multi_swe_deepseek_v4_pro.sh` |

输出：`/data1/experiments/multi_swe_mini/mini_swe_agent/deepseek_v4_{flash,pro}/local_docker_c_go/`

**不支持** RepoGraph / LocAgent / Aider RepoMap（见 [paper_baseline_comparison.md](../docs/paper_baseline_comparison.md)）。

---

## 5. 新增脚本 checklist

1. 复制同 benchmark、同模型下最接近的 `run_*.sh` / `eval_*.sh`
2. 改脚本内常量（`RUN_ID`、路径、`TOOLS`、模型名）
3. 命名符合 §1；run / eval 成对添加
4. 在本 README 的脚本索引表补一行
5. 在 [paper_baseline_comparison.md](../docs/paper_baseline_comparison.md) 消融表补入口（若为新消融组）

**A3 LocAgent 示例（run 片段）：**

```bash
export TOOLS=loc_agent
export RUN_ID=verified_mini_50_locagent
export ID_LIST=mini_50
export WORKERS=4

adapters/mini_swe_agent/bin/run-mini.sh tools mini_50 openai/DeepSeek-V4-Flash
```

---

## 6. 常用操作

```bash
cd /data1/tools-bench

# 跑 agent
./scrpts/run_verified_deepseek_v4_flash_repograph.sh

# 评测（先确保 run 已产出 preds.json）
./scrpts/eval_verified_deepseek_v4_flash_repograph.sh
```

续跑已 Submitted 的 instance：在 run 脚本临时加 `export REDO_FAILED=1`（`run-mini.sh` 支持）。

---

## 7. 脚本索引

| 脚本 | 作用 |
|------|------|
| `run_verified_deepseek_v4_flash.sh` | A0 Verified · Flash |
| `eval_verified_deepseek_v4_flash.sh` | A0 Verified eval · Flash |
| `run_verified_deepseek_v4_pro.sh` | A0 Verified · Pro |
| `eval_verified_deepseek_v4_pro.sh` | A0 Verified eval · Pro |
| `run_verified_deepseek_v4_flash_repograph.sh` | A2 RepoGraph · Flash |
| `eval_verified_deepseek_v4_flash_repograph.sh` | A2 eval · Flash |
| `run_verified_deepseek_v4_pro_repograph.sh` | A2 RepoGraph · Pro |
| `eval_verified_deepseek_v4_pro_repograph.sh` | A2 eval · Pro |
| `run_multi_swe_deepseek_v4_flash.sh` | Multi-SWE mini · Flash |
| `eval_multi_swe_deepseek_v4_flash.sh` | Multi-SWE eval · Flash |
| `run_multi_swe_deepseek_v4_pro.sh` | Multi-SWE mini · Pro |
| `eval_multi_swe_deepseek_v4_pro.sh` | Multi-SWE eval · Pro |

---

## 8. Agent 工具说明（与 `swebench.yaml` 统一）

- **A0**：上游 `swebench.yaml`，`problem_statement` 仅含 PR 正文  
- **A2+**：`adapters/mini_swe_agent/config/benchmarks/swebench_tools.yaml`，工具正文来自各 `adapters/tools/<id>/agent_instructions.md`，经 Jinja `{{ available_cli_tools }}` 插入 `<instructions>`  

详见 [adapters/tools/README.md](../adapters/tools/README.md)。改 prompt / 工具说明后，用**新 `RUN_ID`** 重跑（同 ID 下已有 `Submitted` 轨迹会被跳过）：

```bash
RUN_ID=verified_mini_50_repograph_v2 ./scrpts/run_verified_deepseek_v4_flash_repograph.sh
RUN_ID=verified_mini_50_repograph_v2 ./scrpts/eval_verified_deepseek_v4_flash_repograph.sh
```

脚本内默认 `RUN_ID="${RUN_ID:-...}"`，命令行可覆盖。

---

## 9. 相关文档

- 实验目的、消融编号与 baseline 优先级：[paper_baseline_comparison.md](../docs/paper_baseline_comparison.md)
- 平台目录与输出结构：[platform_reference.md](../docs/platform_reference.md)
- `benchctl` / profile 细节：`adapters/mini_swe_agent/profiles/README.md`
