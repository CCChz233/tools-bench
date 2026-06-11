# 论文 Baseline 对比实验记录

> 实验工作台：`tools-bench`  
> 主 benchmark：**SWE-bench Verified**（Python，与顶会结构方法公开数字对齐）  
> 辅助 benchmark：**Multi-SWE-bench mini**（本地 C+Go 100 条，用于 **纯 agent 基线** 的多语言扩展；**结构类 CLI 工具目前不接 Multi-SWE**）

---

## 语言与 Benchmark 支持（必读）

**不要**在 Multi-SWE（C/Go 等）上跑 RepoGraph / LocAgent 等 Python 向 tool，也不要把两边的 pass@1 混进同一张主表。下表是 `tools-bench` **当前实际能力**，不是各工具上游的理论上限。

### Benchmark

| Benchmark | 任务语言 | Agent 基线（A0） | 结构 / 图 CLI 工具（A1–A4, E 组） | 说明 |
|-----------|----------|------------------|-----------------------------------|------|
| **SWE-bench Verified** | **仅 Python** | ✅ `scrpts/run_verified_*.sh` 或 `benchctl` | ✅ RepoGraph、LocAgent（`available_cli`） | **主实验**；与顶会公开数字对齐 |
| **Multi-SWE mini** | **多语言**（C、Go、Java、Rust、TS…） | ✅ `scrpts/run_multi_swe_*.sh` | ❌ **不支持**（无 adapter、工具实现也不匹配） | **扩展实验**：只报 mini-swe-agent baseline |

### 工具（`tools-bench` 接入层）

| 工具 | 上游宣称 | **本仓库当前** | 可用 Benchmark | 备注 |
|------|----------|----------------|----------------|------|
| **mini-swe-agent**（无 tool） | 语言无关 | ✅ 任意 Docker 镜像 | Verified、Multi-SWE | 靠 bash 改代码，不依赖 AST |
| **RepoGraph**（adapter） | Python / SWE-bench | **仅 Python** | **仅 Verified** | 容器内 `*.py` AST 扫描；`REPOGRAPH_REPO=/testbed` |
| **LocAgent**（adapter） | 论文偏 Python 图 | **仅 Python** | **仅 Verified** | 索引与 pipeline 按 Verified 实例准备 |
| **Aider RepoMap**（adapter） | 多语言 tree-sitter | **Python / Verified 优先** | Verified | 已接入 `available_cli`；不在 Multi-SWE 使用 |
| **Serena**（待接入） | 多语言 LSP | 待验证 | Verified 优先，Multi-SWE 待定 | MCP → CLI shim 未做 |
| **Codebase-Memory MCP**（待接入） | 100+ 语言 | 待验证 | 扩展实验 | 稳定后再考虑 Multi-SWE |
| **GitNexus**（待接入） | 多语言 | 待验证 | 扩展实验 | 工程对照，非主表 |

### 实验设计含义

```text
主表（论文结论）     → SWE-bench Verified + A0 / A1–A4（Python，工具消融）
扩展表（可选）       → Multi-SWE mini + 仅 A0（多语言，无结构 tool）
禁止                 → Multi-SWE + RepoGraph/LocAgent（当前不支持，且无语义）
```

---

## 实验目标

在 **固定 mini-swe-agent 骨干** 上，对比「仓库结构 / 图 / 语义检索」类 CLI 插件与纯 agent 基线，支撑论文中的：

- **修复率**（pass@1 on SWE-bench Verified）
- **定位效率**（首次命中 gold file / function 的步数、token 消耗）
- **成本**（工具调用次数、预处理时间、额外 token）
- **增量贡献**（相对 RepoGraph、LocAgent 等顶会工作的差异说明）

---

## 工具优先级路线图（最稳一批）

按 **工程风险 × 学术价值 × 与本文题契合度** 排序。优先把「必做」跑通，再扩展 MCP 类对照。

