"""Scoped checks for the architecture feasibility review.

Reads cached original files and historical audit results. Does not fit or run models.
Default output: ../架构评估/复核结果.json. --rerun-source-audit optionally verifies
all historical numerical outputs in a temporary directory (never rewrites 结果/).
Issue/task disposition CSVs are separately reviewed scientific judgments, not
inferred automatically from counts. Requires pandas, numpy and openpyxl.
"""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import argparse
import hashlib
import importlib.util
import itertools
import json
import math
import platform
import sys
import tempfile
import contextlib

import numpy as np
import pandas as pd
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
RAW, HIST = ROOT / '原始资料', ROOT / '结果'
sys.dont_write_bytecode = True


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda: f.read(1024 * 1024), b''):
            h.update(part)
    return h.hexdigest()


def read(name):
    return pd.read_csv(RAW / name, sep='\t' if name.endswith('.tsv') else ',', low_memory=False)


def sheet_columns(book, sheet, fields):
    # Independently read original workbook, not audit.py's CSV extraction.
    wb = openpyxl.load_workbook(RAW / book, read_only=True, data_only=True)
    ws = wb[sheet] if sheet else wb[wb.sheetnames[0]]
    rows = ws.iter_rows(values_only=True)
    header = next(rows)
    indices = [header.index(x) for x in fields]
    out = pd.DataFrame(([r[i] for i in indices] for r in rows if any(r[i] is not None for i in indices)), columns=fields)
    wb.close()
    return out


