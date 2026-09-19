# 10 · 可解释信号发现与同位点验证

## 科学问题

旧的 TFM–OptiPrime 对齐实验使用跨位点 donor，并把一个特征组替换成 donor 的特征。它适合发现线索，但仍混有位点差异和不可实现的混合特征向量。本实验改用真实存在的同位点序列，系统比较单一信号和少量有生物学含义的组合，回答：

1. TFM 与 OptiPrime 的一致性是否能在真实序列空间复现；
2. 哪个动力学过程或过程组合最能解释实测效率差；
3. 模型一致、过程一致和不确定性过滤能否产生更可靠的湿实验选择规则。

## 主要设计

- 配对限制：同细胞、同实验条件、同数据集、同编辑类型、同靶位点；
- TFM 差值：只使用两个序列在同一个随机种子下都属于测试集时的预测差，再跨共同种子平均；
- OptiPrime：分别输入两条完整真实序列，使用五组官方权重；
- 实测锚点：配对的真实编辑效率差；
- 发现/验证：按靶位点的稳定哈希二等分，验证集不参与稀疏组合权重拟合；
- 主筛选集：每个“细胞—靶位点—实验条件—数据集—编辑类型”单元只保留 TFM 预测差绝对值最大的一个配对；
- 统计单元：靶位点。含多个配对的补充分析按靶位点成组重采样。

## 预先定义的动力学信号

OptiPrime 反应图为：进入与 PBS 结合（`pe_on`）→逆转录合成（`syn`）→异源双链；随后异源双链竞争性地走向已编辑修复（`rep_e`）、未编辑修复（`rep_u`）或错配修复。

- 进入信号：`Δlog(pe_on)`；
- 合成信号：`Δlog(syn)`；
- 早期有效通路：`Δlog(pe_on) + Δlog(syn)`；
- 修复方向：`Δlog(rep_e) - Δlog(rep_u)`；
- 错配修复逃逸：`Δlog(muts_off) - Δlog(mmr)`；
- 完整有效路径：上述三个模块相加。

这些是伪速率的对数比组合，数值表示两个候选在相应步骤上的相对倾向，不等同于真实生化速率常数。

## 运行

在项目根目录执行：

```bash
.venv/bin/python research/team/experiments/tfm_next_step_validation/10_interpretable_signal_discovery/run.py prepare
.venv/bin/python research/team/experiments/tfm_next_step_validation/10_interpretable_signal_discovery/run.py optiprime --gpus 4,5
.venv/bin/python research/team/experiments/tfm_next_step_validation/10_interpretable_signal_discovery/run.py analyze
```

也可用 `full` 连续执行三步。`runs/` 保存大体积逐序列输出并由 Git 忽略；紧凑结果写入 `reports/same_locus_v1/`。

## 解释边界

这是严格的历史数据回顾性分析。TFM 的配对预测在对应随机种子内为测试集预测，但 OptiPrime 的公开模型可能见过部分来源数据。实测效率也来自历史数据，并非新的独立湿实验。因此，结果可以用来冻结候选信号和设计前瞻实验，不能替代前瞻湿实验验证。
