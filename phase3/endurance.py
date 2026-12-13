import subprocess,time,json,csv,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'results/phase3/endurance';O.mkdir(exist_ok=False)
processes=[];handles=[];samples=[];start=time.monotonic();start_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()
for node in 'ABCDE':
 h=open(O/f'{node}.log','w');handles.append(h)
 cmd=[str(R/'phase2/build/host/ndn_udp'),node,'LLM_FORWARDING','0',str(O/f'{node}.csv'),'endurance','600000','590','1000','34000','0','2','0','0']
 processes.append(subprocess.Popen(cmd,stdout=h,stderr=h))
while any(p.poll() is None for p in processes):
 elapsed=time.monotonic()-start;rss={}
 for node,p in zip('ABCDE',processes):
  try:
   status=Path(f'/proc/{p.pid}/status').read_text();rss[node]={line.split(':')[0]:int(line.split()[1]) for line in status.splitlines() if line.startswith(('VmRSS:','VmHWM:'))}
  except FileNotFoundError:pass
 samples.append({'elapsed_seconds':elapsed,'memory_kib':rss})
 (O/'progress.json').write_text(json.dumps({'running':True,'elapsed_seconds':elapsed,'started_utc':start_utc,'alive':sum(p.poll() is None for p in processes),'memory_kib':rss}))
 time.sleep(1)
elapsed=time.monotonic()-start
for h in handles:h.close()
rows=list(csv.DictReader((O/'E.csv').open()));requested=sum(r['action']=='RX' and r['packet_type']=='Interest' and r['face']=='F' for r in rows);delivered=sum(r['action']=='DELIVER' for r in rows)
result={'started_utc':start_utc,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'actual_elapsed_seconds':elapsed,'completed_600_seconds':elapsed>=600 and all(p.returncode==0 for p in processes),'returncodes':[p.returncode for p in processes],'requested':requested,'delivered':delivered,'failed':requested-delivered,'strategy':'LLM_FORWARDING','cache':False,'environment':'five actual Phase 2 C++ processes, Linux loopback UDP','physical_test':False}
(O/'memory_samples.json').write_text(json.dumps(samples));(O/'summary.json').write_text(json.dumps(result,indent=2));(O/'progress.json').write_text(json.dumps(dict(result,running=False)));print(json.dumps(result),flush=True)
