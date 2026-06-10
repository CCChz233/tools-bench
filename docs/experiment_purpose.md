# 实验目的与设计原则

> 本文档说明 `tools-bench` 上这批实验**为什么要做、要做到什么**。  
> 具体 baseline 列表、优先级、跑数进度见 [paper_baseline_comparison.md](paper_baseline_comparison.md)。

---

## 我们要解决什么问题

近年来出现多条「结构感知 / 图增强 / 仓库记忆」的软件工程智能体路线（RepoGraph、LocAgent、Aider RepoMap、各类 MCP 代码图工具等），但：

- 各工作 **agent 框架不同**（SWE-agent、Agentless、IDE MCP、自研 pipeline…）
- **评测设置不一致**（模型、子集、是否用工具各不相同）
- 很难回答：**在相同 agent 下，多一个结构工具到底能带来多少收益？**

我们的目标是：在 **统一的 agent 骨干** 上，用 **可复现的对照实验**，量化「结构 / 图 / 语义辅助」对 issue 修复的价值，并支撑顶会论文中的 **增量贡献** 论述。

---

## 核心思路

### 1. 固定 agent，只改工具

**骨干 agent 统一为 [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent)**：

- 在 Docker 里用 bash 交互改代码（native **bash tool calling**）
- 输出轨迹（`*.traj.json`）和 patch（`preds.json`）
- 用官方 harness 评测 pass@1

**变量是「有没有、有哪些 CLI 工具」**：

```text
mini-swe-agent only              ← baseline
mini-swe-agent  + Aider RepoMap                  ← static map 下限（必做）
mini-swe-agent  + RepoGraph CLI                  ← ICLR 2025 图插件（必做）
mini-swe-agent  + LocAgent CLI                   ← ACL 2025 定位（必做）

mini-swe-agent  + Serena（扩展）                 ← IDE-like symbol MCP（强烈建议）
mini-swe-agent  + Codebase-Memory MCP（扩展）    ← repo memory 图谱（建议试）
mini-swe-agent  + GitNexus（扩展）               ← 工程向 CLI 图谱（建议试）
```

这样对比的是 **工具带来的增益**，而不是换一整套 agent 框架。

### 2. 结构类方法 → CLI 插件

我们把适合插件化的方法改造成 **容器内可调用的 CLI**，通过 `available_cli` 模式挂进 mini-swe-agent：

| 工具 | 容器内命令（示例） | 作用 |
|------|-------------------|------|
| Aider RepoMap | `repomap show`（规划） | 仓库级静态摘要：类、函数、签名 |
| RepoGraph | `repograph search <term>` | Python 符号 definitions + references |
| LocAgent | `locagent locate` | 根据 issue 预测 file / module / entity |
| Serena 等 MCP | `serena …` / `cbm …`（规划，CLI shim） | 符号级语义检索、图查询 |

Agent 在 prompt 里被告知有这些命令可用；**是否调用、何时调用** 由模型自己决定（可从轨迹分析工具使用率）。

**MCP 原生工具**（Serena、Codebase-Memory、GitNexus）不直接改 mini-swe-agent 的 tool schema，而是封装成 **bash 可调用命令**，与 A0 保持同一接口。

**完整修复 agent**（如 AutoCodeRover、Moatless）**不在本阶段纳入**；若需要仅在 Related Work 引用公开数字。

### 3. 主战场是 SWE-bench Verified（Python）

| Benchmark | 语言 | 角色 | 结构 / 图 CLI 工具 |
|-----------|------|------|-------------------|
| **SWE-bench Verified** | **仅 Python** | **主实验**；A0–A4 工具消融、与 RepoGraph / LocAgent 对齐 | ✅ RepoGraph、LocAgent 等 |
| **Multi-SWE-bench mini** | **多语言**（C、Go、Java…） | **扩展**；仅 **A0 纯 agent** 基线 | ❌ **当前不支持**（工具实现与 adapter 均面向 Python / Verified） |

