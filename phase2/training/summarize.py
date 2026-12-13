from pathlib import Path
import csv,json,hashlib
R=Path(__file__).resolve().parents[1];O=R.parent/'results/phase2'
rows=list(csv.DictReader((O/'int8_predictions.csv').open()));cm=[[0]*7 for _ in range(6)];times=[]
for r in rows:
 p=int(r['prediction']);cm[int(r['target'])][p if 0<=p<=5 else 6]+=1;times.append(int(r['inference_us']))
f1=[]
for k in range(6):
 tp=cm[k][k];fp=sum(cm[i][k] for i in range(6) if i!=k);fn=sum(cm[k])-tp;f1.append(2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0)
metrics={'environment':'WSL native C++ INT8 autoregressive inference, no Python server','samples':len(rows),'accuracy':sum(cm[k][k] for k in range(6))/len(rows),'macro_f1':sum(f1)/6,'invalid_rate':sum(cm[k][6] for k in range(6))/len(rows),'mean_inference_ms':sum(times)/len(times)/1000,'workspace_bytes':87008,'model_bytes':(R/'models/routing_int8.bin').stat().st_size,'confusion_matrix':cm}
(O/'native_metrics.json').write_text(json.dumps(metrics,indent=2));print(json.dumps(metrics))
manifest=json.loads((R/'data/manifest.json').read_text());groups=manifest['topology_groups'];sets={k:{json.loads(s)['prompt'] for s in (R/f'data/{k}.jsonl').read_text().splitlines()} for k in groups}
for a,b in [('train','validation'),('train','test'),('validation','test')]:assert not set(groups[a])&set(groups[b]);assert not sets[a]&sets[b]
(O/'leakage_check.json').write_text(json.dumps({'topology_group_overlap':0,'prompt_overlap':0,'counts':{k:len(v) for k,v in sets.items()},'scope':'distinct labeled adjacency matrices; isomorphism-disjoint graphs are not claimed'},indent=2))
lines=[]
for folder in ['models','llm','training','core','host','firmware']:
 for p in sorted((R/folder).rglob('*')):
  if p.is_file() and '__pycache__' not in p.parts:lines.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(R).as_posix())
(O/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n')