def independent_checks():
    checks = []
    def record(name, observed, expected, evidence, scope):
        ok = observed == expected
        checks.append(dict(check=name, observed=observed, expected=expected, passed=bool(ok), evidence=evidence, scope=scope))

    manifest = pd.read_csv(HIST / 'source_manifest.csv')
    changed = [r.file for r in manifest.itertuples() if not (RAW / r.file).is_file()
               or (RAW / r.file).stat().st_size != int(r.bytes) or sha(RAW / r.file) != r.sha256]
    record('cached_sources_match_manifest', changed, [], '结果/source_manifest.csv', f'{len(manifest)} cached files; no fresh upstream completeness claim')

    d = read('p53_design.csv')
    record('tp53_design_identity', [len(d), int(d.peg_id.nunique()), int(d.gene.nunique())], [28219,28219,1], '原始资料/p53_design.csv', 'source guides and genes, not independent loci')
    direct = (d.RTT + d.PBS).eq(d.PBS_RTT_5to3)
    # Source display convention, not a general rule for positive-strand guides.
    pbs = d.PBS.where(d.PAM_strand.ne('+'), d.PBS.str[::-1])
    rtt = d.RTT.where(d.PAM_strand.ne('+'), d.RTT.str[::-1])
    record('tp53_display_orientation', [int(direct.sum()), int((rtt+pbs).eq(d.PBS_RTT_5to3).sum())], [13409,28219], '原始资料/p53_design.csv', 'extension equality only; native inference and full CO not certified')
    base = read('p53_plasmid_unfiltered.csv').set_index('peg_id', verify_integrity=True)
    depths, ratios = [], []
    for rep in (1,2,3):
        b = read(f'p53_D16_R{rep}_backsub.csv').set_index('peg_id', verify_integrity=True).loc[d.peg_id]
        depths.append(b.Reads_aligned_all_amplicons.to_numpy())
        positive = b.Reads_aligned_all_amplicons.gt(0)
        ratio = 100 * b.loc[positive, 'correct_edit'] / b.loc[positive, 'Reads_aligned_all_amplicons']
        ratio_error = float((ratio - b.loc[positive,'corr_perc']).abs().max())
        back_error = float(((b.corr_perc-base.loc[b.index,'corr_perc']).clip(lower=0)-b.corr_perc_backsub).abs().max())
        partition_error = float((b.WT+b.correct_edit+b.byproduct_all-b.Reads_aligned_all_amplicons).abs().max())
        record(f'tp53_R{rep}_count_arithmetic', [ratio_error < 1e-10, back_error < 1e-8, partition_error == 0], [True,True,True], f'原始资料/p53_D16_R{rep}_backsub.csv', 'published count arithmetic; not read classification or biological truth validation')
        ratios.append(dict(rep=rep, ratio_max_error=ratio_error, backsub_max_error=back_error))
    depth = np.vstack(depths)
    record('tp53_replicate_depth_counts', {'zero':(depth==0).sum(axis=1).tolist(), 'ge100':(depth>=100).sum(axis=1).tolist(), 'any_positive':int((depth>0).any(axis=0).sum()), 'atleast2_ge100':int(((depth>=100).sum(axis=0)>=2).sum()), 'all3_ge100':int((depth>=100).all(axis=0).sum())}, {'zero':[5934,6523,6752], 'ge100':[13509,12195,12139], 'any_positive':23532, 'atleast2_ge100':12445, 'all3_ge100':11652}, '原始资料/p53_D16_R[1-3]_backsub.csv', 'explicit QC policies; not official final benchmark eligibility')

    fields = ['barcode','pegRNA','wide_initial_target','wide_initial_train','wide_mutated_target']
    p = sheet_columns('pridict2_supplement.xlsx','2',fields)
    complete = p.dropna(subset=['wide_initial_target','wide_mutated_target'])
    pair_counts = complete.groupby(['wide_initial_target','wide_mutated_target']).pegRNA.nunique()
    record('pridict2_full_physical_window_groups', [len(p), int(p.pegRNA.nunique()), len(complete), int((pair_counts>=2).sum())], [29803,29767,29767,0], '原始资料/pridict2_supplement.xlsx#2', 'strict full-window B1 proxy; other tasks and qualified grouping still possible')
    q = sheet_columns('pridict2_diverse_splits.xlsx',None,['barcode','wide_initial_target'])
    j = p.merge(q,on='barcode',suffixes=('_pub','_repo'),validate='one_to_one')
    record('pridict2_context_view_mismatch', [len(j), int(j.wide_initial_target_pub.ne(j.wide_initial_target_repo).sum()), int(j.wide_initial_train.eq(j.wide_initial_target_repo).sum())], [22956,22956,22956], '原始资料/pridict2_supplement.xlsx#2 + pridict2_diverse_splits.xlsx', 'same label does not imply identical feature context')

    core = ['WT74_On','Edited74_On','PBSlen','RTlen','Edit_pos','Edit_len','RHA_len','type_sub','type_ins','type_del']
    for name, expected in [('dp_DP_variant_A549_PE2max_Opti_221114.csv',[4107,3436,671,11,517]), ('dp_DP_variant_293T_PE2_Conv_220428.csv',[4064,3409,655,11,508]), ('dp_DeepPrime_dataset_final_Feat8.csv',[288793,259910,28883,0,28883])]:
        a=read(name)
        train, test = a.loc[a.Fold.astype(str).ne('Test')], a.loc[a.Fold.astype(str).eq('Test')]
        assert not a[core].isna().any().any(), 'missing identity requires separate handling'
        keys=set(train[core].itertuples(index=False,name=None))
        # Direct tuple membership, independent of historical candidate reconstruction and JSON keys.
        overlap=sum(x in keys for x in test[core].itertuples(index=False,name=None))
        n_unseen_window=int((~test.WT74_On.isin(set(train.WT74_On))).sum())
        record('deepprime_'+name, [len(a),len(train),len(test),overlap,n_unseen_window], expected, '原始资料/'+name, 'specific recipe and exact input/window relation only; all-stage exposure unknown')

    m=read('minsepie_results.tsv')
    repmean=m[['percIns_R1','percIns_R2','percIns_R3']].mean(axis=1)
    record('minsepie_formal_scope_and_scaling', [len(m),int(m.insertion.nunique()),int(m.target.nunique()),int(m.experiment.nunique()),int(((m.percIns-repmean).abs()>1e-7).sum())], [40436,5627,14,32,3171], '原始资料/minsepie_results.tsv', 'relative endpoint; discrepancy reflects source processing requiring provenance, not automatic error')
    s=read('minsepie_screendata.csv')
    record('minsepie_native_view_scope', [len(s),int(s.insertion.nunique()),int(s.target.nunique()),int(s.experiment.nunique()),len(s[['target','insertion','HA','PBS','spacer']].drop_duplicates())], [27362,3510,4,12,13649], '原始资料/minsepie_screendata.csv', 'overlapping view; do not add to formal result rows')

    # Mathematical reference examples, not acceptance of a deployed evaluator.
    y=[0.,10.,20.,90.]; k=2; n=len(y)
    direct_mean=float(np.mean([max(x) for x in itertools.combinations(y,k)]))
    formula=sum(y[j-1]*math.comb(j-1,k-1)/math.comb(n,k) for j in range(k,n+1))
    record('uniform_random_topk_reference', abs(direct_mean-formula)<1e-12, True, 'S08 combinatorial reference', 'equal-cost uniform sampling without replacement only')
    record('ties_success_expectation', float(np.mean([v>=75 for v in [0,100]])), 0.5, 'S08 two tied candidates, k=1, threshold=75%', 'expectation of success indicator, not threshold of mean efficiency')
    record('rmse_aggregation_distinction', math.sqrt((0**2+10**2)/2) != (0+10)/2, True, 'S08 RMSE reference', 'root weighted MSE is distinct from mean group RMSE')
    return dict(checks=checks, passed=all(c['passed'] for c in checks), raw_arithmetic_errors=ratios, manifest_file_count=len(manifest))


