import concurrent.futures,datetime,fcntl,json,os,queue,subprocess
from pathlib import Path
ROOT=Path('/home/z/Projects/TFM-Project-cross-literature-64shot')
EXP=ROOT/'workspace/xudongran/experiments/cross_literature_calibration'
OUT=EXP/'results/real_batched_64shot_7gpu_20260910'
PYTHON='/home/z/Projects/TFM-Project/.venv/bin/python'
lock=(OUT/'run.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
(OUT/'launcher.pid').write_text(str(os.getpid()))
(OUT/'rebalanced_launch.json').write_text(json.dumps({'pid':os.getpid(),'started_at':datetime.datetime.now().astimezone().isoformat(),'physical_gpus':[2,3,4,5,6],'logical_shards':7,'checkpoint_policy':'resume existing seven logical shards without repartitioning'},indent=2))
work=queue.Queue()
for seed in range(42,47):
 for shard in range(7):
  if not (OUT/f'seed_{seed}/shard_{shard}/complete.json').exists():work.put((seed,shard))
def worker(device):
 with (OUT/f'rebalanced_gpu{device}.log').open('ab') as log:
  while True:
   try:seed,shard=work.get_nowait()
   except queue.Empty:return
   print(f'GPU {device}: seed {seed} logical shard {shard}',flush=True)
   subprocess.run([PYTHON,str(EXP/'run_calibration.py'),'--stage','run','--device',f'cuda:{device}','--seed',str(seed),'--shard-index',str(shard),'--batch-size','16','--output-dir',str(OUT)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
status=1
try:
 with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
  for future in [executor.submit(worker,d) for d in [2,3,4,5,6]]:future.result()
 subprocess.run([PYTHON,str(EXP/'run_calibration.py'),'--stage','collect','--output-dir',str(OUT)],cwd=ROOT,check=True)
 status=0
finally:
 (OUT/'exit_code').write_text(str(status))
 endpoint=os.environ.get('BARK_ENDPOINT')
 if endpoint:
  payload=json.dumps({'title':'64 shot 补充实验完成' if status==0 else '64 shot 补充实验需要检查','body':'五卡运行已结束，请查看结果目录。'},ensure_ascii=False)
  subprocess.run(['curl','--silent','--show-error','--max-time','15','-X','POST',endpoint,'-H','Content-Type: application/json','--data',payload],check=False)
