# 实验输出目录规范

tools-bench 上所有 **benchctl / `run-mini.sh`** 跑数，统一落在 `$BENCH_HOME` 下两层目录：**agent 产出** 与 **harness 评测**。

```bash
export BENCH_HOME=/data1/tools-bench
```

---

## 1. 顶层路径（固定）

```text
$BENCH_HOME/experiments/<benchmark>/<agent>/<model_slug>/<RUN_ID>/
$BENCH_HOME/evals/<benchmark>/<agent>/<model_slug>/<RUN_ID>/
```

| 字段 | 含义 | 示例 |
|------|------|------|
| `benchmark` | 数据集 | `swebench_verified`、`multi_swe_mini` |
| `agent` | Agent 适配 | `mini_swe_agent` |
| `model_slug` | 模型名 slug | `openai_DeepSeek-V4-Flash` |
| `RUN_ID` | **本次实验目录名**（见 §2） | `verified_10_repograph_v2` |

**SWE-bench Verified + DeepSeek-V4-Flash 示例：**

```text
experiments/swebench_verified/mini_swe_agent/openai_DeepSeek-V4-Flash/verified_10_repograph_v2/
evals/swebench_verified/mini_swe_agent/openai_DeepSeek-V4-Flash/verified_10_repograph_v2/
```

---

## 2. `RUN_ID` 命名规范

`RUN_ID` = 实验结果文件夹名 + `benchctl summarize/show` 的查找 key。

推荐格式：

```text
<benchmark简写>_<条数>_<变体>[_vN]
```

| 部分 | 说明 | 示例 |
|------|------|------|
| benchmark 简写 | 与论文表一致 | `verified`、`multi_swe` |
| 条数 | ID 子集大小 | `10`、`50`、`full` |
| 变体 | 消融组 | `baseline`、`repograph`、`locagent` |
| `_vN` | 同配置重跑（改 prompt / 修 bug） | `_v2`、`_v3` |

**示例**

| RUN_ID | 含义 |
|--------|------|
| `verified_10_baseline` | Verified 前 10 条，A0 无工具 |
| `verified_10_repograph` | 前 10 条，A2 RepoGraph |
| `verified_10_repograph_v2` | 同上，换 `swebench_tools.yaml` 后重跑 |
| `verified_50_baseline` | 前 50 条 A0 |

脚本里用 `export RUN_ID="${RUN_ID:-verified_10_repograph}"`，命令行可覆盖。

**不要**用时间戳当默认 `RUN_ID`（`benchctl create` 除外）——论文对比需要稳定、可读的名字。

---

## 3. `experiments/.../<RUN_ID>/` 目录树

一次完整跑数后，目录分 **三层**：论文常看 → 调试 → 内部复现。

```text
<RUN_ID>/
├── README.md                 # 跑完后自动生成：路径、配置、汇总
├── experiment.json           # 实验 spec（benchctl 唯一入口）
├── preds.json                # ★ 论文用：所有 instance 的 patch
│
├── <instance_id>/            # ★ 论文用：单条轨迹
│   └── <instance_id>.traj.json
│
├── logs/                     # 日志（跑完后 runner 整理）
│   ├── exit_statuses/        # mini-extra 进度 yaml（原根目录散落文件）
│   └── minisweagent.log      # 批量 run 时的总日志（若有）
├── per-instance-logs/        # 每条 mini 子进程控制台
│   └── <instance_id>.console.log
│
├── configs/                  # 内部：每 instance 的 tools overlay
├── datasets/               # 内部：注入 available_cli_tools 后的 HF 子集
├── tool_runtime/             # 内部：挂载进容器的 /bench_tools
├── tool_manifests/           # 内部：materialize 清单 + instructions 副本
└── tool_outputs/             # 内部：工具构建日志（若有）
```

### 3.1 你只需要看的（Tier 1）

| 文件 | 用途 |
|------|------|
| `experiment.json` | 模型、工具、ID 列表、路径、跑完后的 `summary` |
| `preds.json` | 提交 harness / 算 resolve 率 |
| `<id>/<id>.traj.json` | 轨迹、工具调用、定位分析 |
| `README.md` | 人类可读的一页摘要 |

