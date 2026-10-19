#!/usr/bin/env python3
"""Reproduce the two prism evaluation groups from a self-contained submission."""
from __future__ import annotations

import argparse
import copy
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
os.environ.setdefault('TABPFN_DISABLE_TELEMETRY', '1')
os.environ.setdefault('OMP_NUM_THREADS', '8')
os.environ.setdefault('MKL_NUM_THREADS', '8')


def runtime_config(device='cuda:0', output=None):
    from dataclasses import replace
    from pipeline.config import ExperimentConfig
    c=ExperimentConfig.load(ROOT/'configs')
    experiment=copy.deepcopy(c.experiment)
    models=copy.deepcopy(c.models)
    gpu=int(device.split(':')[1]) if device.startswith('cuda:') else 0
    experiment['runtime']['allowed_gpus']=[gpu]
    if output is not None: experiment['runtime']['run_root']=str(Path(output).resolve())
    experiment['tfm']['device']=device
    experiment['tfm']['policy']['device']=device
    experiment['tfm']['per_query']['worker_devices']=[device]
    for m in models.values():
        if m['device'].startswith('cuda:'):m['device']=device
    return replace(c,experiment=experiment,models=models)


def output_directory(value):
    p=Path(value).expanduser().resolve()
    if p==ROOT or ROOT/'results'==p or ROOT/'results' in p.parents:
        raise ValueError('Choose an output directory outside the published results directory')
    p.mkdir(parents=True,exist_ok=True)
    return p


def prediction_path(model,cell,seed,base=None):
    p=(base or ROOT/'results/main/predictions')/model/cell
    return p/(f'seed_{seed}/predictions.parquet' if model.startswith('tabpfn') else f'seed_{seed}.parquet')


