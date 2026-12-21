# 知识库的来源与边界

[来源索引](sources.tsv) 逐项给出题名、链接、核对层级和可用的 PMCID。共 38 条，其中 18 篇核对了 PMC 开放全文中的有关章节或表格，12 条参考 Europe PMC 摘要，其余 8 条为题录或方法入口。知识文件中的审计步骤与合成例子是项目建议。所有目标论文的数字、范围和条件仍需从目标原文及补充材料独立提取。

## 检索记录

以 BioGenies 的 [peptide-prediction-list](https://github.com/BioGenies/peptide-prediction-list/tree/3b2b9817ac995ef537f4a437cd04f66ded90cbd3)、[多肽文献目录](https://github.com/qianrong0709/awesome-peptide-design/tree/7957e85be06dcf8466912b43b158a5b976116f0d) 和 [AMP 论文目录](https://github.com/ruihan-dong/Awesome-AMP-Design/tree/c72190528adf4f02b56eec22b9a9eee0615bfa9d) 寻找题名。用 Europe PMC REST search（format=json、resultType=core、pageSize=60）按下列关键词组合查首批记录，补充定向 DOI 查询。每个词组在题名或摘要字段独立检索，末行按题名检索。

|基础词组|附加条件|本次取回|
|---|---|---:|
|antimicrobial peptide|(evaluation OR benchmarking) AND (negative OR MIC OR generation)|60|
|antimicrobial peptides|(physicochemical OR embedding) AND (representation OR classification)|50|
|antimicrobial peptides|interpretability OR explainable OR generative model|51|
|antimicrobial peptides|(multi-task OR transfer learning OR feedback OR fine-tuning) AND (learning OR language model)|44|
|antimicrobial peptide|(hemolysis OR cytotoxicity OR sequence identity OR homology) AND (prediction OR benchmark)|60|
|antimicrobial peptides|benchmark|60|
|antimicrobial peptides|activity testing OR susceptibility testing OR minimal inhibitory OR hemolytic activity OR reproducibility|16|

七组结果按 DOI（无 DOI 时按记录 ID）去重得 295 条，加入首轮定向 DOI 查询后为 318 条。另查 SHAP、图网络、zero-shot 和模拟统计方法，用 Crossref 与会议或预印本页面核对部分题录。PMC 开放 JATS 文本按 PMCID 查找，对照表头、脚注、方法和结果位置。优先选能解释统计口径差异、提供对照任务或说明方法边界的资料。未把第三方目录评论用作结果证据。

这是围绕复现偏差的定向检索，未逐篇阅读全文，未做系统综述或荟萃分析。检索排名和数据库会变化。后续更新需保留旧版知识、记录新增 DOI 与来源层级，纠正版本和预印本分开标注。
