import os,sys,subprocess,hashlib,json
from pathlib import Path
if len(sys.argv)==1:
 from gate import verify,sha
 verify();print(sha('lock.json'),flush=True)
 jobs=[subprocess.Popen([sys.executable,'generate_all.py',str(i)],stdout=open(f'gen{i}.log','w'),stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) for i in range(4)]
 assert [p.wait() for p in jobs]==[0]*4
 import numpy as np
 hist=set()
 for k in ['ct','early','late']:
  for f in Path(k).glob('c0_*.npz'):
   with np.load(f) as d:
    v=hashlib.sha256(d['demand'].tobytes()).hexdigest();assert v not in hist
    hist.add(v)
    if d['warnings'].size:print(f,d['warnings'][:2])
 assert len(hist)==288
 print('distinct',len(hist))
else:
 import importlib
 for k,start,n in [('ct',13000,96),('early',23000,48),('late',33000,48)]:
  os.chdir(k)
  gen=importlib.import_module(k+'.generate')
  for i in range(start+int(sys.argv[1]),start+n,4):
   if not Path(f'c0_{i}.npz').exists():gen.simulate(i,0)
  os.chdir('..')
