"""One bounded fine-tuning run from ORIGINAL TinyStories, topology-disjoint data."""
import sys,json,time,random,hashlib,itertools
from pathlib import Path
import numpy as np
import torch
import sentencepiece as spm
from model import Transformer,ModelArgs
ROOT=Path(__file__).resolve().parents[1];RESULTS=ROOT.parent/'results/phase2';RESULTS.mkdir(exist_ok=True)
def save(path,obj):path.write_text(json.dumps(obj,indent=2,ensure_ascii=False))
torch.set_num_threads(4);torch.manual_seed(42);rng=random.Random(2026)
edges=list(itertools.combinations(range(5),2))
def graph(code):
 adj=[0]*5
 for k,(a,b) in enumerate(edges):
  if code>>k&1:adj[a]|=1<<b;adj[b]|=1<<a
 reached=1
 for _ in range(5):
  for a in range(5):
   if reached>>a&1:reached|=adj[a]
 return adj if reached==31 else None
graphs=[n for n in range(1024) if graph(n)];rng.shuffle(graphs)
groups={'train':graphs[:500],'validation':graphs[500:614],'test':graphs[614:]};seen=set();data={}
def teacher(features):
 options=[]
 for face,(up,rtt,loss,success,fib,reachable,timeout) in enumerate(features):
  if up and reachable and not timeout and loss<2:options.append((rtt*2+loss*3+(0 if success else 5)-(2 if fib else 0),face))
 return str(min(options)[1]) if options else '5'
for split,count in [('train',10000),('validation',2000),('test',2000)]:
 rows=[]
 while len(rows)<count:
  topology=rng.choice(groups[split]);node=rng.randrange(5);adj=graph(topology);fib=rng.randrange(-1,5);features=[]
  for face in range(5):
   if adj[node]>>face&1:features.append([int(rng.random()<.9),rng.randrange(3),rng.randrange(3),rng.randrange(2),int(face==fib),int(rng.random()<.85),int(rng.random()<.15)])
   else:features.append([0]*7)
  prompt='7'+''.join(str(x) for f in features for x in f)+'='
  if prompt in seen:continue
  seen.add(prompt);rows.append({'topology_id':topology,'node':node,'features':features,'prompt':prompt,'target':teacher(features)})
 data[split]=rows;(ROOT/f'data/{split}.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
save(ROOT/'data/manifest.json',{'seed':2026,'counts':{k:len(v) for k,v in data.items()},'topology_groups':groups,'topology_overlap':0,'prompt_overlap':0,'teacher':'observable-only score; no graph/future state used by teacher','labels':{'0':'A','1':'B','2':'C','3':'D','4':'E','5':'FLOOD'}})
c=torch.load(ROOT/'models/original.pt',map_location='cpu',weights_only=True);args=dict(c['model_args']);args['max_seq_len']=64;args['dropout']=0.0
m=Transformer(ModelArgs(**args));m.load_state_dict({k.removeprefix('_orig_mod.'):v for k,v in c['model'].items()});sp=spm.SentencePieceProcessor(model_file=str(ROOT/'models/tok512.model'))
digits=[sp.encode(str(i))[-1] for i in range(10)]
for rows in data.values():
 for r in rows:
  actual=[sp.bos_id()]+sp.encode(r['prompt']);assert actual==[sp.bos_id(),410]+[digits[int(x)] for x in r['prompt'][:-1]]+[64]
  assert sp.unk_id() not in actual and len(actual)+4<=64
save(RESULTS/'tokenizer.json',{'vocab':sp.vocab_size(),'prompt_tokens':len(actual),'context':64,'digits':digits,'unknown_tokens':0,'parameters':sum(p.numel() for p in m.parameters())})
def tensor(rows):
 xs=[];ys=[]
 for r in rows:
  prefix=[sp.bos_id()]+sp.encode(r['prompt']);target=sp.encode(r['target'])+[sp.eos_id()];xs.append((prefix+target)[:-1]);ys.append([-1]*(len(prefix)-1)+target)
 return torch.tensor(xs),torch.tensor(ys)
@torch.inference_mode()
def predict(rows):
 m.eval();pred=[]
 for start in range(0,len(rows),128):
  batch=rows[start:start+128];x=torch.tensor([[sp.bos_id()]+sp.encode(r['prompt']) for r in batch]);generated=[[] for _ in batch];done=[False]*len(batch)
  for _ in range(6):
   nxt=m(x)[:,-1,:].argmax(-1);x=torch.cat([x,nxt[:,None]],1)
   for j,t in enumerate(nxt.tolist()):
    if not done[j]:generated[j].append(t);done[j]=t==sp.eos_id()
   if all(done):break
  pred += [{'raw':sp.decode(tokens[:-1] if ended else tokens),'eos':ended} for tokens,ended in zip(generated,done)]
 return pred
def metrics(rows,pred):
 cm=[[0]*7 for _ in range(6)];invalid=0
 for r,p in zip(rows,pred):
  valid=p['eos'] and p['raw'] in ['0','1','2','3','4','5'];j=int(p['raw']) if valid else 6;cm[int(r['target'])][j]+=1;invalid+=not valid
 f1=[]
 for k in range(6):
  tp=cm[k][k];fp=sum(cm[i][k] for i in range(6) if i!=k);fn=sum(cm[k])-tp;f1.append(2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0)
 return {'samples':len(rows),'accuracy':sum(cm[i][i] for i in range(6))/len(rows),'macro_f1':sum(f1)/6,'invalid_rate':invalid/len(rows),'confusion_matrix':cm}
result={'environment':'WSL CPU PyTorch','original_sha256':hashlib.sha256((ROOT/'models/original.pt').read_bytes()).hexdigest(),'decoding':'full-vocabulary greedy autoregressive, EOS required, 6-token cap'}
pre=predict(data['test']);result['before']=metrics(data['test'],pre);save(RESULTS/'metrics.json',result);print('BASELINE',result['before'],flush=True)
X,Y=tensor(data['train']);opt=torch.optim.AdamW(m.parameters(),lr=.002,weight_decay=.01);start=time.perf_counter();step=0;history=[]
while step<1200 and time.perf_counter()-start<110:
 m.train();idx=torch.randint(len(X),(48,));m(X[idx],Y[idx]);loss=m.last_loss;opt.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1);opt.step();step+=1
 if step%100==0:history.append({'step':step,'loss':float(loss.detach()),'seconds':time.perf_counter()-start});print(history[-1],flush=True)