完整矩阵见 [paper_baseline_comparison.md — 语言与 Benchmark 支持](paper_baseline_comparison.md#语言与-benchmark-支持必读)。

**切勿**在 Multi-SWE（如本地 C+Go 100 条）上挂 RepoGraph / LocAgent：adapter 只注册 `swebench_verified`，且 RepoGraph 容器内只扫 `*.py`。

### 4. 实验台要简单

- 脚本集中在 `scrpts/`，风格与 `run_verified_deepseek_v4_flash.sh` 一致：**环境变量 + 一条命令**
- 输出目录按 benchmark 区分，例如：
  - `experiments/swebench_verified/mini_swe_agent/<model>/<run_id>/`
  - `experiments/multi_swe_mini/mini_swe_agent/<model>/<run_id>/`
- Agent 推理与 harness 评测分两步（`run_*.sh` → `eval_*.sh`）

---

## 论文上要回答什么

1. **修复率**：相对 A0，加各类结构工具后 pass@1 提升多少？  
2. **定位效率**：是否更快命中 gold file / gold function？（与 LocAgent 等指标对齐）  
3. **成本**：多用了多少 token、工具调用、预处理时间？  
4. **相对顶会工作的位置**：RepoGraph（ICLR 2025）、LocAgent（ACL 2025）上的 **差异与增量**；Aider RepoMap 作为轻量 map 下限。  
5. **（扩展）工程工具对照**：Serena / Codebase-Memory / GitNexus 是否带来可测增益，还是仅产品特性？

工具优先级与风险判断见 [paper_baseline_comparison.md](paper_baseline_comparison.md#工具优先级路线图最稳一批)。

---

## 我们在 `tools-bench` 里已经有什么

```text
agents/mini_swe_agent/          # 统一骨干 agent
tools/aider_repomap/source/     # Aider（含 RepoMap）上游
tools/repo_graph/source/        # RepoGraph 上游
tools/loc_agent/source/         # LocAgent 上游
tools/serena/source/            # Serena MCP 上游
tools/codebase_memory_mcp/source/
tools/gitnexus/source/
adapters/tools/{repo_graph,loc_agent}/  # 已接入的 CLI 适配
adapters/                       # mini-swe-agent × benchmark 胶水层
scrpts/                         # 一键跑数脚本
evals/                          # harness 输入输出
experiments/                    # 轨迹与 preds
```

上游克隆清单与 commit pin 见 [tools/README.md](../tools/README.md)。

当前接入状态（摘要）：

| 能力 | 状态 |
|------|------|
| Verified + mini-swe-agent baseline（A0） | ✅ `scrpts/run_verified_*.sh` |
| Verified + RepoGraph / LocAgent（A2/A3/A4） | ✅ `run-mini.sh tools` / `benchctl`（`scrpts` 对称脚本待补） |
| 六工具上游 git clone | ✅ `tools/*/source/`（2026-06-10） |
| Aider RepoMap（A1） | ⏳ 上游就绪 · adapter / `available_cli` 待做 |
| Serena / Codebase-Memory / GitNexus（E1–E3） | ⏳ 上游就绪 · MCP → CLI shim 待做 |
| Multi-SWE mini agent + eval | ✅ `scrpts/run_multi_swe_*.sh` |

---

## 设计上的诚实边界（写进论文实验设置）

1. **CLI 版 ≠ 原文完整系统**  
   例如当前 RepoGraph 适配是容器内 AST 搜索，不是 ICLR 论文中完整的预构建 NetworkX 图 + Agentless 全流程。

2. **工具使用是 agent 自主决策**  
   需报告工具调用次数 / 比例，避免「挂了工具但从未使用」仍声称有增益。

3. **插件消融 vs 完整系统**  
   - 主表：mini-swe-agent ± CLI（A0–A4，公平消融）  
   - 附录 / 引用：RepoGraph 原文 pipeline、工程向 MCP 工具（E 组）

4. **学术强 baseline vs 工程对照**  
   RepoGraph、LocAgent、Aider RepoMap 进主叙事；Serena 可作强工程对照；Codebase-Memory、GitNexus 论文地位较弱，默认放扩展实验。

5. **语言与 Benchmark 不匹配时不硬接**  
   已接入的 RepoGraph / LocAgent **仅 Python + Verified**；Multi-SWE 只用于无 tool 的多语言 agent 基线，直到多语言 tool adapter 明确就绪。

---

## 成功标准（怎样算这套实验「做成了」）

- [ ] 同一 Verified 子集上，**A0 / A2 / A3 / A4** 均跑完 agent + harness（**A1** RepoMap 接入后一并完成）
- [ ] 有 pass@1、成本、工具使用率、（可选）定位步数对比表  
- [ ] 轨迹可复现，目录与脚本文档化  
- [ ] 论文中能清晰回答：「和 RepoGraph / LocAgent 比，我们强在哪、为何不是简单重复」  
- [ ] （可选）E1–E3 至少一组 smoke，决定是否写进附录  

---

## 相关文档

| 文档 | 内容 |
|------|------|
| [paper_baseline_comparison.md](paper_baseline_comparison.md) | 工具优先级、对比组 A/E、实验进度表 |
| [native_mini_swe_agent.md](native_mini_swe_agent.md) | 原生 mini-swe-agent 用法 |
| [swebench_runbook.md](swebench_runbook.md) | `benchctl` 平台跑 Verified |
| [file_layout.md](file_layout.md) | 目录与输出路径约定 |
| [../tools/README.md](../tools/README.md) | 工具上游克隆路径与 refresh 命令 |

---

*最后更新：2026-06-10（上游六仓已克隆；补充语言 / Benchmark 支持说明）*
