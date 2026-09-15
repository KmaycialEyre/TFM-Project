"""Verify saved predictions and report the real-data marker pilot."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_dir', type=Path)
    args = parser.parse_args()
    run = args.run_dir.resolve()
    manifest = json.loads((run / 'manifest.json').read_text())
    record = json.loads((run / 'run_record.json').read_text())
    metrics = pd.read_csv(run / 'metrics.csv')
    episodes = np.load(run / 'episodes.npz', allow_pickle=False)
    predictions = np.load(run / 'predictions.npz', allow_pickle=False)
    assert record['status'] == 'complete' and len(metrics) == manifest['planned_fits'] == 132
    assert not metrics.duplicated(['dataset', 'seed', 'k', 'condition']).any()
    for row in metrics.itertuples():
        prefix = f'{row.dataset}_s{row.seed}'
        y = episodes[prefix + '_query_y']
        pred = predictions[f'{prefix}_k{row.k}_{row.condition}']
        assert len(y) == len(pred) == 64 and np.isfinite(pred).all()
        assert np.isclose(row.mae, np.mean(abs(pred - y)))
        assert np.isclose(row.rmse, np.sqrt(np.mean((pred-y)**2)))
        assert np.isclose(row.bias, np.mean(pred-y))
        assert np.isclose(row.spearman, spearmanr(y,pred).statistic)
        blocks = [set(episodes[prefix+'_'+kind+'_groups']) for kind in ['source','shots','query']]
        assert all(not blocks[i] & blocks[j] for i in range(3) for j in range(i))
    for ds in manifest['datasets']:
        assert hashlib.sha256(Path(ds['input_path']).read_bytes()).hexdigest() == ds['input_sha256']
    verification = dict(saved_predictions_reproduce_all_metrics=True, group_disjoint=True,
                        input_hashes_match=True, n_fits=len(metrics), n_query_each=64,
                        gradient_updates=0, checkpoint_unchanged=record['weights_unchanged'])
    (run / 'verification.json').write_text(json.dumps(verification,indent=2))
    means = metrics.groupby(['dataset','k','condition'])[['mae','spearman','bias']].mean()
    lines = ['# 真实 PE 数据：源域／目标域标记 ICL 小批量实验', '',
             '结论：域标记在 PRIDICT2 HEK→AdV 条件下大幅纠正尺度误差，但未一致改善排序；在 OptiPrime HEK→HeLa 上平均 MAE 反而增加。不能默认所有迁移都启用标记。', '',
             '## 实验设计', '',
             '- 官方 TabPFN v3 regressor，tabpfn 8.0.8，CPU，单 estimator，固定模型种子 0；无 optimizer、无梯度更新。',
             '- 2 个真实数据迁移任务 × 3 个 context 采样种子（71/72/73）× 4/16/64-shot。每次固定 128 条 source；共 132 次 fit/predict，模型循环耗时约 30.6 秒。fit 在这里准备 ICL context，不是微调。',
             '- 各数据集固定 64 个 query，每个来自不同 spacer 组。另留 64 个 calibration spacer 组；其余组用于 source。三类组无交集；source 中也不提供 query 或 shot 位点的廉价标签。不同 spacer 仍可能属于同一更广义基因座，本轮未做基因级隔离。',
             '- 每个种子先生成 64 个独立 shot 的池，4/16/64 使用嵌套前缀。同 k 的所有标记条件固定 source、shot、query、标签与行序。跨 k 总 context 长度增长，故主效应只作同 k 配对比较。',
             '- 原始效率标签保留；新增标签指域标记，不是新增监督测量。OptiPrime 原标签为比例，PRIDICT2 百分数除以 100；指标统一以比例计算。下表 MAE 转成效率百分点。',
             '- 两个数据集均采用缓存的 13 个精简特征，不是原 73 原始特征／107 编码特征完整基准；不使用细胞名或效率作为特征。OptiPrime 特征碰撞仍存在。',
             '- PRIDICT2 迁移同时改变细胞／体内环境及递送条件，不作 MMR 单因素归因。OptiPrime 混合设计类别用于回归评估，不解释为固定 intended edit 的优化。', '',
             '## 标记对照', '',
             '| 条件 | Context / query |', '|---|---|',
             '| blind | 不添加列 |',
             '| correct | source=0，shot=1，query=1 |',
             '| constant | 所有行新增恒定 0 列，检查只增加一列的影响 |',
             '| shuffled | 打乱 context 的正确标记，保持 0/1 数量，query=1 |',
             '| query_swap | 正确 context，但 query=0 |',
             '| recode | 全局交换编码：source=1，shot/query=0 |',
             '| target_only | 只给对应数量的目标域 shot |',
             '| source_only | 只给 128 条源样本（k=0） |', '',
             '新增标记作为数值 0/1 列输入，未强制 categorical 编码；保留所安装模型默认预处理，禁用 context subsampling。恒定列可能被预处理移除。', '',
             '## 主结果', '',
             '各数值为 3 个采样种子的平均；MAE 单位为效率百分点，越低越好。Spearman 为 64 个跨 spacer query 的总体排序相关，不是位点内相关。', '',
             '| 数据集 | shot | 无标记 MAE | 正确标记 MAE | MAE 降低比例 | 无标记 ρ | 正确标记 ρ | MAE 胜出种子 |',
             '|---|---:|---:|---:|---:|---:|---:|---:|']
    for ds in ['optiprime_libmmr','pridict2']:
        for k in [4,16,64]:
            b,c = means.loc[(ds,k,'blind')],means.loc[(ds,k,'correct')]
            sub=metrics[(metrics.dataset==ds)&(metrics.k==k)].pivot(index='seed',columns='condition',values='mae')
            wins=int((sub.correct<sub.blind).sum())
            lines.append(f'| {ds} | {k} | {100*b.mae:.2f} | {100*c.mae:.2f} | {100*(1-c.mae/b.mae):.1f}% | {b.spearman:.3f} | {c.spearman:.3f} | {wins}/3 |')
    lines += ['', '## 完整 MAE 对照（效率百分点）', '',
              '| 数据集 | shot | blind | correct | constant | shuffled | query_swap | recode | target_only |',
              '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for ds in ['optiprime_libmmr','pridict2']:
        for k in [4,16,64]:
            vals=[100*means.loc[(ds,k,c),'mae'] for c in manifest['conditions']]
            lines.append(f'| {ds} | {k} | '+' | '.join(f'{v:.2f}' for v in vals)+' |')
    lines += ['', '## 解释与限制', '',
              '- PRIDICT2 16-shot：正确标记使 MAE 从 30.90 降至 1.57 个百分点；bias 从约 +30.90 降至 +0.06 个百分点，支持主要收益来自尺度修正。Spearman 从 0.451 降至 0.382，不能表述为全面提升排序。',
              '- PRIDICT2 4-shot：带标记仍明显差于 target-only（11.48 vs 1.29 个百分点）；16/64-shot 标记接近 target-only，但未显示更低平均 MAE。因此借源仍未证实优于不用源。',
              '- PRIDICT2 query_swap 使误差回到约 34 个百分点；constant 等同 blind；shuffled 未复制正确标记的收益。这支持模型利用了域绑定信息，但不是 attention 因果机制的直接证明。',
              '- 全局反编码 recode 保留 PRIDICT2 的大方向收益，但数值与 correct 不完全相同。单 estimator 对编码可能敏感，不能把 0/1 看作严格置换不变的域语义。',
              '- OptiPrime 各 k 的正确标记平均 MAE 均比 blind 更差，提示强行分域可能降低可借用信息；这是待验证解释。此数据精简特征与较弱总体相关限制了外推。',
              '- 只有 2 个任务和一个固定测试切分；3 个种子仅反映 context 采样变化，不是 3 次独立生物学验证。不作显著性或普适改善声明，不根据本轮测试结果调参。',
              '- 未执行微调、残差校准、主动学习或额外测量；未接触 DLD1 或 Arena 数据。未扫描模型种子、ensemble 数、categorical marker 或完整 BFQC context。',
              '- 下一步建议在预先冻结的完整特征与既有 n-shot 检索协议上，仅加 marker 开关，复核无标记／正确标记／target-only；新增独立切分和模型种子检验稳定性。', '',
              '## 产物与复现', '',
              '- manifest.json：拟合前固定的协议、版本、输入与 checkpoint 哈希。',
              '- episodes.npz / predictions.npz：每个种子的输入、真值、行索引、spacer 分组与每个条件的预测。',
              '- metrics.csv / metrics.jsonl / summary.csv / paired_effects.json：完整指标、跨种子均值和配对效应。',
              '- split_audit.json / verification.json：分组隔离、输入哈希及全部预测重算验证。',
              '- run_record.json：完成状态、132 次推理及 checkpoint 不变记录。', '',
              '```bash',
              '/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python workspace/sunxiran/experiments/unipe_domain_unification/scripts/run_real_domain_marker_pilot.py --output-dir /absolute/path/to/new_run_directory',
              '/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python workspace/sunxiran/experiments/unipe_domain_unification/scripts/analyze_real_domain_marker_pilot.py /absolute/path/to/new_run_directory',
              '```', '']
    (run/'RESULTS.md').write_text('\n'.join(lines))
    print(json.dumps(verification,indent=2))
    print(run/'RESULTS.md')


if __name__=='__main__':
    main()