def predict_main(args):
    import numpy as np
    import pandas as pd
    import torch
    from models.base import predict_torch_regressor, seed_everything
    from models.data import ExperimentData
    from models.deepprime.model import ADAPTER as DEEPPRIME
    from models.mlp.model import tensors as mlp_tensors
    from models.mlp.search import build_model as build_mlp
    from models.neural_workflow import NeuralAdapter
    from models.oped.model import ADAPTER as OPED
    from models.pridict2_74bp.model import ADAPTER as PRIDICT2
    from models.xgboost.model import load_model
    from pipeline.checkpoints import load_torch_checkpoint
    from pipeline.features import SourceFeatureTransformer,select_by_ids
    from pipeline.metrics import regression_metrics
    from pipeline.schema import ROW_ID
    from retrieval.policy_context import PolicyConfig
    from retrieval.policy_context_per_query import prismPerQueryIndex
    from stages.run_tfm_per_query import _assemble_context_arrays
    from tfm.tabpfn3 import TabPFN3Regressor
    from tfm.tabpfn3_batch import TabPFN3ContextBatchRegressor

    output=output_directory(args.output)
    config=runtime_config(args.device,output)
    resources=args.resources.expanduser().resolve()
    if resources!=ROOT:
        config.experiment['tfm']['model_path']=str(resources/'models/tabpfn-v3-regressor-v3_default.ckpt')
    torch.set_num_threads(8)
    data=ExperimentData.load(config)
    adapters={a.name:a for a in [NeuralAdapter('mlp',build_mlp,mlp_tensors),DEEPPRIME,OPED,PRIDICT2]}
    available=['xgboost','mlp','oped','deepprime','pridict2_74bp','tabpfn3_random','tabpfn3_policy_per_query_ctx1000']
    names=available if args.models==['all'] else args.models
    if set(names)-set(available):raise ValueError(f'Unknown models: {set(names)-set(available)}')
    cells=args.cells or config.experiment['data']['target_cells']
    if set(cells)-set(config.experiment['data']['target_cells']):raise ValueError('Cell is outside the frozen evaluation protocol')
    seeds=args.seeds or config.experiment['data']['split_seeds']
    if set(seeds)-set(config.experiment['data']['split_seeds']):raise ValueError('Seed is outside the frozen evaluation protocol')
    metrics=[]; comparisons=[]; result_frames=[]
    source=None; source_x=None; transformer_tfm=None
    if any(n.startswith('tabpfn') for n in names):
        if not args.device.startswith('cuda:'):raise ValueError('TabPFN inference requires a CUDA GPU; select baseline models for CPU inference')
        source=data.source()
        transformer_tfm=SourceFeatureTransformer.load(resources/'data/tfm_features/transformer.npz')
        source_x=np.load(resources/'data/tfm_features/source_scaled.npy',mmap_mode='r')
        if len(source_x)!=len(source):raise ValueError('Source feature cache does not match source split')
    for name in names:
        transformer=None
        if not name.startswith('tabpfn'):
            transformer=SourceFeatureTransformer.load(ROOT/'models/baselines'/name/'pretrain/transformer.npz')
        for cell in cells:
            for seed in seeds:
                seed_everything(seed)
                query=data.target_unlabeled(cell,seed)
                if args.limit:query=query.iloc[:args.limit].copy()
                started=time.perf_counter()
                if name=='xgboost':
                    model=load_model(ROOT/'models/baselines'/name/'targets'/cell/f'seed_{seed}/fine_tune/model.joblib')
                    prediction=model.predict(transformer.impute(query))
                    del model
                elif name in adapters:
                    adapter=adapters[name]
                    payload=load_torch_checkpoint(ROOT/'models/baselines'/name/'targets'/cell/f'seed_{seed}/fine_tune/best.pt')
                    model=adapter.build_model(config,data.contract.encoded_width)
                    model.load_state_dict(payload['model_state'],strict=True)
                    prediction=predict_torch_regressor(model,adapter.tensors(query,transformer),batch_size=int(config.model(name)['predict_batch_size']),device=args.device)
                    del model,payload
                else:
                    kwargs=dict(model_path=config.path(config.experiment['tfm']['model_path']),device=args.device,n_estimators=1,random_state=seed)
                    if name=='tabpfn3_random':
                        context=pd.read_parquet(ROOT/'data/random_contexts'/cell/f'seed_{seed}.parquet').sort_values('context_order')
                        frame=select_by_ids(data.frame,context[ROW_ID])
                        model=TabPFN3Regressor(**kwargs,context_budget=8023)
                        try:
                            model.fit(transformer_tfm.transform(frame),data.labels(frame))
                            prediction=model.predict(transformer_tfm.transform(query))
                        finally:model.release()
                    else:
                        shots=data.target(cell,seed,'adaptation')
                        sx=transformer_tfm.transform(shots);sy=data.labels(shots);qx=transformer_tfm.transform(query)
                        source_y=data.labels(source)
                        source_ids=source[ROW_ID].astype(str).to_numpy();shot_ids=shots[ROW_ID].astype(str).to_numpy()
                        policy=PolicyConfig(context_budget=1000,floor_fraction=.25,query_fraction=.75,label_weight=.5,query_representatives=192,neighbor_oversample=3.0,source_label_bins=8,random_state=seed,device=args.device)
                        index=prismPerQueryIndex.build(np.asarray(source_x),source_y,sx,sy,policy)
                        model=TabPFN3ContextBatchRegressor(**kwargs,context_budget=1000)
                        pieces=[]
                        try:
                            for start in range(0,len(query),args.pair_batch_size):
                                block=qx[start:start+args.pair_batch_size]
                                selection=index.select(block,knn_query_batch_size=args.pair_batch_size)
                                cx,cy=_assemble_context_arrays(source_x,source_y,source_ids,sx,sy,shot_ids,selection.source_indices)
                                pieces.append(model.predict_pairs(cx,cy,block,model_seeds=[seed]*len(block)).predictions)
                            prediction=np.concatenate(pieces)
                        finally:model.release()
                        del index
                prediction=np.asarray(prediction,dtype=np.float32).reshape(-1)
                if len(prediction)!=len(query) or not np.isfinite(prediction).all():raise ValueError(f'Invalid predictions: {name}/{cell}/{seed}')
                dest=prediction_path(name,cell,seed,output/'predictions')
                dest.parent.mkdir(parents=True,exist_ok=True)
                pd.DataFrame({ROW_ID:query[ROW_ID].astype(str),'prediction':prediction}).to_parquet(dest,index=False)
                # Labels are materialized only after prediction, for evaluation.
                truth=data.target(cell,seed,'test').set_index(ROW_ID).loc[query[ROW_ID]]
                measured=data.labels(truth)
                metric={'model':name,'cell':cell,'seed':seed,**regression_metrics(measured,prediction),'elapsed_seconds':time.perf_counter()-started}
                metrics.append(metric)
                historical=pd.read_parquet(prediction_path(name,cell,seed)).set_index(ROW_ID).loc[query[ROW_ID],'prediction'].to_numpy()
                delta=np.abs(prediction-historical)
                comparisons.append({'model':name,'cell':cell,'seed':seed,'rows':len(query),'max_abs_difference':float(delta.max()),'mean_abs_difference':float(delta.mean())})
                result=query[[ROW_ID,'oriented_74nt_window','pbs','rtt']].copy()
                result['model']=name;result['cell']=cell;result['seed']=seed
                result['prediction']=prediction;result['measured_efficiency']=measured
                result['run_version']='biotfm-submission-v1';result['task']='prime_editing_efficiency'
                result['notes']='Predicted fraction; within-cell ranking; no calibrated candidate confidence interval'
                result['rank']=result['prediction'].rank(method='first',ascending=False).astype(int)
                result_frames.append(result)
                pd.DataFrame(metrics).to_csv(output/'metrics.csv',index=False)
                pd.DataFrame(comparisons).to_csv(output/'historical_comparison.csv',index=False)
                print(json.dumps({**metric,'max_abs_difference':float(delta.max())}),flush=True)
                gc.collect()
                if torch.cuda.is_available():torch.cuda.empty_cache()
    results=pd.concat(result_frames,ignore_index=True)
    results.to_parquet(output/'results.parquet',index=False)
    results.to_csv(output/'results.csv',index=False,encoding='utf-8')
    (output/'run.json').write_text(json.dumps({'version':'biotfm-submission-v1','group':'main','models':names,'cells':cells,'seeds':seeds,'limit_per_run':args.limit,'device':args.device,'completed_runs':len(metrics)},indent=2)+'\n')


