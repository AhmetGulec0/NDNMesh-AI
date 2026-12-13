"""Short comparable local UDP experiments, no simulated success fabrication."""
from pathlib import Path
import subprocess,time,csv,json,concurrent.futures
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT.parent/'results/phase2';exe=ROOT/'build/host/ndn_udp'
strategies=['FLOODING','SELF_LEARNING','LLM_FORWARDING']
def run(strategy,case,port):
 directory=OUT/(case+'_'+strategy);directory.mkdir(exist_ok=False);procs={};logs=[];commands={};duration=4.0;count=3
 try:
  for node in 'ABCDE':
   cmd=[str(exe),node,strategy,'0',str(directory/f'{node}.csv'),case,str(int(duration*1000)),str(count),'1000',str(port),'20' if case=='loss' else '0','2','200' if case=='B_delay' else '0','1' if case=='invalid_injection' else '0'];commands[node]=cmd
   if case=='failure' and node=='C':continue
   log=open(directory/f'{node}.log','w');logs.append(log);procs[node]=subprocess.Popen(cmd,stdout=log,stderr=log)
  start=time.monotonic();killed=False
  while time.monotonic()-start<duration+.2:
   elapsed=time.monotonic()-start
   if case=='failure' and 'C' not in procs and elapsed>=.7:
    cmd=commands['C'][:];cmd[6]=str(int((duration-elapsed)*1000));log=open(directory/'C.log','w');logs.append(log);procs['C']=subprocess.Popen(cmd,stdout=log,stderr=log)
   if case=='failure' and not killed and elapsed>=.9:procs['B'].terminate();procs['B'].wait();killed=True
   time.sleep(.01)
 finally:
  for p in procs.values():
   if p.poll() is None:p.terminate()
  for p in procs.values():p.wait()
  for log in logs:log.close()
 rows=[]
 for f in directory.glob('*.csv'):
  with f.open() as handle:rows.extend(csv.DictReader(handle))
 delivered=[r for r in rows if r['node']=='E' and r['action']=='DELIVER'];fallback=[r for r in rows if r['action']=='FALLBACK'];models=[r for r in rows if r['action']=='MODEL'];rtt=[float(r['rtt_ms']) for r in delivered]
 summary={'case':case,'strategy':strategy,'requested':count,'delivered':len(delivered),'rtt_mean_ms':sum(rtt)/len(rtt) if rtt else None,'tx':sum(r['action']=='TX' for r in rows),'fallbacks':len(fallback),'model_calls':len(models),'fallback_reasons':sorted(set(r['reason'] for r in fallback)),'fault_injection_after_real_inference':case=='invalid_injection','D_learned_faces':[r['face'] for r in rows if r['node']=='D' and r['action']=='FIB'],'physical_test':False}
 (directory/'summary.json').write_text(json.dumps(summary,indent=2));return summary
all_results=[]
for case in ['normal','failure','B_delay','loss']:
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  futures=[pool.submit(run,s,case,32000+i*100) for i,s in enumerate(strategies)]
  for f in futures:result=f.result();all_results.append(result);print(result,flush=True)
all_results.append(run('LLM_FORWARDING','invalid_injection',32300))
(OUT/'network_comparison.json').write_text(json.dumps(all_results,indent=2));print('NETWORK_DONE',flush=True)