torch.save({'model':m.state_dict(),'model_args':args,'step':step,'original_sha256':result['original_sha256']},ROOT/'models/routing.pt');result['training']={'steps':step,'seconds':time.perf_counter()-start,'history':history,'runs':1,'selection':'final checkpoint, no test-based selection'}
post=predict(data['test']);result['after']=metrics(data['test'],post);save(RESULTS/'predictions.json',[dict(target=r['target'],prompt=r['prompt'],**p) for r,p in zip(data['test'],post)]);result['validation']=metrics(data['validation'],predict(data['validation']))
times=[]
for r in data['test'][:20]:
 t=time.perf_counter();predict([r]);times.append((time.perf_counter()-t)*1000)
result['pytorch_inference_ms']={'mean':sum(times)/len(times),'samples':20};result['checkpoint_bytes']=(ROOT/'models/routing.pt').stat().st_size
# Export per-row INT8 and re-evaluate dequantized reference, without training again.
lines=['#pragma once','#include <stdint.h>','struct QMatrix { const int8_t* data; const float* scale; int rows, cols; };'];blob=bytearray();layout={}
def floats(a):return ','.join(format(float(x),'.9e')+'f' for x in a)
with torch.no_grad():
 for name,p in m.named_parameters():
  key=name.replace('.','_');a=p.detach().numpy()
  if a.ndim==2:
   scale=np.maximum(np.abs(a).max(axis=1)/127,1e-12).astype('<f4');q=np.clip(np.rint(a/scale[:,None]),-127,127).astype('i1');lines += [f'alignas(4) static const int8_t {key}_q[]={{'+','.join(map(str,q.ravel()))+'};',f'static const float {key}_s[]={{'+floats(scale)+'};',f'static const QMatrix {key}={{{key}_q,{key}_s,{a.shape[0]},{a.shape[1]}}};'];offset=len(blob);blob.extend(q.tobytes());blob.extend(scale.tobytes());layout[name]={'offset':offset,'bytes':q.nbytes+scale.nbytes};p.copy_(torch.from_numpy(q.astype('f4')*scale[:,None]))
  else:lines += [f'static const float {key}[]={{'+floats(a)+'};'];offset=len(blob);blob.extend(a.astype('<f4').tobytes());layout[name]={'offset':offset,'bytes':a.nbytes}
lines+=['struct LayerWeights { const float *attnorm, *ffnnorm; QMatrix wq,wk,wv,wo,w1,w2,w3; };','static const LayerWeights layer_weights[]={']
for i in range(5):
 k=f'layers_{i}_';lines+=['{'+','.join([k+'attention_norm_weight',k+'ffn_norm_weight']+[k+'attention_'+n+'_weight' for n in ['wq','wk','wv','wo']]+[k+'feed_forward_'+n+'_weight' for n in ['w1','w2','w3']])+'},']
lines+=['};','static const int digit_tokens[10]={'+','.join(map(str,digits))+'};',f'static constexpr int TOKEN_BOS={sp.bos_id()},TOKEN_EOS={sp.eos_id()},TOKEN_SPACE=410;'];(ROOT/'llm/model_data.h').write_text('\n'.join(lines));(ROOT/'models/routing_int8.bin').write_bytes(blob);save(ROOT/'models/int8_layout.json',layout)
result['int8_reference']=metrics(data['test'],predict(data['test']));result['int8_bytes']=len(blob);save(RESULTS/'metrics.json',result)
(ROOT/'data/test_native.tsv').write_text(''.join(r['prompt']+'\t'+r['target']+'\n' for r in data['test']));print('FINAL',json.dumps(result),flush=True)
