# Project Context

> 完善版项目背景与研究动机（基于 46 篇相关论文的横向比较）见
> [`reports/PE_LANDSCAPE_REVIEW_AND_PROJECT_MOTIVATION.md`](reports/PE_LANDSCAPE_REVIEW_AND_PROJECT_MOTIVATION.md)。

## 项目简介

本项目面向第一届全球大学生生命科学挑战赛，计划参加本科生组“AI 基因编辑与核酸工具设计”赛道。

项目聚焦 Prime Editing（PE）体系中的 pegRNA 设计与编辑效率预测，希望利用人工智能和机器学习方法，提高 pegRNA 候选设计、效率预测和排序的能力，并探索具有较好泛化性、可解释性和实际使用价值的计算工具。

## 科学背景

Prime Editing 是一种能够实现碱基替换、小片段插入和缺失等精准基因编辑的技术。

其核心组件之一是 prime editing guide RNA（pegRNA）。pegRNA 通常包含：

- spacer
- primer binding site（PBS）
- reverse transcription template（RTT）

对于同一个目标编辑，可以设计出多个满足基本规则的 pegRNA，但不同 pegRNA 的实际编辑效率可能存在很大差异。

因此，如何从大量候选 pegRNA 中预测和筛选高效设计，是 Prime Editing 中的重要计算问题。

## 当前项目构想

项目目前考虑将 pegRNA 设计流程理解为三个相互衔接的部分：

1. 候选 pegRNA 的生成；
2. 候选 pegRNA 编辑效率的预测与排序；
3. 多轮实验的滚动决策：每一轮实验结果即时回流到模型 context，更新排序并用 Bayesian optimization / 不确定性 + 多样性策略选择下一轮实验。

已有工具如 PRIDICT 提供了成熟的 pegRNA 设计和预测体系。本项目可以借鉴或调用已有候选生成方法，并围绕 pegRNA efficiency prediction 开展新的模型和数据研究。

目前重点关注公开 Prime Editing 数据的整合，以及利用这些数据建立 pegRNA 编辑效率预测模型。

## 数据与模型方向

公开 Prime Editing 研究已经积累了一定规模的 pegRNA 实验数据，其中包含：

- pegRNA 序列信息
- PBS / RTT 设计参数
- target / edit information
- editor system
- cell type
- editing efficiency
- 部分实验条件和其他结构化特征

项目希望整理多个公开数据来源，形成统一、可分析的数据集。

模型方面当前重点关注 Tabular Foundation Model（TFM）以及其他适用于结构化生物数据的机器学习方法。

项目尤其关注以下问题：

- 多个 Prime Editing 数据集能否有效整合；
- 不同实验体系之间是否存在稳定的 pegRNA design rules；
- 模型能否在新的数据集、细胞类型或 PE 系统中保持预测能力；
- 少量新实验数据能否用于快速适配新的实验体系；
- 模型学习到的特征是否具有生物学解释。

## 项目特点

目前希望重点探索以下几个属性：

**Multi-dataset**
整合多个公开 Prime Editing / pegRNA 数据来源。

**Lightweight**
探索计算成本较低、易于训练和部署的模型。

**Transferable**
关注模型在不同数据集和实验环境之间的迁移能力。

**Interpretable**
分析影响 pegRNA 编辑效率的重要因素及其相互关系。

**Iterative / adaptive**
实验通常是多轮的。模型的显式 context 允许每一轮实验结果即时回流：做完第一轮，把第一轮标签追加进 context，重新排序剩余候选，再用 Bayesian optimization / 不确定性 + 多样性策略选择下一轮实验，无需重新训练模型。

**Reproducible**
保存数据来源、预处理、模型配置、实验结果和版本信息，使计算结果能够复现。

## 竞赛背景

赛事强调：

> 真问题、真数据、真验证

“AI 基因编辑与核酸工具设计”赛道主要关注利用 AI 开展基因编辑工具设计、功能预测和性能优化，并关注候选工具、实验验证、模型方法以及项目可复现性。

因此，本项目最终希望形成一个围绕真实 Prime Editing 数据建立的完整 AI + gene editing 项目，并能够产生具体的 pegRNA 预测与候选排序结果。

## 当前状态

项目目前处于早期研究与开发阶段。

已有的主要想法包括：

- Prime Editing / pegRNA 作为研究对象；
- 整合多个公开实验数据集；
- 探索 TFM 等结构化数据模型；
- 研究 pegRNA editing efficiency prediction；
- 关注跨数据集泛化与迁移；
- 将已有 pegRNA generator 与新的 scorer 进行组合。

具体的数据集选择、特征工程、模型架构、benchmark、验证方案和最终技术路线仍会随着研究推进不断调整。

Codex 在参与本项目时，应将本文件视为项目背景信息，并根据实际数据、代码、文献和实验结果协助进一步确定技术方案。