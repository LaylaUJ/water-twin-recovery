import csv,json,hashlib
from pathlib import Path
from collections import Counter
lock=json.loads(Path('lock.json').read_text())
for name,digest in lock.items():assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest
for k in ['hydro','pool','live']:
 assert hashlib.sha256(Path('lock.json').read_bytes()).hexdigest() in Path(k+'.log').read_text()
for mode in ['pool','live']:
 total=Counter()
 for i in range(4):
  for line in open(f'{mode}{i}.jsonl'):
   idx,block,results=json.loads(line)
   if mode=='live':
    k,s,h,path,arms,cfg=block
    assert Counter(tuple(arm) for arm in arms)==Counter((g,b,j) for g in (0,1) for b in 'QTD' for j in range(2))
   else:
    path,n,arms,order,cfg=block
    assert sorted(arms)==[0,1]
   assert len(results)==len(arms)
   failures=sum(a[2] for a in cfg)
   assert failures==(2 if path=='retry' else 0)
   for a in results:
    events=a[1] if mode=='live' else a
    times=[e[-2] for e in events]
    assert len(events)==14
    if mode=='live':assert all(t[0]>0 and t[1]>0 and t[0]>=t[1] for t in events)
    total[path,'deliveries']+=len(times)
    total[path,'retries']+=failures
 print(mode,total)
assert sum(1 for row in open('replay.jsonl'))==3456
print('lock and measurement checks passed')
