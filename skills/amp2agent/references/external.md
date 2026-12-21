# 外部评估 MCP

每个第三方仓库是独立的转换与验收单元。先从论文脚注、环境清单与调用日志确定工具身份。找不到指定版本、授权或原始输出时报告缺口。不得用相似工具或一次回放代替独立验证。

|category|核验的现有汇总量|额外证据|
|---|---|---|
|activity|AMP 分类、MIC 误差或分组结果|标签、数据集、预测/实测、单位与删失|
|safety|溶血与细胞毒性统计|终点定义、阈值出处、缺测及测量条件|
|physicochemical|电荷、疏水性、两亲性汇总|尺度、端基、环境假设、聚合粒度|
|sequence|有效性、唯一性、新颖性、多样性|分母、训练集版本、相似性定义|
|structure|已有结构和 MD 报告统计|结构来源、对齐定义、轨迹与重复单位|

## 两种调用

1. **external**。对每个外部仓库的现有评估汇总函数或结果解析器单独执行 [评估 MCP 流程](../mcp/workflow.md)，完成选择、绑定、测试、运行时验收和打包。只暴露审核过的汇总接口。原生参考留给独立验证者，常规审计通过 MCP 调用。保留上游工具的标准返回格式。为审计提供独立的 stdio 适配入口 `read_evaluation(run_id: str)`，返回下面的结构化字典；直接调用绑定的汇总函数并映射字段，不能读取期望值文件伪造一致。每个服务只接受固定清单中的运行 ID，不把输入拼成命令。检查新输入、未知 ID、版本不符和原生对照，另测一次干净解压后的独立 stdio 调用。服务命令必须来自已审查的本地配置。
2. **replay**。仅有不可重新调用的外部报告时，内置服务器只读回放指定的规范汇总 JSON。记录原始文件与转换映射。它验证传输和内容一致性，不能证明工具重新执行。计划要求 external 时回放将留下待核验项。

本仓库附带[独立计数服务示例](../examples/demo/counts_server.py)和通用回放服务，不自带五类第三方模型、预测器或模拟器。示例只用合成计数验证接口。调用范围不包括生成新肽、按活性或毒性筛选候选或运行模拟。

### 运行环境

随包示例和回执客户端用 `uv run` 读取脚本声明的 `mcp==1.30.0`。如需用 [MCP 验收脚本](../mcp/scripts/verify_mcp_server.py) 在同一解释器里启动这些示例，已验证的组合是 `fastmcp==3.4.16` 与 `mcp==1.30.0`。新转换项目默认采用的 FastMCP 4 要求 MCP SDK 2.x，无法在同一环境导入示例使用的 SDK 1.x 服务接口。保留各项目独立的运行环境，通过 stdio 通信。

## 输入、回执与联动

每次调用对应一个指标。原始输出原样保留，在审计目录下另建规范 JSON，样例见 [external.json](../examples/demo/external.json)。包含 `run_id`、`metric`、`result`（value、unit、population、statistic）和 `tool`。tool 必须有类别、名称、版本或提交、权重版本或摘要、参数和输入 SHA-256。无权重时明确写 not applicable。原始输出路径、原始文件哈希、转换脚本版本、环境、工具日志、退出状态与输入文件由执行证据另存，禁止写入密钥。

计划中的 `external` 以指标键索引，每项为 `{"mode":"external","paper":"原文位置","tool":{...}}`。tool 与样例同形，代表冻结的预期配置。每轮 `external` 同键填回执相对路径，例如 `{"coverage":"round-0/external.receipt.json"}`。同一指标有多个评价器时分别使用不同的指标 ID，每个 ID 绑定一个工具。工具版本、权重、参数、输入摘要或数值偏差会进入纠错分支。核对原始输入清单、失败记录和统计定义，不以“调用成功”作结论。

在仓库根目录运行合成演示，使用新目录避免覆盖回执。

```bash
A=skills/amp2agent
D=$(mktemp -d)
cp "$A/examples/demo/external.json" "$D/independent.json"
cp "$A/examples/demo/external.json" "$D/replay.json"
uv run "$A/scripts/external_mcp.py" collect "$D/independent.json" --server python "$A/examples/demo/counts_server.py"
uv run "$A/scripts/external_mcp.py" collect "$D/replay.json"
```

只启动回放服务器用 `uv run "$A/scripts/external_mcp.py" serve "$D/replay.json"`。collect 限时 60 秒，检查工具清单、真实调用、结构化返回值及原始规范文件哈希，同目录独占写入 `*.receipt.json`。服务端必须输出 MCP structuredContent，SDK 的返回注解可用 `dict[str, object]`。独立服务若有自己的环境，传其解释器绝对路径和入口。客户端按 MCP SDK 的最小环境启动，不向进程透传全部宿主变量。原始期望和返回值必须规范化后严格一致，科学数值容差另在审计中处理。

摘要与回执是可复查记录，不能认证服务身份、报告来源或验证输入文件与服务内部实际读取的内容；需独立查验绑定和原始执行证据。
