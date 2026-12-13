"""Independent fixture/digest checks and aggregation of measured evidence."""
from pathlib import Path
import hashlib,json,re
root=Path(__file__).resolve().parents[1];r=root/'results'
i=(r/'interest.bin').read_bytes()
reference=bytes.fromhex('0527071208046d657368080141080470696e67080131210012000a04123456780c0400010000220108')
d=(r/'data.bin').read_bytes()
# This is a fixed fixture, not a second NDN implementation.
checks={'Interest_reference_hex':i==reference,'Data_digest_independent_hashlib':d[1]==253 and hashlib.sha256(d[4:-34]).digest()==d[-32:]}
(r/'independent_checks.json').write_text(json.dumps(checks,indent=2));assert all(checks.values()),checks
text=(r/'core_tests.txt').read_text();m=re.search(r'SUMMARY passed=(\d+) failed=(\d+) sizeof_Node=(\d+)',text)
summary={'core_tests_passed':int(m[1]),'core_tests_failed':int(m[2]),'host_node_bytes':int(m[3]),'independent_fixture_checks':checks,'sanitizers_clean':(r/'sanitizer_stderr.txt').read_text()=='','udp_experiments':[json.loads(f.read_text()) for f in sorted(r.glob('udp_*/summary.json'))],'physical_card_test':False,'long_duration_test_executed':False,'hundred_interest_experiments_executed':False,'LLM_integrated':False}
(r/'SUMMARY.json').write_text(json.dumps(summary,indent=2))
hashes=[]
for folder in ['core','host','firmware','tests','scripts','docs','delivery']:
 for f in sorted((root/folder).rglob('*')):
  if f.is_file():hashes.append(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+str(f.relative_to(root)))
(r/'SHA256SUMS.txt').write_text('\n'.join(hashes)+'\n');print(json.dumps({'checks':checks,'core':[m[1],m[2]],'udp_experiments':len(summary['udp_experiments'])}))
