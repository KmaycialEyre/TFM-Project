"""Recalculate archived prediction metrics and validate the 16-design panel."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

BASE = Path(__file__).resolve().parent


def main():
    panel = pd.read_csv(BASE / '候选序列与预测.csv')
    assert len(panel) == 16 and panel.design_id.nunique() == 16
    for locus, group in panel.groupby('locus'):
        group = group.sort_values('group')
        assert group.group.tolist() == [1, 2, 3, 4]
        assert group.spacer.nunique() == 1 and group.scaffold.nunique() == 1
        assert np.all(np.diff(group.predicted_efficiency) < 0)
    for _, row in panel.iterrows():
        assert set(row.pegrna) <= set('ACGT')
        assert row.pegrna == row.spacer + row.scaffold + row.rtt + row.pbs
        assert len(row.pbs) == row.pbs_length and len(row.rtt) == row.rtt_length
        assert bool(row.edited_pam_matches_NGG) == row.pam_after.endswith('GG')

    predictions = pd.read_csv(BASE / 'HeLa验证逐条预测.csv')
    published = pd.read_csv(BASE / 'HeLa参数比较.csv').set_index('k')
    results = []
    for k, rows in predictions.groupby('k'):
        assert len(rows) == rows.observation_id.nunique() == 4050
        assert rows.target_locus_id.nunique() == 3503
        difference = rows.y_true.to_numpy(float) - rows.prediction.to_numpy(float)
        values = [float(spearmanr(rows.y_true, rows.prediction).statistic),
                  float(np.abs(difference).mean()), float(np.sqrt(np.square(difference).mean()))]
        assert np.allclose(values, published.loc[k, ['spearman', 'mae', 'rmse']].astype(float), atol=1e-8)
        results.append(dict(zip(['k', 'spearman', 'mae', 'rmse'], [int(k), *values])))

    runs = pd.read_csv(BASE / '九细胞逐次运行.csv')
    assert len(runs) == 315 and int(runs.n.sum()) == 842380
    assert not runs.duplicated(['model', 'cell', 'seed']).any()
    macro = runs.loc[runs.cell.ne('HepG2')].groupby(['model', 'cell'])[
        ['spearman', 'pearson', 'mae', 'rmse']].mean().groupby('model').mean()
    expected = pd.read_csv(BASE / '八细胞平均指标.csv').set_index('model')
    assert np.allclose(macro.loc[expected.index], expected, atol=1e-10)
    print(json.dumps({'status': 'PASS', 'candidate_count': len(panel),
                      'validation_metrics': results, 'formal_runs': len(runs),
                      'formal_prediction_records': int(runs.n.sum()),
                      'eight_condition_macro': macro.reset_index().to_dict('records'),
                      'scope': 'Saved-output recomputation; model inference is a separate workflow'},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
