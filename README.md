# Amp2Agent · 抗菌肽论文复现审计

本分支在 Paper2Agent 上增加 [`$amp2agent`](skills/amp2agent/SKILL.md)。它把论文阅读包、评估代码 MCP、独立外评 MCP 和逐轮对照表整理成单篇论文 Agent。它面向抗菌肽生成与分类论文的**评估复核**，不生成或优化肽序列。

在合成示例里，原文报告 0.80，原生和 MCP 都得到 0.70。封装差为 0，二者与原文的差都为 −0.10。查明计算分子时漏算最后一组后，第二轮才落入预先声明的范围。GPT、Claude 和人工复现独立列示，缺失结果留空。

## 使用

从仓库根目录复制两个完整技能目录到同一个技能根目录。下例是 Codex 的首次安装；Claude Code 改用 `$HOME/.claude/skills`。已有同名安装时先比较并保留本地修改，也可直接让编码 Agent 读取仓库里的 `skills/amp2agent/SKILL.md`。

```bash
dest="$HOME/.agents/skills"
mkdir -p "$dest"
for skill in paper2agent amp2agent; do
  if [ ! -e "$dest/$skill" ]; then cp -R "skills/$skill" "$dest/"; fi
done
```

重启宿主后可这样请求。把路径换成实际材料，没有的历史列可省略。

```text
使用 $amp2agent 审计 paper.pdf、supplement.pdf 和评估仓库 repo/。
原文目标是表 2 指定模型行。已有对照在 gpt.csv、claude.csv 和 manual.csv。
先冻结原文计划，按同一口径对照，记录每轮证据，输出到 study/。
```

- [五维知识入口](skills/amp2agent/SKILL.md)及[文献依据](skills/amp2agent/references/literature.md)。
- [双分支纠错与数据格式](skills/amp2agent/references/audit.md)及 [PepNet 表 1 原值示例](skills/amp2agent/examples/pepnet-table1.json)。缺区间不会默认通过。原文未说明的改动保留探索性标记。
- [五类外部报告与真实 stdio 调用示例](skills/amp2agent/references/external.md)。实际外部工具需对选定仓库逐一适配；内置回放不会被认作独立运行。
- [论文 Agent 交付结构](skills/amp2agent/references/delivery.md)。完整转换需支持子代理的宿主、Git、uv 与相应仓库运行环境。

## 真实论文读表示例

[反馈 GAN 论文表 4 的核验 Agent](skills/amp2agent/examples/fbgan-table4/SKILL.md) 读取原表三个百分数，经原生函数和 stdio MCP 分别复算均值。两者都得到原文的 32.6%。括号内 0.8 是分类器间的标准差，不能直接当作重复实验容差，因此结论保留为 pending。这个示例不涉及重跑 CAMPR4 或作者的生成模型。

```bash
uv run skills/amp2agent/examples/fbgan-table4/demo.py --output "$(mktemp -d)/table4"
```

## 本地验证

```bash
A=skills/amp2agent
python3 "$A/scripts/amp_audit.py" "$A/examples/demo/plan.json" "$A/examples/demo/history.json" --markdown
python3 -m unittest discover -s tests -p 'test_amp_audit.py' -v
uv run tests/test_amp_mcp.py
```

审计脚本仅需 Python 3.11+。退出码 0 表示初始化成功或本计划通过，1 表示报告已生成但未通过，2 表示输入错误。MCP 测试用 uv 安装脚本内指定的 SDK。下面保留通用 Paper2Agent 的说明、示例和原始论文引用。

---

<p align="center">
  <img src="./logo/paper2agent_logo.png" alt="Paper2Agent Logo" width="600px" />
</p>

# Paper2Agent: Reimagining Papers As AI Agents