| 优先级 | 工具 / 方法 | 语言（本仓库） | 风险判断 | 为什么选它 | 公开资源 | `tools-bench` 状态 |
|--------|-------------|----------------|----------|------------|----------|-------------------|
| **必做** | **Aider RepoMap** | **Python**（Verified） | 低 | 成熟、轻量、无需复杂服务；适合做 **static repo map** 基线 | [Aider RepoMap 文档](https://aider.chat/docs/repomap.html) · [aider](https://github.com/Aider-AI/aider) | **已接入** `available_cli` · materializer smoke 通过 · @ `5dc9490` |
| **必做** | **RepoGraph** | **Python only** | 低～中 | ICLR 2025；与「仓库图增强 agent」最直接对齐 | [GitHub](https://github.com/ozyyshr/RepoGraph) · [HF 图缓存](https://huggingface.co/datasets/MrZilinXiao/RepoGraph) | **已接入** `available_cli` · 仅 Verified · @ `6c3977d` |
| **必做** | **LocAgent** | **Python only** | 低～中 | ACL 2025 long；function 级定位 baseline | [gersteinlab/LocAgent](https://github.com/gersteinlab/LocAgent) | **已接入** `available_cli` · 仅 Verified · @ `ef17054` |
| **强烈建议** | **Serena** | 多语言（待接） | 低（工程） | IDE-like symbol MCP 对照 | [GitHub](https://github.com/oraios/serena) · [文档](https://oraios.github.io/serena/) | **上游已克隆** @ `1d020b9` · shim 待做 |
| **建议试** | **Codebase-Memory MCP** | 多语言（待接） | 低～中 | repo memory 图谱；扩展 Multi-SWE 的候选 | [GitHub](https://github.com/DeusData/codebase-memory-mcp) | **上游已克隆** @ `359f37c` |
| **建议试** | **GitNexus** | 多语言（待接） | 中 | 工程向 CLI 图谱 | [GitHub](https://github.com/abhigyanpatwari/GitNexus) | **上游已克隆** @ `4f9d595` |

### 优先级小结（审稿叙事）

```text
必做
  Aider RepoMap  → 轻量 static map 下限（「只有摘要、没有图」对照）
  RepoGraph      → 顶会图插件正面比较（ICLR 2025）
  LocAgent       → 顶会定位粒度 / 定位效率对齐（ACL 2025 long）

强烈建议
  Serena         → IDE-like 符号级 MCP 工具（工程强、学术引用弱一档）

建议试（附录 / 扩展实验，不进主结论必押）
  Codebase-Memory MCP → 持久知识图 + 多语言，验证 repo memory 路线
  GitNexus            → 活跃 CLI 图谱产品，不作为顶会强 baseline
```

**明确不做（本阶段）**：AutoCodeRover、CodexGraph、Moatless 等 **完整 agent 系统** 不纳入 `tools-bench` 插件消融；若需要可在 Related Work 引用公开数字，不与 A 组混表。

### 上游源码（已克隆）

六个工具的 upstream 均已放入 `tools/<tool_id>/source/`（浅克隆，带 `.git`）。完整路径与刷新命令见 [tools/README.md](../tools/README.md)。

```text
tools/aider_repomap/source/       → Aider-AI/aider          (RepoMap 在 aider 包内)
tools/repo_graph/source/          → ozyyshr/RepoGraph
tools/loc_agent/source/           → gersteinlab/LocAgent
tools/serena/source/              → oraios/serena
tools/codebase_memory_mcp/source/ → DeusData/codebase-memory-mcp
tools/gitnexus/source/            → abhigyanpatwari/GitNexus
```

---

## 工具类型与接入方式

| 类型 | 代表 | 接入模式 | 说明 |
|------|------|----------|------|
| **Static map** | Aider RepoMap | `available_cli`（host 预生成） | 每 instance 生成一次 repo 摘要，容器内 `repomap show` 类只读命令 |
| **学术图 / 定位 CLI** | RepoGraph、LocAgent | `available_cli`（已实现） | 与 mini-swe-agent bash tool calling 兼容；agent 自主决定是否调用 |
| **MCP 语义工具** | Serena、Codebase-Memory、GitNexus | MCP → **CLI shim**（规划） | mini-swe-agent 仅暴露 `bash` tool，不原生接 MCP；需把常用检索封装成 shell 命令 |

---

## 本工作拟跑的对比组（`mini-swe-agent` 平台）

在 **同一 backbone agent** 上做多组消融，保证差异只在「结构 / 图 / 语义辅助」模块。

### 主实验组（必做，论文主表）

| 编号 | 配置 | 说明 | 脚本 / 入口 |
|------|------|------|-------------|
| **A0** | mini-swe-agent only | 纯 agent 基线 | `scrpts/run_verified_deepseek_v4_{flash,pro}.sh` |
| **A1** | + **Aider RepoMap** | static repo map 摘要 | `TOOLS=aider_repomap` / `aider_repomap_available_cli` |
| **A2** | + **RepoGraph** | `repograph search` / `search_repo` | `scrpts/run_verified_deepseek_v4_{flash,pro}_repograph.sh` |
| **A3** | + **LocAgent** | `locagent locate` | `run-mini.sh tools` + `TOOLS=loc_agent`（待补对称 `scrpts/`） |
| **A4** | + **RepoGraph + LocAgent** | 顶会双工具组合 | `TOOLS=loc_agent,repo_graph` |

> **编号说明**：原 A1/A2/A3（RepoGraph / LocAgent / 组合）顺延为 A2/A3/A4；新增 A1 作为最轻 map 基线，便于解释「图相对 plain map 的增量」。

### 扩展组（强烈建议 / 建议试，附录或扩展表）

| 编号 | 配置 | 优先级 | 说明 |
|------|------|--------|------|
| **E1** | + **Serena**（检索子集 CLI） | 强烈建议 | symbol 级语义检索对照 |
| **E2** | + **Codebase-Memory MCP** | 建议试 | 持久知识图；稳定性验证通过后再考虑并进主表 |
| **E3** | + **GitNexus** | 建议试 | CLI 图谱产品对照；论文中标注为 engineering baseline |

### 可选外部参照（不接入 `available_cli`）

| 编号 | 方法 | 方式 |
|------|------|------|
| **R1** | RepoGraph（完整版图） | 上游 Agentless / SWE-agent 集成，与 A2 轻量 CLI 版区分说明 |

---

## 建议统一的实验设置

| 项 | 建议 |
|----|------|
| Benchmark | SWE-bench Verified **test**（500）或固定子集（如 50 / 100，各组 **同一 id 列表**） |
| 模型 | DeepSeek-V4-Flash / DeepSeek-V4-Pro（与 `scrpts/` 一致） |
| 指标 | pass@1；定位步数；工具调用次数；cost；首次命中 gold file/function |
| 输出目录 | `experiments/swebench_verified/mini_swe_agent/<model>/<run_id>/` |
| 评测 | `scrpts/eval_verified_deepseek_v4_*.sh` → `swebench.harness` |

---

## `tools-bench` 已具备 vs 待办

### 已具备

- [x] mini-swe-agent 原生跑 Verified（`scrpts/run_verified_*.sh`）
- [x] SWE-bench harness 评测（`scrpts/eval_verified_*.sh`）
- [x] RepoGraph / LocAgent 作为 `available_cli`（`benchctl` / `run-mini.sh tools`）
- [x] Multi-SWE mini 本地 C+Go 100 条 agent + eval（`scrpts/run_multi_swe_*.sh`）
- [x] 六个 baseline 工具 **上游 git 克隆**（见 [tools/README.md](../tools/README.md)）

### 待办（按优先级）

**必做**

- [x] 接入 **Aider RepoMap** → `adapters/tools/aider_repomap/` + registry + `available_cli`
- [ ] 重新 smoke **RepoGraph / LocAgent** adapter（上游 2026-06-10 重新 clone 后）
- [x] **A2 +RepoGraph** 对称 `scrpts/`（`run/eval_verified_*_repograph.sh`）
- [ ] 为 **A0 / A3 / A4** 补与 `scrpts/` 风格对称的 Verified 脚本（A0 已有 baseline `scrpts`）
- [ ] 统一 id 列表（如 `verified_50`），保证各组 instance 完全一致
- [ ] 记录 `experiment.json` / `preds.json` / 轨迹，便于算定位指标与工具使用率

**强烈建议**

- [ ] **Serena**：选定 2～3 个检索类 MCP tool，封装为容器内 CLI（如 `serena find-symbol`）
- [ ] smoke：单 instance 验证延迟、依赖（LSP / uv）在 SWE-bench 容器外 host 侧是否可行

**建议试**

- [ ] **Codebase-Memory MCP**：单二进制索引 + `search_graph` 类命令 smoke
- [ ] **GitNexus**：`gitnexus analyze` + 检索 CLI smoke；评估 Node / 索引时间与磁盘

**论文产出**

- [ ] 主表：A0–A4 pass@1 + 成本 + 工具使用率
- [ ] 扩展表 / 附录：E1–E3（若跑通）
- [ ] 诚实说明：CLI 插件版 vs 原文完整系统（尤其 RepoGraph）

---

## 指标与 LocAgent 对齐说明

LocAgent 论文强调 **function 级**定位。若本工作也报「首次命中 gold function 步数」，需：

1. 固定 SWE-bench Verified 子集与 oracle location 定义  
2. 从 `*.traj.json` 解析 agent 何时首次打开/编辑 gold 文件或 gold 函数  
3. 将 **工具 hint 质量**（如 `locagent locate` 输出）与 **实际编辑行为** 分开报告  

Aider RepoMap 更适合报：**首步是否已覆盖 gold file**、map token 体积、相对无 map 的步数节省。

---

## 备注

- **语言边界**：结构类 tool 消融 **只在 SWE-bench Verified（Python）** 上做；Multi-SWE mini 当前 **只跑 A0**，见 [语言与 Benchmark 支持](#语言与-benchmark-支持必读)。  
- **RepoGraph 在 tools-bench 中**为轻量 Python AST CLI，不是上游完整 NetworkX 图 + pickle；论文需区分 A2 与 R1。  
- **MCP 类工具**统一走 **CLI shim**；多语言 tool 接入并验证前，不要接到 Multi-SWE 子集。  
- 本文档随实验进展更新；完成一组实验后在下方打勾。

---

## 实验进度

| Run ID | 配置 | 模型 | 子集 | Agent 完成 | Eval 完成 | pass@1 | 备注 |
|--------|------|------|------|------------|-----------|--------|------|
| | A0 baseline | | | [ ] | [ ] | | |
| | A1 +Aider RepoMap | | | [ ] | [ ] | | adapter/materializer smoke 通过；full smoke 等模型 API |
| | A2 +RepoGraph | | | [ ] | [ ] | | |
| | A3 +LocAgent | | | [ ] | [ ] | | |
| | A4 +RepoGraph+LocAgent | | | [ ] | [ ] | | |
| | E1 +Serena | | | [ ] | [ ] | | 扩展 |
| | E2 +Codebase-Memory | | | [ ] | [ ] | | 扩展 |
| | E3 +GitNexus | | | [ ] | [ ] | | 扩展 |

---

*最后更新：2026-06-11（Aider RepoMap adapter 已接入；服务器 smoke 文档已合并）*
