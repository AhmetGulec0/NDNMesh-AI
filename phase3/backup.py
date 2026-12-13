"""Create final project backup without SDK/build caches or credentials."""
from pathlib import Path
import zipfile,hashlib,json,datetime
R=Path(__file__).resolve().parents[1]
target=Path('C:/Users/Asus/OneDrive/Masaüstü/NDNMesh-AI-PHASE3-FINAL.zip')
keep={'phase3/build/ndn_live','phase2/build/host/ndn_udp'}
skip={'build','.git','__pycache__','.venv','venv','node_modules'}
files=[]
for p in R.rglob('*'):
 if not p.is_file():continue
 rel=p.relative_to(R)
 if rel.as_posix() not in keep and any(part in skip or part.startswith('build-') for part in rel.parts):continue
 if p.suffix.lower()=='.zip' or p.name in {'.env','credentials.json','wifi_private.json'}:continue
 files.append((p,rel))
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for p,rel in files:z.write(p,'NDNMesh-AI/'+rel.as_posix())
with zipfile.ZipFile(target) as z:
 bad=z.testzip();assert bad is None,bad
summary={'archive':str(target),'bytes':target.stat().st_size,'files':len(files),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'zip_crc_verified':True,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'excluded':'SDK/build caches, virtual environments, zip archives and credential filenames; compiled phase3 host and phase2 host retained'}
(R/'results/phase3/backup_manifest.json').write_text(json.dumps(summary,indent=2));target.with_suffix('.sha256.txt').write_text(summary['sha256']+'  '+target.name+'\n');print(json.dumps(summary))