### 3.2 调试时看（Tier 2）

| 路径 | 用途 |
|------|------|
| `per-instance-logs/*.console.log` | mini-extra 完整 stdout/stderr |
| `logs/exit_statuses/*.yaml` | 单条/批量 run 的 exit 进度 |

### 3.3 复现用、一般可忽略（Tier 3）

`configs/`、`datasets/`、`tool_runtime/`、`tool_manifests/`、`tool_outputs/` — materialize 中间产物，删了也能重跑（会重新 materialize）。

---

## 4. `evals/.../<RUN_ID>/` 目录树

```text
<RUN_ID>/
├── predictions.jsonl         # ★ normalize 后的 harness 输入
└── <harness_run_id>/         # SWE-bench harness 产出（跑 eval 脚本后）
    ├── results.json
    ├── report.json
    └── ...
```

| 步骤 | 命令 / 脚本 |
|------|-------------|
| normalize | `eval_verified_*_repograph.sh` 内 `normalize_predictions.py` |
| harness | `python -m swebench.harness.run_evaluation ...` |

**注意**：`eval_*.sh` 里的 `--run_id`（harness 内部名）与 bench 的 `RUN_ID`（目录名）可以不同；建议相关命名，例如 `deepseek_v4_flash_verified_10_repograph_v2`。

评测请在 **`repomem`** 环境跑（需 `swebench` 包），不要用 `(base)`。

---

## 5. 消融组与路径对照

| 论文组 | 脚本 | 典型 RUN_ID |
|--------|------|-------------|
| A0 baseline | `run_verified_deepseek_v4_flash.sh` | `verified_50_baseline` |
| A2 RepoGraph | `run_verified_deepseek_v4_flash_repograph.sh` | `verified_10_repograph` |

历史例外：早期 A0 曾写到 `/data1/experiments/...`（native `mini-extra -o`），新实验一律用 `$BENCH_HOME/experiments/...`。

---

## 6. 常用命令

```bash
# 列出某 benchmark 下所有 run
python adapters/mini_swe_agent/bin/benchctl.py list-runs --benchmark swebench_verified

# 看 spec + summary
python adapters/mini_swe_agent/bin/benchctl.py show verified_10_repograph_v2

# 统计 Submitted / 轨迹 / patch
python adapters/mini_swe_agent/bin/analyze_swebench_verified_run.py \
  "$BENCH_HOME/experiments/swebench_verified/mini_swe_agent/openai_DeepSeek-V4-Flash/verified_10_repograph_v2"
```

---

## 7. 续跑与重跑

| 场景 | 做法 |
|------|------|
| 中断后续跑 | 同 `RUN_ID` 再跑；已有 `Submitted` 的 instance 会 **SKIP** |
| 改 prompt / 工具说明后全量重跑 | **新 `RUN_ID`**（如 `_v2`） |
| 覆盖旧结果 | 删掉整个 `<RUN_ID>` 目录后同 ID 再跑 |

---

## 8. 为何根目录曾经很乱？

A2 **逐条**调 `mini-extra swebench`（`WORKERS>1` 时并行），上游会在 `-o` 目录写 `exit_statuses_<timestamp>.yaml`。并行 worker 的临时目录会删掉，但历史上仍可能在 run 根目录残留多个 yaml。

**规范**：跑完后 `runner` 自动把 `exit_statuses_*.yaml` 收进 `logs/exit_statuses/`，并写 `README.md`。旧 run 可手动：

```bash
RUN_DIR=experiments/swebench_verified/mini_swe_agent/openai_DeepSeek-V4-Flash/verified_10_repograph
mkdir -p "$RUN_DIR/logs/exit_statuses"
mv "$RUN_DIR"/exit_statuses_*.yaml "$RUN_DIR/logs/exit_statuses/" 2>/dev/null || true
```

---

## 9. 相关文档

- 脚本怎么写：`scrpts/README.md`
- 仓库总布局：`file_layout.md`
- SWE-bench 跑数：`swebench_runbook.md`
- 论文实验设计：`experiment_purpose.md`
