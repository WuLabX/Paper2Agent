# 3 · 建模、解释与生成机制 / model

给论文的每个组件标注角色（生成、表征、训练反馈、外部评价、解释或统计）。同一个网络兼任多个角色时保留共享权重关系。按论文版本、代码入口和实际加载日志三方核对，不能从仓库目录名推断本次运行的模型。

## 判别式模型与解释

- CNN 局部特征、RNN/LSTM 顺序信息、Transformer 上下文表示与图/几何编码的对象不同。核对分类头、输出维度、集成成员和推理状态。[AMP Scanner，§2.2–2.4](https://doi.org/10.1093/bioinformatics/bty179) 在同一模型中使用卷积、池化与 LSTM。[PepNet，表 1 和消融研究](https://doi.org/10.1038/s42003-024-06911-1) 有多个版本，消融行不能作为完整模型基线。[TP-LMMSG](https://doi.org/10.1093/bib/bbae308) 提供图表示背景，图节点、边及结构来源需单独核实。
- **梯度归因**记录目标输出（logit 或概率）、参考输入、符号和归约轴。[Integrated Gradients](https://proceedings.mlr.press/v70/sundararajan17a.html) 依赖基线；不同基线下不能直接比较绝对总量。**掩码或扰动**记录替换语义、位置映射与比较范围，缺失值和删除位置可能改变长度。
- **代理解释与 SHAP** 分开记录解释器、局部邻域或背景分布、特征分组、输出尺度、局部到全局的聚合。[LIME](https://doi.org/10.1145/2939672.2939778)、[SHAP](https://arxiv.org/abs/1705.07874) 和 [DLFea4AMPGen](https://doi.org/10.1038/s41467-025-64378-y) 可用于辨认方法。带符号均值可能相消，绝对值均值不能回答方向问题。注意力热图和归因都不能单独证明生物机制，参见 [Jain & Wallace](https://doi.org/10.18653/v1/N19-1357)。

## 生成论文的结果归属

|方法|必须区分的已报告结果|可追溯的参照|
|---|---|---|
|VAE、条件 VAE|重构评估、模板类似物、独立生成；不同条件下的样本母体|[HydrAMP，Generation modes of peptides](https://doi.org/10.1038/s41467-023-36994-z)|
|GAN、条件 GAN|判别器表现、训练内反馈、生成集合的独立外评|[Multi-CGAN](https://doi.org/10.1021/acs.jcim.3c01881)、[反馈 GAN，表 2–4](https://doi.org/10.3390/ijms25105506)|
|扩散模型|报告对象是潜表示、解码后集合还是经选择子集；分清分布统计和子集测量|[潜空间扩散，表 1](https://doi.org/10.1126/sciadv.adp7171)、[AMPGen，Analysis of peptides sequence property](https://doi.org/10.1038/s42003-025-08282-7)|
|流匹配|序列恢复、结构恢复、全原子或构象层面的指标。不能从结构指标推出 AMP 活性|[Flow Matching](https://arxiv.org/abs/2210.02747)、[PepFlow，通用肽方法背景](https://proceedings.mlr.press/v235/li24o.html)|
|蛋白质语言模型|冻结表示、微调后的任务头与独立生成模型。多个组件可能共享同一底座|[ProT-Diff](https://doi.org/10.1002/advs.202406305)、[PepNet](https://doi.org/10.1038/s42003-024-06911-1)|

**判读规则。** 对随机集合核对统计单位、独立批次数和报告的离散量。相同输入的封装测试与跨批次分布复现分开记录。训练反馈模型参与最终打分时，披露依赖关系；不能把同一权重的第二次调用算成独立验证。仅凭最终分数无法判定哪一模块有误。