def rerun_historical(output):
    spec=importlib.util.spec_from_file_location('pe_source_audit',ROOT/'脚本/audit.py')
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    items=[]
    with tempfile.TemporaryDirectory(prefix='pe-source-audit-') as folder:
        mod.OUT=Path(folder)
        prior_args=sys.argv
        try:
            sys.argv=[str(ROOT/'脚本/audit.py'),'--extract']
            with (output/'source_audit_run.log').open('w') as log, contextlib.redirect_stdout(log):
                mod.main()
        finally:
            sys.argv=prior_args
        for path in sorted(mod.OUT.iterdir()):
            reference=HIST/path.name
            if path.name=='run_metadata.json':
                items.append(dict(file=path.name,status='metadata_recorded')); continue
            if path.suffix=='.json':
                assert json.loads(path.read_text())==json.loads(reference.read_text()), path.name
            else:
                pd.testing.assert_frame_equal(pd.read_csv(path,low_memory=False),pd.read_csv(reference,low_memory=False),check_exact=False,rtol=1e-10,atol=1e-12)
            items.append(dict(file=path.name,status='values_match'))
    return dict(scope='same-script cached-source reproducibility, not independent scientific validation',script_sha256=sha(ROOT/'脚本/audit.py'), comparisons=items)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'架构评估')
    parser.add_argument('--rerun-source-audit',action='store_true')
    args=parser.parse_args()
    output=args.output_dir.resolve()
    # No user-supplied output may overwrite the historical evidence areas.
    for protected in (RAW,HIST,ROOT/'脚本'):
        if output==protected.resolve() or protected.resolve() in output.parents:
            parser.error('output-dir must be separate from 原始资料, 结果 and 脚本')
    output.mkdir(parents=True,exist_ok=True)
    result=independent_checks()
    result.update(reviewed_at=datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(),script_sha256=sha(Path(__file__)),python=platform.python_version(),pandas=pd.__version__,numpy=np.__version__,openpyxl=openpyxl.__version__,evidence_level='scoped independent arithmetic and identity checks; no native models, learned benefit or full CO certification')
    (output/'复核结果.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    if args.rerun_source_audit:
        receipt=rerun_historical(output)
        receipt['recomputed_at']=datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
        (output/'复算一致性.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'passed':result['passed'],'checks':len(result['checks']),'output':str(output)},ensure_ascii=False))
    if not result['passed']:
        raise SystemExit(1)


if __name__=='__main__':
    main()
