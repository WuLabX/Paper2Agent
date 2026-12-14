# Paper2AMP｜抗菌肽五维复现知识体系

**核心问题**　人工与 Agent 可能使用同一份评估脚本。两者结果接近，只能说明执行一致。检验论文复现程度，先锁定同一张表、同一行、同一统计对象和同一评估阶段。

## 五个独立知识分册

- [01　任务与输出｜抗菌肽的“阳性”到底指什么](knowledge/01-task.md)
- [02　表示与粒度｜从生物分子到模型张量](knowledge/02-representation.md)
- [03　建模与解释｜模型学到了什么，论文证明了什么](knowledge/03-mechanism.md)
- [04　训练与优化｜数据划分、学习目标与泛化证据](knowledge/04-training.md)
- [05　领域约束｜有效性、新颖性、选择性与安全性](knowledge/05-constraints.md)

各分册的数值算例均为教学示例。文末列出研究背景和作者项目，通用方法解释与复核建议为项目整理。

## 五维检查表

|维度|文献和项目中的差异|必须核对的证据|
|---|---|---|
|任务与输出 task|抗菌、抗真菌可有独立标签 [1]。生成数量、模型预测阳性数和实测阳性数对应不同问题 [2,3]。|记录终点、对象、单位和证据类型。MIC 是浓度读数，不能当作分类概率。按菌株记录的观测不能直接当作独立肽数。|
|表示与粒度 representation|AMP-SEMiner 提供残基级定位 [4]。ESM 支持逐位表示与全序列汇总 [5,6]。|分清残基、片段、成熟肽与前体。记录片段映射和去重键。多段来自同一前体时，同时报告片段数和独立来源数。|
|建模与解释 mechanism|从已有序列中识别候选 [7]、对照参考输入生成 [3]、无参考生成以及对候选再评分 [8] 的统计总体各异。|给每张表标记阶段和模型角色。归因分数描述模型判断，不能充当实测机制证据。独立记录生成器和评估器来源。|
|训练与优化 training|预训练、微调与直接加载发布权重是不同的复现范围 [1,2,8]。示例数据和正式测试集可能分开发布 [4,7]。|记录权重版本、数据快照、拆分单位与重复运行。检查相同肽、同源簇和同一前体是否跨集合。只跑推理时标为推理复核。|
|领域约束 constraints|短肽数据有明确的收录范围 [3,7]。天然来源、合成候选与结构修饰影响样本身份。抗菌、溶血和细胞毒性需独立计数 [9,10]。|保留末端修饰、环化与非标准残基标记。记录有效性规则、去重顺序、新颖性参照库版本。安全性未测记为缺失。|

## 初步定位偏差

1. **阳性率不同**　先对齐评估器版本、判定规则和分母。示例中共 100 条记录、80 条有效、40 条预测阳性。按全部记录算为 40%，按有效记录算为 50%。这 10 个百分点可完全来自分母。
2. **新颖性不同**　核对比较库是训练集还是外部库，比较依据是完全重复还是相似簇。库版本缺失时，保留两组原值并标记不可比。
3. **结果接近但证据不同**　若论文给出实测比例，日志只有预测比例，即使两者相等，也进入纠错分支。核对标签来源，缺少原始记录时停止。
4. **结果仍超差**　同口径重算后仍超出事先约定的容差，保留差异。重复实验按独立运行汇总，不能将多次输出合并后冒充独立重复。

## 文献依据与查阅范围

在线筛查了 [2026](https://github.com/ruihan-dong/Awesome-AMP-Design)、[2025](https://github.com/ruihan-dong/Awesome-AMP-Design/blob/main/2025.md)、[早期目录](https://github.com/ruihan-dong/Awesome-AMP-Design/blob/main/before2025.md) 和 [交叉索引](https://github.com/gc-js/papers-for-AMP-using-Deeplearning)。下列为正式期刊论文，链接指向论文或作者项目。1–8 核对了项目说明，9–10 仅核对题录。未批量核对期刊全文。五维划分和纠错规则是本项目的综合设计。

1. [DLFea4AMPGen](https://github.com/hgao12345/DLFea4AMPGen) · Nature Communications，2025。区分多个终点及归因结果。
2. [Discovery of antimicrobial peptides with notable antibacterial potency by an LLM-based foundation model](https://doi.org/10.1126/sciadv.ads8932) · Science Advances，2025。[作者项目](https://github.com/jkwang93/AMP-Designer)区分预训练模型与生成阶段。
3. [HydrAMP](https://doi.org/10.1038/s41467-023-36994-z) · Nature Communications，2023。[项目说明](https://github.com/szczurek-lab/HydrAMP)列出短肽数据及不同输入模式。
4. [Unveiling the evolution of antimicrobial peptides in gut microbes via foundation model-powered framework](https://github.com/zjlab-BioGene/AMP-SEMiner) · Cell Reports，2025。残基定位与示例数据。
5. [Biological structure and function emerge from scaling unsupervised learning to 250 million protein sequences](https://doi.org/10.1073/pnas.2016239118) · PNAS，2021。蛋白表示基础。
6. [Evolutionary-scale prediction of atomic-level protein structure with a language model](https://doi.org/10.1126/science.ade2574) · Science，2023。[ESM 项目](https://github.com/facebookresearch/esm)提供表示层级说明。5–6 为通用方法依据。
7. [Identification of antimicrobial peptides from the human gut microbiome using deep learning](https://doi.org/10.1038/s41587-022-01226-0) · Nature Biotechnology，2022。[测试集说明](https://github.com/mayuefine/c_AMPs-prediction)。
8. [Artificial intelligence using a latent diffusion model enables the generation of diverse and potent antimicrobial peptides](https://github.com/Wangyj2023/PepDiffusion) · Science Advances，2025。区分训练阶段与输出阶段。
9. Antimicrobial peptides: structure, functions and translational applications · Nature Reviews Microbiology，2025。结构与功能综述线索。
10. Deep mutational scanning and machine learning for the analysis of antimicrobial-peptide features driving membrane selectivity · Nature Biomedical Engineering，2024。选择性评价线索。