def run_official(args):
    import yaml
    from official_reference.common import OfficialReferenceConfig,verify_sources
    output=output_directory(args.output)
    cfg=yaml.safe_load((ROOT/'configs/official_weights.yaml').read_text())
    cfg['repo_root']=str(ROOT)
    cfg['runtime']['output_root']=str(output)
    path=output/'runtime_config.yaml';path.write_text(yaml.safe_dump(cfg,sort_keys=False))
    config=OfficialReferenceConfig.load(path)
    verify_sources(config)
    if not args.device.startswith('cuda:'):raise ValueError('Official replay uses an explicit CUDA device')
    index=int(args.device.split(':')[1])
    visible=os.environ.get('CUDA_VISIBLE_DEVICES')
    physical=visible.split(',')[index] if visible else str(index)
    environment=os.environ.copy();environment['CUDA_VISIBLE_DEVICES']=physical
    environment['PYTHONPATH']=str(ROOT/'src')
    # OPED individual predictions are required by the clean-subset pairing stage.
    for module in ['official_reference.oped','official_reference.contamination_audit']:
        subprocess.run([sys.executable,'-m',module,'--config',str(path)],cwd=ROOT,env=environment,check=True)
    import pandas as pd
    result=output/'contamination_audit'
    pd.read_parquet(result/'pairwise_per_run.parquet').to_csv(output/'results.csv',index=False)
    all_predictions=pd.read_parquet(result/'predictions.parquet')
    all_predictions.loc[all_predictions.strictly_clean].to_parquet(output/'predictions.parquet',index=False)
    (output/'run.json').write_text(json.dumps({'group':'official','version':'biotfm-submission-v1','completed':True,'device':args.device},indent=2)+'\n')


