import csv,numpy as np,sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0,'../phase6/deps')
from scipy.stats import t
def read(name):return list(csv.DictReader(open('../'+name+'.csv')))
out=[]
def aggregate(stage,network,policy,data):
 out.append([stage,network,policy,len(data),np.mean(data)])
for num,f,field in [(1,'timings','arrival_ms'),(2,'phase2/mqtt','delivered')]:
 w=[r for r in read(f) if r['n']=='128']
 for g in ['X25519','X25519MLKEM768']:
  a=[float(r[field]) for r in w if r['group']==g];assert len(a)==5120;aggregate(num,'burst',g,a)
for stage,name in [(3,'arms'),(4,'replay'),(5,'arms'),(8,'replay'),(10,'replay'),('10peak','replay'),(11,'replay'),(12,'replay')]:
 X=defaultdict(list)
 for r in read('phase'+str(stage)+'/'+name):
  if stage==3 and r['demand']=='100':continue
  if stage==4 and (r['hybrid']!='1' or r['slots']!='1'):continue
  X[r.get('network','mixed' if stage in [3,4] else 'KY4' if str(stage).startswith('10') else 'C-Town'),r.get('method',r.get('policy'))].append(float(r['exposure_ms' if stage==3 else 'exposure']))
 for (net,b),vals in sorted(X.items()):aggregate(stage,net,b,vals)
with open('history.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['stage','network','arm','rows','mean_ms']);w.writerows(out)
with open('equivalence.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['stage','network','n','ratio','p_tost','lo90','hi90'])
 for stage in [6,7]:
  d=defaultdict(list)
  for r in read('phase6/units' if stage==6 else 'phase7/windows'):
   if stage==6 and r['stage']=='new' and r['metric']=='exposure':d[r['network'],r['unit']].append([float(r['Frozen']),float(r['Dynamic'])])
   if stage==7 and r['hybrid']=='1':d[r['network'],r['seed']].append([float(r['F']),float(r['D'])])
  for net in ['Net1','Net2','Net3','C-Town']:
   a,b=np.array([np.mean(v,0) for (k,i),v in d.items() if k==net]).T;n=len(a)
   test=lambda v:t.sf(v.mean()*np.sqrt(n)/v.std(ddof=1),n-1)
   p=max(test(a-.95*b),test(1.05*b-a));A,B=a.mean(),b.mean();U=np.cov(a,b)*t.ppf(.95,n-1)**2/n
   lo,hi=sorted(np.roots([B**2-U[1,1],2*(U[0,1]-A*B),A*A-U[0,0]]))
   w.writerow([stage,net,n,A/B,p,lo,hi])
   r,=[r for r in read('phase6/results' if stage==6 else 'phase7/tests') if r['network']==net and (r.get('analysis')=='primary' or (r.get('stage')=='new' and r['metric']=='exposure'))]
   assert abs(p-float(r['p5' if stage==7 else 'p_TOST']))<1e-6 and abs(lo-float(r['lo90']))<1e-6 and abs(hi-float(r['hi90']))<1e-6