## 📖 Overview
`Paper2Agent` is a multi-agent AI system that automatically transforms research papers into interactive AI agents with minimal human input. Explore [demos](#-demos) of Paper2Agent-generated agents, or try it yourself at [paper2agent.ai](https://paper2agent.ai).

Paper2Agent coordinates parallel specialist agents to turn scientific papers into reliable MCP servers and skills.

## 🚀 Quick Start

### Basic Usage

The simplest way to use Paper2Agent is to ask your coding agent (Claude Code, Codex, etc.) to install the paper2agent skill, then agentify a paper alongside its code repository.

```text
Read https://github.com/jmiao24/Paper2Agent and install the paper2agent skill
from skills/paper2agent for this coding agent.

Use the paper2agent skill to agentify this paper and its associated files,
alongside its code repository if available. Follow the skill instructions
for the workflow, verification, and final delivery.

Paper and associated files: <PAPER_URL_OR_LOCAL_FILES>
Code repository (if available): <GITHUB_URL_OR_LOCAL_PATH>
Output directory: <PROJECT_DIR>
```

If the skill does not appear after installation, restart your coding agent. For manual installation, see [Installation & Setup](#installation).

See the [skill instructions](skills/paper2agent/SKILL.md) for supported inputs, workflows, and deliverables.

### Advanced Usage

#### Targeted Tasks or Tutorials

Specify the scientific tasks, tutorial title, or source URL to focus on:

```text
Use the paper2agent skill to convert <GITHUB_URL> into MCP tools in <PROJECT_DIR>.
Focus on <TASKS, TUTORIAL_TITLE, or SOURCE_URL>.
```

#### Repository with API Key

Make credentials available through your host's secret mechanism or process environment, then tell the agent the variable name:

```text
Use the paper2agent skill to convert <GITHUB_URL> into MCP tools in <PROJECT_DIR>.
Read the required API key from the environment variable <VARIABLE_NAME>.
```

Credentials stay outside generated code, notebooks, reports, and the delivered ZIP.

### Examples

The examples below use Claude Code's `/paper2agent` invocation. In Codex, replace it with `$paper2agent`.

#### TISSUE Agent

Create an AI agent from the [TISSUE](https://github.com/sunericd/TISSUE) research paper codebase for uncertainty-calibrated single-cell spatial transcriptomics analysis:

```text
/paper2agent Convert https://github.com/sunericd/TISSUE into tested MCP tools in TISSUE_Agent.
```

#### Scanpy Agent for Preprocessing and Clustering

Create an AI agent from the [Scanpy](https://github.com/scverse/scanpy) research paper codebase for single-cell analysis preprocessing and clustering:

```text
/paper2agent Convert https://github.com/scverse/scanpy into tested MCP tools in Scanpy_Agent.
Focus on the "Preprocessing and clustering" tutorial.
```

You can also provide a tutorial URL:

```text
/paper2agent Convert https://github.com/scverse/scanpy into tested MCP tools in Scanpy_Agent.
Focus on https://github.com/scverse/scanpy/blob/main/docs/tutorials/basics/clustering.ipynb.
```

#### AlphaGenome Agent

Create an AI agent from the [AlphaGenome](https://github.com/google-deepmind/alphagenome) research paper codebase for genomic data interpretation:

```text
/paper2agent Convert https://github.com/google-deepmind/alphagenome into tested MCP tools in AlphaGenome_Agent.
Read the API key from the environment variable ALPHAGENOME_API_KEY.
```

<a id="installation"></a>

## ⚙️ Installation & Setup

### Prerequisites

- **Coding-agent host:** A host with skill support, shell access, and parallel subagent spawning enabled. The coordinator launches specialists and fresh verifier agents through the host.
- **Runtime access:** Python and Git, plus any R, native CLI, data, API, or GPU requirements of the selected repository. The skill prepares isolated project environments and records tested versions.

### Manual Installation Steps

To have your coding agent install the skill, use the [Quick Start](#-quick-start) prompt. To install it yourself, follow the steps below.

1. **Clone the Paper2Agent repository**

   ```bash
   git clone https://github.com/jmiao24/Paper2Agent.git
   cd Paper2Agent
   ```

2. **Install the entire skill folder for your host**

   Choose the command for your host. Copy the entire folder, including all subdirectories and supporting files.

   **Claude Code** — personal skill location from the [Claude Code skills documentation](https://code.claude.com/docs/en/skills):

   ```bash
   mkdir -p "$HOME/.claude/skills/paper2agent"
   cp -R skills/paper2agent/. "$HOME/.claude/skills/paper2agent/"
   ```

   **Codex** — personal skill location from the [official OpenAI skills documentation](https://learn.chatgpt.com/docs/build-skills):

   ```bash
   mkdir -p "$HOME/.agents/skills/paper2agent"
   cp -R skills/paper2agent/. "$HOME/.agents/skills/paper2agent/"
   ```

3. **Start your coding agent in your analysis workspace**

   Open Claude Code or Codex in the directory where you want to work, then use the [Quick Start](#-quick-start) prompt. If the skill does not appear, restart the coding agent. The skill installs the generated server's dependencies in its project environment during conversion.

## 🤖 How to Create a Paper Agent?

Connect the generated Paper MCP server to an AI coding agent, such as [Claude Code](https://www.anthropic.com/claude-code), Codex, or the [Google Gemini CLI](https://google-gemini.github.io/gemini-cli/), to use its scientific tools in conversation.

### Connect a Generated Local MCP Server

Extract the delivered ZIP and follow its `USAGE.md` to install dependencies and configure your MCP client. The instructions include the tested interpreter, server entry point, required environment variables, and supported platforms.

To have the coding agent configure the connection, explicitly request it after conversion:

```text
Connect the generated MCP server to my coding-agent client using its USAGE.md.
```

### Connect a Remote MCP Server Hosted on Hugging Face

You can also use an existing server from [Connectable Paper MCP Servers](#-connectable-paper-mcp-servers). Open the hosted service's instructions for its MCP endpoint, transport, and authentication requirements.

For an HTTP endpoint in Claude Code, follow the [MCP connection documentation](https://code.claude.com/docs/en/mcp):

```bash
claude mcp add --transport http <MCP_NAME> <MCP_ENDPOINT_URL>
```

For example, the [hosted AlphaGenome MCP server](https://Paper2Agent-alphagenome-mcp.hf.space) can provide tools for genomic data interpretation. Once connected, you can input a query like:

```text
Analyze heart gene expression data with AlphaGenome MCP to identify the causal gene
for the variant chr11:116837649:T>G, associated with Hypoalphalipoproteinemia.
```

### Verification

In Claude Code, check the server's connection status with:

```bash
claude mcp list
```

Or use `/mcp` inside Claude Code. A successful connection should appear in the server list; use a tool call to confirm the scientific workflow works with your inputs. The screenshot below shows the AlphaGenome MCP server connected in Claude Code.

<img width="620" alt="Claude Code showing the AlphaGenome MCP server connected" src="assets/claude-code-mcp.png" />

## 🎬 Demos
Below, we showcase demos of AI agents created by Paper2Agent, illustrating how each agent applies the tools from its source paper to tackle scientific tasks.
### 🧬 AlphaGenome Agent for Genomic Data Interpretation
Example query:
```
Analyze heart gene expression data with AlphaGenome MCP to identify the causal gene
for the variant chr11:116837649:T>G, associated with Hypoalphalipoproteinemia.
```

https://github.com/user-attachments/assets/34aad25b-42b3-4feb-b418-db31066e7f7b

### 🗺️ TISSUE Agent for Uncertainty-Aware Spatial Transcriptomics Analysis
Example query:
```
Calculate the 95% prediction interval for the spatial gene expression prediction of gene Acta2 using TISSUE MCP.

This is my data:
Spatial count matrix: Spatial_count.txt
Spatial locations: Locations.txt
scRNA-seq count matrix: scRNA_count.txt
```

https://github.com/user-attachments/assets/2c8f6368-fa99-4e6e-b7b5-acc12f741655

### 🧫 Scanpy Agent for Single-Cell Data Preprocessing
Example query:
```
Use Scanpy MCP to preprocess and cluster the single-cell dataset pbmc_all.h5ad.
```

## 🔗 Connectable Paper MCP Servers
* AlphaGenome: https://Paper2Agent-alphagenome-mcp.hf.space
* Scanpy: https://Paper2Agent-scanpy-mcp.hf.space
* TISSUE: https://Paper2Agent-tissue-mcp.hf.space

## 📚 Citation
```
@article{miao2026paper2agent,
  title={Reimagining research papers as interactive and reliable {AI} agents},
  author={Miao, Jiacheng and Davis, Joe R. and Zhang, Yaohui and Pritchard, Jonathan K. and Zou, James},
  journal={Nature},
  year={2026},
  doi={10.1038/s41586-026-11044-y},
  url={https://www.nature.com/articles/s41586-026-11044-y}
}
```

