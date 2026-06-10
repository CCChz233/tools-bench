# Tool adapters (`adapters/tools/`)

## 两层配置（与 `swebench.yaml` 统一）

| 层 | 文件 | 作用 |
|----|------|------|
| **Agent 模板** | `adapters/mini_swe_agent/config/benchmarks/swebench_tools.yaml` | 与上游 `swebench.yaml` 同结构；在 `<instructions>` 里用 Jinja `{{ available_cli_tools }}` 渲染工具区 |
| **每个工具的正文** | `adapters/tools/<tool_id>/agent_instructions.md` | 只写该工具的命令 / 何时用 / 示例（Markdown 正文） |

materialize 时：

1. 读取 registry + 各工具 `agent_instructions.md`
2. 拼成 `available_cli_tools` 字符串（`### ToolName` 分段）
3. 写入 dataset 字段 `available_cli_tools`（**不再** append 到 `problem_statement`）
4. `mini-extra` 使用 `swebench_tools.yaml`，`agent.run(task, available_cli_tools=...)`

A0 baseline 仍用上游 `swebench.yaml`，无工具字段。

## 新增工具 checklist

1. `adapters/tools/<tool_id>/agent_instructions.md`
2. `adapters/registry/tools/<tool_id>.json`（含 `agent_instructions` 路径）
3. `materialize_available_cli_tools.py` → `tool_defs()` 注册运行时逻辑
4. `adapters/registry/toolsets/*_available_cli.json` + `run-mini.sh` 的 `TOOLS` 映射

`agent_instructions.md` 只写工具正文；外壳（Overview、Workflow、Submission）由 `swebench_tools.yaml` 统一维护。
