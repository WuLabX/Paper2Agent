# Amp2Agent · 抗菌肽论文复现审计

[Amp2Agent](skills/amp2agent/SKILL.md) 将抗菌肽生成与分类论文整理成可查询的论文 Agent。它从原文提取指标，验证评估代码与 MCP 的一致性，再将每次运行与论文原值逐项对照。交付物包括论文阅读包、经验证的评估 MCP 和逐轮对照报告。范围限于已有结果的复核，不生成或优化肽序列。

在合成示例里，原文报告 0.80，原生和 MCP 都得到 0.70。封装差为 0，二者与原文的差都为 −0.10。查明计算分子时漏算最后一组后，第二轮才落入预先声明的范围。GPT、Claude 和人工复现独立列示，缺失结果留空。

## 使用

仓库只提供一个技能，入口为 [skills/amp2agent/SKILL.md](skills/amp2agent/SKILL.md)。可以让编码 Agent 直接读取这个文件。要在其他项目中使用，请从本分支的仓库根目录执行以下首次安装命令。Codex 使用 `$HOME/.agents/skills`，Claude Code 使用 `$HOME/.claude/skills`。

```bash
dest="$HOME/.agents/skills"
mkdir -p "$dest"
if [ -e "$dest/amp2agent" ] || [ -L "$dest/amp2agent" ]; then
  diff -qr -x __pycache__ skills/amp2agent "$dest/amp2agent"
else
  cp -R skills/amp2agent "$dest/"
fi
```

以上命令遇到已有安装时只比较差异，保留本地修改。重启宿主后可这样请求。把路径换成实际材料，没有的历史列可省略。

```text
使用 $amp2agent 审计 paper.pdf、supplement.pdf 和评估仓库 repo/。
原文目标是表 2 指定模型行。已有对照在 gpt.csv、claude.csv 和 manual.csv。
先冻结原文计划，按同一口径对照，记录每轮证据，输出到 study/。
```

- [论文阅读流程](skills/amp2agent/reading/workflow.md)与[评估 MCP 流程](skills/amp2agent/mcp/workflow.md)。
- [五维知识入口](skills/amp2agent/SKILL.md)及[文献依据](skills/amp2agent/references/literature.md)。
- [双分支纠错与数据格式](skills/amp2agent/references/audit.md)及 [PepNet 表 1 原值示例](skills/amp2agent/examples/pepnet-table1.json)。缺区间不会默认通过。原文未说明的改动保留探索性标记。
- [五类外部报告与真实 stdio 调用示例](skills/amp2agent/references/external.md)。实际外部工具需对选定仓库逐一适配；内置回放不会被认作独立运行。
- [论文 Agent 交付结构](skills/amp2agent/references/delivery.md)。完整转换需支持子代理的宿主、Git、uv 与相应仓库运行环境。

## 真实论文读表示例

[反馈 GAN 论文表 4 核验示例](skills/amp2agent/examples/fbgan-table4/README.md) 读取原表三个百分数，经原生函数和 stdio MCP 分别复算均值。两者都得到原文的 32.6%。括号内 0.8 是分类器间的标准差，不能直接当作重复实验容差，因此结论保留为 pending。这个示例不涉及重跑 CAMPR4 或作者的生成模型。

```bash
uv run skills/amp2agent/examples/fbgan-table4/demo.py --output "$(mktemp -d)/table4"
```

## 本地验证

```bash
A=skills/amp2agent
python3 "$A/scripts/amp_audit.py" "$A/examples/demo/plan.json" "$A/examples/demo/history.json" --markdown
python3 -m unittest discover -s tests -v
uv run "$A/reading/scripts/test_paper_bundle.py"
```

审计脚本仅需 Python 3.11+。退出码 0 表示初始化成功或本计划通过，1 表示报告已生成但未通过，2 表示输入错误。MCP 测试用 uv 安装脚本内指定的 SDK。

## 交付与连接

解压交付的 MCP 压缩包，根据包内 `USAGE.md` 安装依赖并配置本地客户端。需要连接已部署的远程服务时，可查看 `bash scripts/connect_remote_mcp.sh --help`，按服务提供的端点与认证方式操作。完成连接后用已核对的样例实际调用，检查返回值和原始记录。

## 许可与方法来源

代码遵循 [MIT 许可证](LICENSE)。论文阅读和工具封装流程参考 Miao 等的 [Reimagining research papers as interactive and reliable AI agents](https://doi.org/10.1038/s41586-026-11044-y)。抗菌肽领域知识的来源和核对层级见[文献索引](skills/amp2agent/references/sources.tsv)。
