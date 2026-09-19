"""Run a bundled research workflow from the portable submission root."""
from pathlib import Path
import argparse
import os
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
EXPERIMENTS=ROOT/'research/team/experiments'
ROUTES={
 'hela-context':['-m','experiments.cross_cell_context.run'],
 'cross-literature':[str(EXPERIMENTS/'cross_literature_calibration/run_calibration.py')],
 'mechanism':[str(EXPERIMENTS/'tabpfn_feature_mechanism/run.py')],
 'alignment':[str(EXPERIMENTS/'tfm_next_step_validation/01_tfm_optiprime_pseudorate_alignment/run.py')],
 'optiprime':[str(EXPERIMENTS/'optiprime_eval/run_all.py')],
 'few-shot':[str(ROOT/'projects/unify_tfm/run_real_benchmark.py')],
}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('experiment',choices=ROUTES)
 p.add_argument('arguments',nargs=argparse.REMAINDER)
 a=p.parse_args()
 env=os.environ.copy()
 env['PYTHONPATH']=os.pathsep.join(map(str,[ROOT/'research/team',ROOT/'src']))
 env['TFM_TABPFN_WEIGHTS']=str(ROOT/'models/tabpfn-v3-regressor-v3_default.ckpt')
 env['TABPFN_MODEL_CACHE_DIR']=str(ROOT/'models')
 env['TFM_OPTIPRIME_DATA']=str(ROOT/'data/optiprime/41587_2026_3261_MOESM3_ESM.xlsx')
 env['OPTIPRIME_REPO']=str(ROOT/'third_party/OptiPrime')
 raise SystemExit(subprocess.call([sys.executable,*ROUTES[a.experiment],*a.arguments],cwd=ROOT,env=env))
