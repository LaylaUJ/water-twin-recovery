import csv,hashlib,json
import numpy as np
from pathlib import Path
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def demand(p):
 with np.load(p) as d:return hashlib.sha256(d['demand'].tobytes()).hexdigest(),int(d['warnings'].size)
saved=json.loads(Path('lock.json').read_text())
for f,h in saved.items():assert digest(Path(f))==h
assert digest(Path('lock.json')) in Path('hydro.log').read_text()
seen=set();records=[];hold=[]
for k,start,n in [('ct',13000,96),('early',23000,48),('late',33000,48)]:
 for s in list(range(32))+list(range(start,start+n)):
  f=Path(k)/f'c0_{s}.npz';h,w=demand(f)
  assert h not in seen;seen.add(h)
  role='prior' if s<32 else 'calibration' if s<128 else 'test'
  if role=='test':hold.append(h)
  records.append([k,s,role,h,w])
extra=Path('excluded_hashes.txt')
assert sum(a[-1] for a in records)==0
if not extra.exists():
 hist=set()
 for directory in ['phase5','phase6','phase7','phase8','phase10','phase10peak','phase11/ct','phase11/early','phase11/late','phase12/ct','phase12/early','phase12/late']:
  for f in (Path('..')/directory).glob('c0_*.npz'):
   hist.add(demand(f)[0])
 extra.write_text('\n'.join(sorted(hist))+'\n')
prior=set(extra.read_text().splitlines())
assert len(hold)==192 and not prior.intersection(hold)
assert len(records)==288
print('new schedules',len(hold),'overlap',len(prior.intersection(hold)),'earlier unique demand arrays',len(prior),'warnings',sum(a[-1] for a in records))
with open('splits.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('regime id role demand_sha256 warnings'.split());w.writerows(records)
