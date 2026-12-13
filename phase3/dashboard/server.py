"""Local-only UI; owns real C++ UDP processes, never implements NDN or inference."""
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import subprocess,json,time,threading,fcntl,statistics,signal,atexit,urllib.parse
R=Path(__file__).resolve().parents[2];OUT=R/'results/phase3';EXE=R/'phase3/build/ndn_live'
OUT.mkdir(parents=True,exist_ok=True)
lock_file=(OUT/'dashboard.lock').open('w')
try:fcntl.flock(lock_file,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit('Dashboard already running')
guard=threading.RLock();procs={};paths={};handles=[];offsets={};recent=[];counter=0;run=None;strategy='LLM_FORWARDING';cache=True;totals={};rtts=[];temperature=None;last_model=None;generation=0
def stop_node(node):
 p=procs.get(node)
 if p and p.poll() is None:
  try:p.stdin.write('STOP\n');p.stdin.flush();p.wait(timeout=1)
  except (BrokenPipeError,subprocess.TimeoutExpired):p.terminate();p.wait()
def stop_all():
 with guard:
  for node in list(procs):stop_node(node)
def start_node(node):
 if node in procs and procs[node].poll() is None:return
 directory=run/(node+'_'+str(time.monotonic_ns()));directory.mkdir();paths[node]=directory;log=(directory/'process.log').open('w');handles.append(log)
 procs[node]=subprocess.Popen([str(EXE),node,'37000',strategy,str(int(cache)),str(directory),'3','0','250','43200000'],stdin=subprocess.PIPE,stdout=log,stderr=log,text=True)
def configure(s,c):
 global run,strategy,cache,totals,rtts,temperature,last_model,generation
 with guard:
  stop_all();strategy=s;cache=c;generation+=1;run=OUT/('dashboard_'+str(time.time_ns()));run.mkdir();totals={'requested':0,'delivered':0,'fallbacks':0,'model_calls':0,'wire_packets':0};rtts=[];temperature=None;last_model=None;recent.clear();offsets.clear()
  (run/'configuration.json').write_text(json.dumps({'strategy':s,'cache':c,'physical_test':False,'seed':42}))
  for n in 'ABCDE':start_node(n)
def collect():
 global counter,temperature,last_model
 for n,directory in list(paths.items()):
  f=directory/(n+'.jsonl')
  if not f.exists():continue
  with f.open() as h:
   h.seek(offsets.get(str(f),0))
   while True:
    start=h.tell();line=h.readline()
    if not line or not line.endswith('\n'):h.seek(start);break
    try:e=json.loads(line)
    except json.JSONDecodeError:continue
    counter+=1;e['id']=counter;recent.append(e)
    a=e['action']
    if a=='REQUEST' and n=='E':totals['requested']+=1
    if a=='DELIVER' and n=='E':totals['delivered']+=1;rtts.append(e['rtt_ms']);temperature=e['content'] if e.get('content','').startswith('synthetic_sensor:') else temperature
    if a=='FALLBACK':totals['fallbacks']+=1
    if a=='MODEL':totals['model_calls']+=1;last_model=e
    if a=='WIRE_TX':totals['wire_packets']+=1
   offsets[str(f)]=h.tell()
 if len(recent)>1000:del recent[:-1000]
def state(after):
 with guard:
  collect();nodes={}
  for n in 'ABCDE':
   try:s=json.loads((paths[n]/(n+'.state.json')).read_text())
   except (OSError,json.JSONDecodeError):s={}
   nodes[n]={'alive':procs[n].poll() is None,**s}
  history=[]
  for f in OUT.glob('*_h*_cs*/summary.json'):
   try:history.append(json.loads(f.read_text()))
   except json.JSONDecodeError:pass
  return {'now_ms':time.monotonic_ns()//1000000,'generation':generation,'strategy':strategy,'cache':cache,'nodes':nodes,'events':[e for e in recent if e['id']>after and e['action']!='OCCUPANCY'],'cursor':counter,'totals':totals,'mean_rtt_ms':statistics.mean(rtts) if rtts else None,'success_rate':totals['delivered']/totals['requested'] if totals['requested'] else None,'temperature':temperature,'model':last_model,'history':history,'environment':'Gerçek C++ / yerel UDP. Fiziksel Pico testi değildir.'}
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send(self,status,data,ctype='application/json; charset=utf-8'):
  b=data.encode() if isinstance(data,str) else json.dumps(data,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
 def do_GET(self):
  u=urllib.parse.urlparse(self.path)
  if u.path=='/api/state':
   try:self.send(200,state(int(urllib.parse.parse_qs(u.query).get('after',['0'])[0])))
   except (ValueError,BrokenPipeError):pass
  elif u.path=='/':self.send(200,(Path(__file__).parent/'index.html').read_text(), 'text/html; charset=utf-8')
  else:self.send(404,{'error':'Bulunamadı'})
 def do_POST(self):
  # Loopback binding + same-origin check; other web sites cannot control the network.
  if self.headers.get('Origin') not in (None,'http://127.0.0.1:8765','http://localhost:8765'):self.send(403,{'error':'Origin'});return
  try:
   length=int(self.headers.get('Content-Length','0'))
   if length>2048:raise ValueError('İstek çok büyük')
   body=json.loads(self.rfile.read(length) or '{}')
   with guard:
    if self.path=='/api/config':
     s=body.get('strategy',strategy)
     if s not in ('FLOODING','SELF_LEARNING','LLM_FORWARDING'):raise ValueError('Strateji')
     configure(s,bool(body.get('cache',cache)))
    elif self.path=='/api/node':
     n=body.get('node')
     if n not in ('B','C'):raise ValueError('Düğüm')
     collect();start_node(n) if body.get('on') else stop_node(n)
    elif self.path=='/api/request':
     name=body.get('name','/mesh/A/ping/1')
     if name not in ('/mesh/A/ping/1','/mesh/A/temp/42'):raise ValueError('Veri adı')
     procs['E'].stdin.write('REQ '+name+'\n');procs['E'].stdin.flush()
    elif self.path=='/api/stop':stop_all()
    elif self.path=='/api/shutdown':stop_all();threading.Thread(target=httpd.shutdown,daemon=True).start()
    else:raise ValueError('Komut')
   self.send(200,{'ok':True})
  except (ValueError,KeyError,BrokenPipeError) as e:self.send(400,{'error':str(e)})
configure('LLM_FORWARDING',True);atexit.register(stop_all)
httpd=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
def terminate(*_):stop_all();threading.Thread(target=httpd.shutdown,daemon=True).start()
signal.signal(signal.SIGTERM,terminate);signal.signal(signal.SIGINT,terminate)
print('http://127.0.0.1:8765',flush=True)
try:httpd.serve_forever(poll_interval=.2)
finally:stop_all();httpd.server_close();[h.close() for h in handles]