def verify_results(args):
    import numpy as np
    import pandas as pd
    from official_reference.common import OfficialReferenceConfig
    from official_reference.saved_results import paired_metrics
    from pipeline.metrics import regression_metrics
    from pipeline.io import sha256_file
    output=output_directory(args.output)
    checksum_manifest = ROOT / 'DEVELOPMENT_SHA256SUMS.json'
    if not checksum_manifest.is_file():
        checksum_manifest = ROOT / 'SHA256SUMS.json'
    if checksum_manifest.is_file():
        hashes=json.loads(checksum_manifest.read_text())
        for relative,expected in hashes.items():
            path=ROOT/relative
            if not path.is_file() or sha256_file(path)!=expected:raise ValueError(f'Package integrity failure: {relative}')
        print(f'Package files verified: {len(hashes)}',flush=True)
    from dataclasses import replace
    official=OfficialReferenceConfig.load(ROOT/'configs/official_weights.yaml',require_input_data=False)
    values=copy.deepcopy(official.values)
    values['data']['wide_table']='data/evaluation_labels.parquet'
    official=replace(official,values=values)
    wide=pd.read_parquet(ROOT/'data/evaluation_labels.parquet',columns=['observation_id','editing_efficiency_fraction','target_locus_id','cell_line']).set_index('observation_id')
    source=pd.read_parquet(ROOT/'data/splits/source.parquet')
    if set(source.loc[source.role.eq('source_train'),'target_locus_id']) & set(source.loc[source.role.eq('source_validation'),'target_locus_id']):raise ValueError('Source train/validation loci overlap')
    original=pd.read_csv(ROOT/'results/main/per_run_metrics.csv')
    if len(original)!=315 or original.duplicated(['model','cell','seed']).any():raise ValueError('Main evaluation matrix is incomplete')
    records=[];max_diff=0.0
    for row in original.itertuples(index=False):
        split=pd.read_parquet(ROOT/'data/splits/targets'/row.cell/f'seed_{row.seed}.parquet')
        shots=split.loc[split.role.eq('adaptation')];test=split.loc[split.role.eq('test')].sort_values('selection_order')
        if set(shots.target_locus_id)&set(test.target_locus_id):raise ValueError('Adaptation/test loci overlap')
        if row.cell=='DLD1':raise ValueError('Sealed cell entered the experiment')
        pred=pd.read_parquet(prediction_path(row.model,row.cell,row.seed))
        if pred.observation_id.tolist()!=test.observation_id.tolist():raise ValueError(f'Test row identity mismatch: {row.model}/{row.cell}/{row.seed}')
        truth=wide.loc[pred.observation_id,'editing_efficiency_fraction'].to_numpy(dtype=np.float32)
        actual=regression_metrics(truth,pred.prediction.to_numpy())
        for name in ['spearman','pearson','mae','rmse']:
            expected=getattr(row,name)
            if not np.isclose(actual[name],expected,rtol=1e-6,atol=1e-7,equal_nan=True):raise ValueError(f'Main metric mismatch: {row.model}/{row.cell}/{row.seed}/{name}: {actual[name]} != {expected}')
            if np.isfinite(expected):max_diff=max(max_diff,abs(actual[name]-expected))
        records.append({'model':row.model,'cell':row.cell,'seed':row.seed,**actual})
    main_runs=pd.DataFrame(records)
    main_runs.to_csv(output/'main_recomputed.csv',index=False)
    group=main_runs.groupby(['model','cell'])
    main_cells=group[['spearman','pearson','mae','rmse']].mean()
    main_cells['seed_count']=group.size()
    for metric in ['spearman','pearson','mae','rmse']:
        main_cells[metric+'_std']=group[metric].std()
        main_cells[metric+'_ci95']=1.96*main_cells[metric+'_std']/np.sqrt(main_cells.seed_count)
    main_cells=main_cells.reset_index()
    main_ranking=main_cells.loc[main_cells.cell.ne('HepG2')].groupby('model',as_index=False)[['spearman','pearson','mae','rmse']].mean().sort_values('spearman',ascending=False)
    for frame,filename,keys in [(main_cells,'per_cell_metrics.csv',['model','cell']),(main_ranking,'ranking.csv',['model'])]:
        expected=pd.read_csv(ROOT/'results/main'/filename)
        joined=frame.merge(expected,on=keys,suffixes=('_actual','_expected'),validate='one_to_one')
        if len(frame)!=len(expected):raise ValueError(f'Main summary row count mismatch: {filename}')
        for col in frame.select_dtypes(include='number'):
            if not np.allclose(joined[col+'_actual'],joined[col+'_expected'],rtol=1e-6,atol=1e-7,equal_nan=True):raise ValueError(f'Main summary mismatch: {filename}/{col}')
        frame.to_csv(output/('main_'+filename),index=False)
    predictions=pd.read_parquet(ROOT/'results/official/predictions.parquet')
    runs,cells,weights=paired_metrics(official,predictions)
    expected=pd.read_csv(ROOT/'results/official/pairwise_per_run.csv')
    keys=['reference','checkpoint_id','cell','seed']
    merged=runs.merge(expected,on=keys,suffixes=('_actual','_expected'),validate='one_to_one')
    if len(merged)!=1270 or len(runs)!=1270:raise ValueError('Official evaluation matrix is incomplete')
    numeric=['n','official_spearman','policy_spearman','official_minus_policy','official_pearson','policy_pearson','official_mae','policy_mae']
    for name in numeric:
        if not np.allclose(merged[name+'_actual'],merged[name+'_expected'],rtol=1e-6,atol=1e-7,equal_nan=True):raise ValueError(f'Official metric mismatch: {name}')
    runs.to_csv(output/'official_recomputed.csv',index=False)
    for frame,name in [(cells,'pairwise_per_cell.csv'),(weights,'pairwise_per_weight.csv')]:
        old=pd.read_csv(ROOT/'results/official'/name)
        join_keys=['reference','checkpoint_id']+(['cell'] if name=='pairwise_per_cell.csv' else [])
        joined=frame.merge(old,on=join_keys,suffixes=('_new','_old'),validate='one_to_one')
        if len(frame)!=len(old):raise ValueError(f'Official summary row count mismatch: {name}')
        for col in frame.select_dtypes(include='number'):
            if not np.allclose(joined[col+'_new'],joined[col+'_old'],rtol=1e-6,atol=1e-7,equal_nan=True):raise ValueError(f'Official summary mismatch: {name}/{col}')
        frame.to_csv(output/('official_'+name),index=False)
    combined=pd.concat([main_runs.assign(experiment_group='self_trained'),runs.assign(experiment_group='official_weights')],ignore_index=True)
    combined.to_csv(output/'results.csv',index=False,encoding='utf-8')
    from verify_extended import verify as verify_extended
    extended = verify_extended(ROOT, output/'extended')
    report={'extended':extended,'passed':True,'main_runs':315,'main_metric_max_absolute_difference':max_diff,'official_paired_runs':len(runs),'official_checkpoints_or_heads':len(weights),'official_per_cell_rows':len(cells),'main_test_predictions':sum(r['n'] for r in records),'scope':'File integrity, frozen split identity and label joins, and metric recomputation from all published predictions. Fresh model inference is performed by predict and official commands.'}
    (output/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report),flush=True)


