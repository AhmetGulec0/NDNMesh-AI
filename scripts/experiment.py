"""Process orchestration and measurements only. All NDN logic runs in C++."""
import argparse,csv,json,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--count',type=int,default=3);p.add_argument('--duration',type=float,default=4);p.add_argument('--interval',type=int,default=800);p.add_argument('--strategy',choices=['FLOODING','SELF_LEARNING'],default='SELF_LEARNING');p.add_argument('--cache',type=int,choices=[0,1],default=0);p.add_argument('--loss',type=int,default=0);p.add_argument('--delay',type=int,default=2);p.add_argument('--kill-b-after',type=float);p.add_argument('--restart-b-after',type=float);p.add_argument('--id',default='udp_smoke');p.add_argument('--base-port',type=int,default=31000);p.add_argument('--start-c-after',type=float);a=p.parse_args()
root=Path(__file__).resolve().parents[1];out=root/'results'/a.id
if not 0<=a.loss<=100 or a.delay<0 or a.duration<=0 or a.count<0 or a.interval<=0:raise SystemExit('Invalid experiment parameters')
if out.exists() and any(out.iterdir()):raise SystemExit('Experiment directory already has evidence; choose a new --id')
out.mkdir(parents=True,exist_ok=True)
processes={};handles=[];commands={}
try:
 for node in 'ABCDE':
  cmd=[str(root/'build/host/ndn_udp'),node,a.strategy,str(a.cache),str(out/f'{node}.csv'),a.id,str(int(a.duration*1000)),str(a.count),str(a.interval),str(a.base_port),str(a.loss),str(a.delay)];commands[node]=cmd
  if node=='C' and a.start_c_after is not None:continue
  h=open(out/f'{node}.log','w');handles.append(h);processes[node]=subprocess.Popen(cmd,stdout=h,stderr=h)
 start=time.monotonic();killed=restarted=False
 while time.monotonic()-start<a.duration+.2:
  elapsed=time.monotonic()-start
  if a.start_c_after is not None and 'C' not in processes and elapsed>=a.start_c_after:
   cmd=commands['C'][:];cmd[6]=str(max(1,int((a.duration-elapsed)*1000)));h=open(out/'C.log','w');handles.append(h);processes['C']=subprocess.Popen(cmd,stdout=h,stderr=h)
  if a.kill_b_after is not None and not killed and elapsed>=a.kill_b_after:processes['B'].terminate();processes['B'].wait();killed=True
  if a.restart_b_after is not None and killed and not restarted and elapsed>=a.restart_b_after:
   cmd=commands['B'][:];cmd[4]=str(out/'B_restart.csv');cmd[6]=str(max(1,int((a.duration-elapsed)*1000)));h=open(out/'B_restart.log','w');handles.append(h);processes['B']=subprocess.Popen(cmd,stdout=h,stderr=h);restarted=True
  time.sleep(.02)
finally:
 for proc in processes.values():
  if proc.poll() is None:proc.terminate()
 for proc in processes.values():proc.wait()
 for h in handles:h.close()
rows=[]
for f in out.glob('*.csv'):
 with f.open() as h:rows.extend(csv.DictReader(h))
deliveries=[r for r in rows if r['node']=='E' and r['action']=='DELIVER'];rtt=[float(r['rtt_ms']) for r in deliveries]
summary={'environment':'five independent C++ processes, real Linux loopback UDP sockets','experiment':vars(a),'received':len(deliveries),'requested':a.count,'delivery_ratio':len(deliveries)/a.count if a.count else None,'rtt_mean_ms':sum(rtt)/len(rtt) if rtt else None,'events':len(rows),'B_terminated':killed,'B_restarted':restarted,'physical_hardware_test':False}
(out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
