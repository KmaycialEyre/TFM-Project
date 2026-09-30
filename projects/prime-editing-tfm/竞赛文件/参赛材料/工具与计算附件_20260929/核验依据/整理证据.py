"""Extract submission tables from existing results; never rerun model inference."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[6]
OUT = Path(__file__).resolve().parents[1]
PKG = OUT / '计算分析包'
PKG.mkdir(exist_ok=True)
WET = ROOT / 'workspace/wangheyi/湿实验'
EXP = ROOT / 'workspace/xudongran/experiments'
LOCAL = EXP / 'pe2_hela_localshot_policy'
sources = []

def record(p):
    sources.append({'file': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
    return p

selected = json.loads(record(WET / '01_引导RNA设计/分析过程/selected_tfm_gradient16.json').read_text())
ranked_paths = [LOCAL / 'results/ranked_candidates_all.csv', LOCAL / 'runs/runx1_replacement_validated_v2/results/ranked_candidates_all.csv']
ranked = pd.concat([pd.read_csv(record(p)) for p in ranked_paths], ignore_index=True)
rows = []
for r in selected['selected_records']:
    found = ranked.loc[ranked.design_id.eq(r['design_id'])]
    assert len(found) == 1, r['design_id']
    s = found.iloc[0]
    for key in ['spacer', 'pbs', 'rtt', 'scaffold', 'pegrna']:
        assert r[key] == s[key] and set(r[key]) <= set('ACGT'), (r['locus'], key)
    assert r['pegrna'] == r['spacer'] + r['scaffold'] + r['rtt'] + r['pbs']
    assert abs(float(s.predicted_efficiency) - r['predicted_efficiency']) < 1e-8
    assert r['rank'] == s['rank']
    group = sum(x['locus'] == r['locus'] for x in rows) + 1
    rows.append({'candidate': f"{r['locus']}-{group}", 'locus': r['locus'], 'group':group,
                 'rank':int(s['rank']), 'predicted_efficiency':float(s.predicted_efficiency),
                 'spacer':s.spacer, 'scaffold':s.scaffold, 'rtt':s.rtt, 'pbs':s.pbs,
                 'pbs_length':len(s.pbs), 'rtt_length':len(s.rtt), 'pegrna':s.pegrna,
                 'pam_before':s.pam_before, 'pam_after':s.pam_after,
                 'pam_sequence_changed':s.pam_before != s.pam_after,
                 'edited_pam_matches_NGG':len(s.pam_after)==3 and s.pam_after.endswith('GG'),
                 'design_id':s.design_id})
panel = pd.DataFrame(rows)
panel.to_csv(PKG / '候选序列与预测.csv', index=False, encoding='utf-8-sig')
pred = pd.read_parquet(record(LOCAL / 'results/validation_predictions_all.parquet'))
expected = json.loads(record(LOCAL / 'results/validation_selected_k.json').read_text())
metrics = []
for k,g in pred.groupby('k'):
    assert len(g)==4050 and g.observation_id.nunique()==4050 and g.target_locus_id.nunique()==3503
    rho=float(spearmanr(g.y_true,g.prediction).statistic)
    mae=float(np.abs(g.y_true-g.prediction).mean())
    rmse=float(np.sqrt(np.square(g.y_true-g.prediction).mean()))
    e=next(x for x in expected['all_metrics'] if x['k']==k)
    assert abs(rho-e['spearman']) < 1e-10 and abs(mae-e['mae']) < 1e-8
    metrics.append({'k':int(k),'rows':len(g),'loci':g.target_locus_id.nunique(),'spearman':rho,'mae':mae,'rmse':rmse})
pd.DataFrame(metrics).to_csv(PKG/'HeLa参数比较.csv',index=False,encoding='utf-8-sig')
pred.to_csv(PKG/'HeLa验证逐条预测.csv',index=False,encoding='utf-8-sig')
formal = EXP/'hek293t_cross_cell_adaptation/reports/formal_v1/main_experiment'
runs = pd.read_csv(record(formal/'per_run_metrics.csv'))
ranking = pd.read_csv(record(formal/'ranking.csv'))
assert len(runs)==315 and int(runs.n.sum())==842380
assert not runs.duplicated(['model','cell','seed']).any()
macro = runs.loc[runs.cell.ne('HepG2')].groupby(['model','cell'])[['spearman','pearson','mae','rmse']].mean().groupby('model').mean()
for _,r in ranking.iterrows():
    assert np.allclose(macro.loc[r.model],r[['spearman','pearson','mae','rmse']].astype(float),atol=1e-10)
runs.to_csv(PKG/'九细胞逐次运行.csv',index=False,encoding='utf-8-sig')
ranking.to_csv(PKG/'八细胞平均指标.csv',index=False,encoding='utf-8-sig')
manifest = json.loads(record(LOCAL/'runs/runx1_replacement_validated_v2/results/manifests/scoring_task_000001.json').read_text())
assets = json.loads(record(LOCAL/'results/source_assets_manifest.json').read_text())
params = {'model':'TabPFN v3 regressor','tabpfn_version':manifest['tabpfn']['tabpfn_version'],
          'weight_filename':'tabpfn-v3-regressor-v3_default.ckpt',
          'weight_sha256':manifest['checksums']['model'],
          'feature_width':assets['feature_width'],'source_rows':assets['source_rows'],
          'hela_rows':assets['hela_rows'],'hela_loci':assets['hela_loci'],
          'policy':manifest['policy'],'quotas':manifest['quotas'],
          'model_seed':42,'n_estimators':1,'requested_pair_batch_size':56,
          'score_unit':'fraction, uncalibrated model prediction',
          'PAM_definition':'pam_sequence_changed records a sequence change; edited_pam_matches_NGG tests NGG compatibility independently'}
(PKG/'模型参数.json').write_text(json.dumps(params,ensure_ascii=False,indent=2)+'\n')
audit={'status':'PASS','candidate_count':len(panel),'validation_predictions':len(pred),
       'formal_runs':len(runs),'formal_prediction_records':int(runs.n.sum()),
       'model_inference_rerun':False,'sources':sources,'metrics':metrics,
       'notes':['FANCF TGG to GGG remains NGG; generator pam_disrupted encodes sequence difference. Original scores retained.',
                'HeLa k comparison is the parameter-selection validation, not an independent final test.']}
(OUT/'核验依据/数据核验.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print(panel[['candidate','rank','predicted_efficiency','pbs_length','rtt_length','pam_before','pam_after']].to_string(index=False))
print(json.dumps({'status':audit['status'],'metrics':metrics,'formal_runs':315,'prediction_records':842380},ensure_ascii=False))
