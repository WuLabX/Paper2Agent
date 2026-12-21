---
name: fbgan-table4
description: 核对 Zervou 等人反馈 GAN 生成论文表 4 的 FBGAN 行，解释分类器均值、标准差和复现边界。
---

依据 [Zervou 等，2024，表 4](https://doi.org/10.3390/ijms25105506) 及 [PMC 原表](https://pmc.ncbi.nlm.nih.gov/articles/PMC11122239/table/ijms-25-05506-t004/)，只回答已发表汇总数字的问题。原表 FBGAN 行的 RF、SVM、ANN 分别为 33.5%、31.4%、32.9%，作者列出的平均为 32.6%，括号内为标准差 0.8。保留原表报告精度，不能从四舍五入的三列唯一重建未舍入数据或推断波动范围。

在本目录用 `uv run demo.py --output <新目录>` 生成审计证据。需保留 Amp2Agent 原有目录结构。客户端先调用本地汇总函数，再启动独立 stdio 进程调用同一函数。用 `uv run demo.py --serve` 单独提供工具 `read_evaluation`，参数为 `{"run_id":"table4-check"}`。

对照 `comparison.md` 与 `audit.json`。外部汇总服务和 MCP 列使用同一次调用，不能作为两次独立实验。这里只验证表内算术与 MCP 传输，没有调用 CAMPR4、重新生成样本或运行作者模型。没有独立重复区间，审计应为 pending，演示命令退出码 0 仅表示成功验证了这一预期。该示例是单表核验，不是整篇论文的严格阅读包或完整复现。