def train(args):
    import yaml
    output=output_directory(args.output)
    config=runtime_config(args.device,output)
    if args.smoke:
        from stages.smoke_test import run
        print(json.dumps(run(config,force=True),indent=2))
        return
    cfgdir=output/'config';cfgdir.mkdir(exist_ok=True)
    values=copy.deepcopy(config.experiment);values['repo_root']=str(ROOT)
    (cfgdir/'experiment.yaml').write_text(yaml.safe_dump(values,sort_keys=False))
    (cfgdir/'models.yaml').write_text(yaml.safe_dump({'models':config.models},sort_keys=False))
    (cfgdir/'search_spaces.yaml').write_text(yaml.safe_dump({'search':config.search},sort_keys=False))
    names=['xgboost','mlp','oped','deepprime','pridict2_74bp'] if args.models==['all'] else args.models
    if set(names)-{'xgboost','mlp','oped','deepprime','pridict2_74bp'}:raise ValueError('Unknown trainable baseline')
    env=os.environ.copy();env['PYTHONPATH']=str(ROOT/'src')
    for name in names:
        subprocess.run([sys.executable,'-m',f'models.{name}.run',args.stage,'--config-dir',str(cfgdir)],cwd=ROOT,env=env,check=True)


def rebuild_data(args):
    from urllib.request import urlretrieve
    from pipeline.io import sha256_file
    records=json.loads((ROOT/'data/sources.json').read_text())
    folder=ROOT/'data/raw';folder.mkdir(exist_ok=True)
    inputs={}
    for name,record in records.items():
        supplied=getattr(args,name,None)
        path=Path(supplied).expanduser().resolve() if supplied else folder/Path(record['local_path']).name
        if supplied and not path.is_file():raise FileNotFoundError(path)
        if not path.is_file():
            temporary=path.with_suffix(path.suffix+'.partial')
            try:
                urlretrieve(record['url'],temporary)
                if sha256_file(temporary)!=record['sha256']:raise ValueError(f'Downloaded workbook hash mismatch: {path.name}')
                temporary.replace(path)
            finally:
                temporary.unlink(missing_ok=True)
        if sha256_file(path)!=record['sha256']:raise ValueError(f'Input workbook hash mismatch: {path.name}')
        inputs[name]=path
    env=os.environ.copy();env['PYTHONPATH']=str(ROOT/'src')
    subprocess.run([sys.executable,'-m','unified_data','build-all',
                    '--deepprime',str(inputs['deepprime']),'--pridict2',str(inputs['pridict2']),
                    '--workers',str(args.workers),'--output',str(args.output),
                    '--wide-table',str(args.wide_table)],cwd=ROOT,env=env,check=True)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'design':
        from design import build_parser, run
        run(build_parser().parse_args(sys.argv[2:]))
        return
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('design', help='Generate and rank candidates from an edit-task CSV')
    for command in ['predict','demo']:
        a=sub.add_parser(command,help='Load trained models and run fresh main-group predictions')
        a.add_argument('--device',default='cuda:0');a.add_argument('--models',nargs='+',default=['all'],help='Model names; prism runs the main retrieval method')
        a.add_argument('--cells',nargs='+',default=['A549'] if command=='demo' else None)
        a.add_argument('--seeds',nargs='+',type=int,default=[42] if command=='demo' else None)
        a.add_argument('--limit',type=int,default=16 if command=='demo' else 0,help='First N test rows per run; zero uses all')
        a.add_argument('--pair-batch-size',type=int,default=56)
        a.add_argument('--resources',type=Path,default=ROOT,help='Prepared TabPFN feature and weight resources')
        a.add_argument('--output',default=str(ROOT/f'outputs/{command}'));a.set_defaults(func=predict_main)
    a=sub.add_parser('official',help='Re-run the individual official checkpoints and clean-subset paired evaluation')
    a.add_argument('--device',default='cuda:0');a.add_argument('--output',default=str(ROOT/'outputs/official'));a.set_defaults(func=run_official)
    a=sub.add_parser('verify',help='Verify resources and recompute all reported metrics')
    a.add_argument('--output',default=str(ROOT/'outputs/verification'));a.set_defaults(func=verify_results)
    a=sub.add_parser('train',help='Re-train and adapt the five baseline models')
    a.add_argument('--device',default='cuda:0');a.add_argument('--output',default=str(ROOT/'outputs/training'))
    a.add_argument('--models',nargs='+',default=['all']);a.add_argument('--stage',choices=['profile','search','pretrain','targets','full'],default='full')
    a.add_argument('--smoke',action='store_true',help='Real-data training, checkpoint reload and adaptation smoke test')
    a.set_defaults(func=train)
    a=sub.add_parser('rebuild-data',help='Download frozen workbooks and rebuild the feature table')
    a.add_argument('--workers',type=int,default=8)
    a.add_argument('--deepprime',type=Path,help='Use an existing SHA-256-verified DeepPrime workbook')
    a.add_argument('--pridict2',type=Path,help='Use an existing SHA-256-verified PRIDICT2 workbook')
    a.add_argument('--output',type=Path,default=ROOT/'outputs/rebuilt_data')
    a.add_argument('--wide-table',type=Path,default=ROOT/'data/training_wide.parquet')
    a.set_defaults(func=rebuild_data)
    args=p.parse_args()
    if args.command in {'predict','demo'}:
        args.models=['tabpfn3_policy_per_query_ctx1000' if name.lower()=='prism' else name
                     for name in args.models]
    if hasattr(args,'limit') and args.limit<0:p.error('--limit must be nonnegative')
    if hasattr(args,'pair_batch_size') and args.pair_batch_size<1:p.error('--pair-batch-size must be positive')
    if hasattr(args,'workers') and args.workers<1:p.error('--workers must be positive')
    args.func(args)


if __name__=='__main__':main()
