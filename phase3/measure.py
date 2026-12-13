from pathlib import Path
import json,subprocess,time,csv,statistics,math,concurrent.futures
R=Path(__file__).resolve().parents[1];OUT=R/'results/phase3';EXE=R/'phase3/build/ndn_live'
STRATEGIES=['FLOODING','SELF_LEARNING','LLM_FORWARDING']
def events(directory):
 rows=[]
 for f in directory.glob('*.jsonl'):
  for line in f.read_text().splitlines():
   try:rows.append(json.loads(line))
   except json.JSONDecodeError:pass
 return sorted(rows,key=lambda r:r['time_ms'])
def summarize(directory,consumer,expected,extra=None):
 rows=events(directory);req=[r for r in rows if r['node']==consumer and r['action']=='REQUEST'];deliver=[r for r in rows if r['node']==consumer and r['action']=='DELIVER'];byid={r['request_id']:r for r in deliver};ledger=[]
 for q in req:
  d=byid.get(q['request_id']);ledger.append({'request_id':q['request_id'],'issued_ms':q['time_ms'],'name':q['name'],'success':d is not None,'rtt_ms':d['time_ms']-q['time_ms'] if d else None})
 with (directory/'requests.csv').open('w') as f:
  writer=csv.DictWriter(f,fieldnames=['request_id','issued_ms','name','success','rtt_ms']);writer.writeheader();writer.writerows(ledger)
 rtt=sorted(r['rtt_ms'] for r in ledger if r['success']);model=[r for r in rows if r['action']=='MODEL'];inf=[r['inference_us']/1000 for r in model];fallback=[r for r in rows if r['action']=='FALLBACK'];occ=[r for r in rows if r['action']=='OCCUPANCY'];cache=[r for r in rows if r['action']=='CACHE'];interest_rx=[r for r in rows if r['action']=='RX' and r['kind']=='Interest']
 result={'experiment':directory.name,'requested':len(req),'planned':expected,'successful':len(rtt),'failed':len(req)-len(rtt),'not_issued':expected-len(req),'satisfaction_rate':len(rtt)/expected if expected else None,'mean_rtt_ms':statistics.mean(rtt) if rtt else None,'median_rtt_ms':statistics.median(rtt) if rtt else None,'p95_rtt_ms':rtt[math.ceil(.95*len(rtt))-1] if rtt else None,'rtt_denominator':'successful Interests only; failures retained in requests.csv and satisfaction denominator','wire_packets':sum(r['action']=='WIRE_TX' for r in rows),'cache_hits':len(cache),'cache_hit_rate_per_interest_rx':len(cache)/len(interest_rx) if interest_rx else 0,'consumer_cache_hit_rate':sum(r['node']==consumer for r in cache)/len(req) if req else 0,'model_decisions':len(model),'fallback_events':len(fallback),'fallback_events_per_model_decision':len(fallback)/len(model) if model else None,'mean_llm_inference_ms':statistics.mean(inf) if inf else None,'p95_llm_inference_ms':sorted(inf)[math.ceil(.95*len(inf))-1] if inf else None,'peak_rss_kib_by_node':{n:max([r['rss_peak_kib'] for r in occ if r['node']==n],default=0) for n in 'ABCDE'},'occupancy':{},'physical_test':False}
 for field,capacity in [('pit',16),('fib',8),('cs',8)]:
  values=[r.get(field,0) for r in occ];result['occupancy'][field]={'capacity_per_node':capacity,'sampled_mean_fraction':statistics.mean(values)/capacity if values else None,'sampled_max_fraction':max(values,default=0)/capacity}
 if extra:result.update(extra)
 (directory/'summary.json').write_text(json.dumps(result,indent=2));return result
def stop(procs):
 for p in procs.values():
  if p.poll() is None:
   try:p.stdin.write('STOP\n');p.stdin.flush()
   except (BrokenPipeError,OSError):pass
 for p in procs.values():
  try:p.wait(timeout=2)
  except subprocess.TimeoutExpired:p.terminate();p.wait()
def run(strategy,hops,cache,port,failure=False):
 name=f'{strategy}_h{hops}_cs{cache}'+('_failure' if failure else '');d=OUT/name;procs={};handles=[];consumer={1:'B',2:'D',3:'E'}[hops];count=20 if failure else 100
 if (d/'summary.json').exists():return json.loads((d/'summary.json').read_text())
 if d.exists():
  assert d.resolve().parent==OUT.resolve()
  summarize(d,consumer,count,{'interrupted':True,'reason':'Transient WSL snapshot read OSError; incomplete run retained'})
  d.rename(OUT/(name+'_interrupted_'+str(time.time_ns())))
 d.mkdir(exist_ok=False)
 def start(node):
  log=open(d/f'{node}.log','a');handles.append(log);cmd=[str(EXE),node,str(port),strategy,str(cache),str(d),str(hops),str(count),'250','90000'];procs[node]=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=log,stderr=log,text=True)
 try:
  for n in 'ABCDE':
   if failure and n=='C':continue
   start(n)
  began=time.monotonic();down_at=None;up=False
  while time.monotonic()-began<85:
   elapsed=time.monotonic()-began
   if failure and not up and elapsed>=1.0:start('C');up=True
   if failure and down_at is None and elapsed>=1.3:down_at=time.monotonic_ns()//1000000;procs['B'].terminate();procs['B'].wait()
   try:state=json.loads((d/f'{consumer}.state.json').read_text())
   except (OSError,json.JSONDecodeError):state={}
   if state.get('requests',0)>=count and not state.get('pending',True):time.sleep(.15);break
   if procs[consumer].poll() is not None:break
   time.sleep(.05)
 finally:stop(procs);[h.close() for h in handles]
 extra={'strategy':strategy,'hops':hops,'cache_enabled':bool(cache),'seed_core':42,'seed_transport':'no loss; fixed 2 ms delay','elapsed_seconds':time.monotonic()-began}
 if failure:
  rows=events(d);after=[r for r in rows if r['node']==consumer and r['action']=='DELIVER' and r['time_ms']>=down_at];extra.update({'B_down_ms':down_at,'recovery_to_first_data_ms':after[0]['time_ms']-down_at if after else None,'D_learned_faces':[chr(r['face']+65) for r in rows if r['node']=='D' and r['action']=='FIB']})
 return summarize(d,consumer,count,extra)
def lane(strategy,index):
 results=[]
 for hops in (1,2,3):
  for cache in (0,1):
   result=run(strategy,hops,cache,35000+index*100);results.append(result);print(json.dumps(result),flush=True)
 results.append(run(strategy,3,0,35000+index*100,True));return results
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=sum(list(pool.map(lambda x:lane(*x),[(s,i) for i,s in enumerate(STRATEGIES)])),[])
 (OUT/'performance.json').write_text(json.dumps(results,indent=2));print('MEASUREMENTS_DONE',flush=True)
