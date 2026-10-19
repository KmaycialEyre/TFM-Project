"""Recompute extended experimental evidence on CPU without loading models."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import sys


def verify(root: Path, output: Path) -> dict:
    import numpy as np
    import pandas as pd
    from scipy.stats import spearmanr
    from sklearn.model_selection import GroupShuffleSplit
    root = root.resolve()
    output.mkdir(parents=True, exist_ok=True)
    exp = root/'research/team/experiments'
    checks = {}
    def close(actual, expected, name, tolerance=2e-7):
        if not np.isclose(actual, expected, rtol=1e-6, atol=tolerance, equal_nan=True):
            raise ValueError(f'{name}: recomputed {actual}, expected {expected}')
    def rho(y, pred):
        return float(spearmanr(y, pred).statistic) if np.std(pred) > 0 else float('nan')

    # Public OptiPrime weights: preserve both the review snapshot and all five seeds.
    for last_seed in [43, 46]:
        folder = exp/f'optiprime_eval/runs/corrected_v2_seedwise/results/through_seed_{last_seed}'
        f = pd.read_parquet(folder/'comparison_rows.parquet')
        if f.duplicated(['cell', 'seed', 'observation_id']).any():
            raise ValueError('Duplicate OptiPrime comparison rows')
        rows = []
        strict = f[f.evaluation_protocol.eq('strict_held_out')]
        for (cell, seed), group in strict.groupby(['cell', 'seed']):
            rows.append({'cell':cell, 'seed':seed,
                         'optiprime_spearman':rho(group.editing_efficiency_fraction, group.optiprime_pred),
                         'policy_spearman':rho(group.editing_efficiency_fraction, group.prediction)})
        metrics = pd.DataFrame(rows)
        macro = metrics.groupby('cell')[['optiprime_spearman','policy_spearman']].mean().mean()
        expected = json.loads((folder/'summary.json').read_text())['protocol_macro']['strict_held_out']
        for name, value in macro.items():close(value, expected[name], f'optiprime/{last_seed}/{name}')
        metrics.to_csv(output/f'optiprime_through_{last_seed}.csv', index=False)
        checks[f'optiprime_through_{last_seed}'] = {'rows':len(f), 'strict_rows':len(strict), **macro.to_dict()}

    # Independent shared-context HeLa comparison; reconstruct the original locus split.
    folder = root/'research/team/logs/experiments/cross_cell_context'
    f = pd.read_parquet(folder/'query_hela.parquet')
    train, test = next(GroupShuffleSplit(n_splits=1, train_size=.2, random_state=42).split(f, groups=f.target_locus_id))
    if set(f.iloc[train].target_locus_id) & set(f.iloc[test].target_locus_id):raise ValueError('HeLa split overlap')
    y = f.iloc[np.sort(test)].editing_efficiency.to_numpy()
    with np.load(folder/'policy_predictions.npz') as a:policy = rho(y,a['prediction'])
    with np.load(folder/'direct_predictions.npz') as a:stratified = rho(y,a['tabpfn3_unified_pool_calibrated'])
    close(policy,json.loads((folder/'policy.json').read_text())['final']['spearman'],'HeLa prism')
    close(stratified,json.loads((folder/'direct.json').read_text())['results']['tabpfn3_unified_pool_calibrated']['spearman'],'HeLa stratified')
    checks['hela_context_comparison'] = {'test_rows':len(test), 'calibration_rows':len(train), 'prism_spearman':policy, 'stratified_spearman':stratified}

    # Cross-literature experiments retain seed, shot count, IDs and all method predictions.
    calibration_count = 0
    for folder in sorted((exp/'cross_literature_calibration/results').iterdir()):
        if not (folder/'calibration_metrics.csv').is_file():continue
        expected = pd.read_csv(folder/'calibration_metrics.csv')
        for path in sorted((folder/'analysis').glob('predictions_seed_*.parquet')):
            f = pd.read_parquet(path)
            seed = int(path.stem.rsplit('_',1)[1])
            for _,row in expected[expected.seed.eq(seed)].iterrows():
                part = f[f.k.eq(row.k)]
                if row.method not in part:raise ValueError(f'Missing prediction column {path}/{row.method}')
                pred = part[row.method].to_numpy();y = part.y_true.to_numpy()
                if len(part)!=row.n_eval or not np.isfinite(pred).all():raise ValueError(f'Incomplete cross-literature predictions {path}/{row.method}/{row.k}')
                close(rho(y,pred),row.spearman,'cross-literature spearman')
                close(np.abs(y-pred).mean(),row.mae,'cross-literature MAE')
                calibration_count += 1
    checks['cross_literature'] = {'recomputed_method_seed_shot_conditions':calibration_count}

    # Mechanism results: derive group effects and non-additivity from the saved predictions.
    folder = exp/'tabpfn_feature_mechanism'
    frames = [pd.read_parquet(p) for p in sorted((folder/'runs/exploration_v1/cells').glob('*/predictions.parquet'))]
    f = pd.concat(frames,ignore_index=True)
    keys = ['cell','observation_id']
    baseline = f[f.kind.eq('baseline')][keys+['prediction']].rename(columns={'prediction':'baseline'})
    if len(baseline)!=1536 or baseline.duplicated(keys).any():raise ValueError('Mechanism query coverage mismatch')
    singles = f[f.kind.eq('single')].merge(baseline,on=keys,validate='many_to_one')
    singles['effect'] = (singles.baseline-singles.prediction).abs()
    effects = singles.groupby(['cell','observation_id','group_a']).effect.mean().groupby(['cell','group_a']).mean().groupby('group_a').mean()
    expected = pd.read_csv(folder/'reports/exploration_v1/global_group_effects.csv').set_index('group')
    for name,value in effects.items():close(value,expected.loc[name,'mean_absolute_effect'],f'mechanism/{name}')
    key_repeat=keys+['repeat']
    a=singles[key_repeat+['group_a','prediction']].rename(columns={'prediction':'pred_a'})
    b=singles[key_repeat+['group_a','prediction']].rename(columns={'group_a':'group_b','prediction':'pred_b'})
    pairs=f[f.kind.eq('pair')].merge(a,on=key_repeat+['group_a'],validate='many_to_one').merge(b,on=key_repeat+['group_b'],validate='many_to_one').merge(baseline,on=keys,validate='many_to_one')
    pairs['effect']=(pairs.baseline-pairs.pred_a-pairs.pred_b+pairs.prediction).abs()
    interactions=pairs.groupby(keys+['group_a','group_b']).effect.mean().groupby(['cell','group_a','group_b']).mean().groupby(['group_a','group_b']).mean()
    expected=pd.read_csv(folder/'reports/exploration_v1/global_pair_interactions.csv').set_index(['group_a','group_b'])
    for name,value in interactions.items():close(value,expected.loc[name,'mean_absolute_synergy'],f'interaction/{name}')
    checks['feature_perturbations']={'queries':len(baseline),'groups':len(effects),'interactions':len(interactions),'design_geometry_effect':float(effects['design_geometry']),'geometry_sequence_interaction':float(interactions[('design_geometry','spacer_and_local_sequence')])}

    folder=exp/'tfm_next_step_validation/01_tfm_optiprime_pseudorate_alignment/runs/alignment_v1'
    f=pd.read_parquet(folder/'pair_ensemble_alignment.parquet')
    if len(f)!=4097 or f.pair_id.duplicated().any():raise ValueError('Alignment pair coverage mismatch')
    exact=f[f.exact_released_context.astype(bool)]
    values={name:rho(g.tfm_delta_original_minus_swapped,g.optiprime_delta_query_minus_donor) for name,g in exact.groupby('group')}
    close(values['spacer_and_local_sequence'],.461,'alignment sequence',tolerance=.0005)
    checks['cross_model_alignment']={'all_pairs':len(f),'exact_context_pairs':len(exact),'spearman':values}

    # HeLa leave-one-locus-out validation and candidate list integrity.
    folder=exp/'pe2_hela_localshot_policy'
    f=pd.read_parquet(folder/'results/validation_predictions_all.parquet')
    selection=json.loads((folder/'results/validation_selected_k.json').read_text())
    for row in selection['all_metrics']:
        g=f[f.k.eq(row['k'])]
        if len(g)!=4050 or g.observation_id.duplicated().any():raise ValueError('Incomplete HeLa validation')
        close(rho(g.y_true,g.prediction),row['spearman'],'HeLa local-shot validation')
        close(np.abs(g.y_true-g.prediction).mean(),row['mae'],'HeLa local-shot MAE')
    counts=[]
    for part,expected_count in [('results',2844),('runs/runx1_replacement_validated_v2/results',2907)]:
        g=pd.read_csv(folder/part/'ranked_candidates_all.csv')
        if len(g)!=expected_count:raise ValueError('Candidate count mismatch')
        rank_col='rank'
        group_col='source_task_row'
        if g.duplicated([group_col,'design_id']).any():raise ValueError('Duplicate ranked design')
        for _,values in g.groupby(group_col):
            if sorted(values[rank_col].tolist())!=list(range(1,len(values)+1)):raise ValueError('Incomplete candidate ranks')
        counts.append(len(g))
    checks['hela_design']={'validation_rows':len(f),'selected_shots':selection['selected_k'],'candidate_counts':counts}

    # This verifier additionally checks target labels, grouped splits, held-out gates and prior baselines.
    result=subprocess.run([sys.executable,str(root/'reports/optiprime_nextgen_20260915/verify_results.py')],cwd=root,text=True,capture_output=True,check=True)
    checks['optiprime_few_shot']={'evaluations':135,'predictions':293805,'details':result.stdout.strip()}
    report={'passed':True,'models_loaded':False,'experiments':checks}
    (output/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report),flush=True)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=Path('outputs/extended_verification'))
    args=p.parse_args()
    verify(Path(__file__).resolve().parent,args.output)
