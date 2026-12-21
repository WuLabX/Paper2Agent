# 论文 Agent 交付

在 `dist/<project>-agent/` 内建立独立入口 `SKILL.md`，按下列结构填入经核实的论文专属内容。目录名、入口名和工具名用实际交付值。不要在已经严格验证的论文包内增删文件。

```text
<project>-agent/
  SKILL.md
  skill/<identifier>-paper/
  mcp/<repository>-mcp/
  external/<tool>-mcp/
  audit/comparison.md
  audit/scope.md
```

入口模板如下。替换占位符，移除未交付工具的链接并在 scope 中解释。

```markdown
---
name: <project>-agent
description: 查询 <论文题目与版本> 的指标出处、评估口径与复现偏差。
---

先阅读 audit/scope.md。原文问题按 skill/<identifier>-paper/SKILL.md 查阅，引用页、表、行、单位和统计对象。
对照问题使用 audit/comparison.md。分别回答论文原值差、封装差和外部验证范围。
需要重新核验汇总时按 mcp/<repository>-mcp/USAGE.md 调用 <已验收工具>。
第三方结果按 external/<tool>-mcp/USAGE.md 调用 <已验收汇总接口>，标明独立执行或历史回放。
没有证据的条件明确写未知。不得将探索性结果表述为按原文复现。
```

scope 写明 DOI、版本、数据来源、主指标与范围依据、证据短编号、各轮改动及限制。只交付经审查可分享的对照摘要。原始 PDF、补丁、凭据、原始日志、未获授权的数据及完整证据目录留在工作区。保留上游 ZIP 与严格验证报告。按各组件原有规则验证，解压复测后比对文件哈希。检查入口的所有相对链接。

最后用三个问题验收。原文主指标位于哪行，单位和分母是什么？原生和 MCP 一致时是否仍可能偏离原文？哪个外评器真正运行，哪个只回放？核对每个答案与证据。若仅有论文、缺少仓库或外部验证被阻塞，交付已完成部分并标为 partial。
