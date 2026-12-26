"""Independent Stage 13 arithmetic. Requires extracted Stage 13 bundle in ../phase13.
Reuses only its observation/forecast generator. No stage statistics or model decisions imported."""
import json,sys,os,csv,hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np
from itertools import zip_longest
dest=Path.cwd()
sys.path[:0]=[str(Path('../phase6/deps').resolve()),str(Path('../phase13').resolve())]
os.chdir('../phase13')
from scipy.stats import t
import ct.core,early.core,late.core
mods=dict(ct=ct.core,early=early.core,late=late.core)
def save(name,rows):
 with (dest/(name+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def read(f):return csv.DictReader(open(f+'.csv'))
def lines(mode):
 for l in range(4):
  for line in open(mode+str(l)+'.jsonl'):yield json.loads(line)
for p,h in json.load(open('lock.json')).items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
profiles=['reference','queue','retry'];gr=['X25519','X25519MLKEM768']
S=np.zeros((3,2,16,14))
for _,(path,n,arms,order,cfg),out in lines('pool'):
 for j,ev in zip(arms,out):
  for i,(dt,row) in zip(order,ev):
   assert row[6]==gr[j] and row[0]==i and dt>cfg[i][3]
   S[profiles.index(path),j,n,i]=dt
assert S.min()>0
B={};seen=set(Path('excluded_hashes.txt').read_text().splitlines())
for r in read('splits'):
 if r['role']!='test':continue
 k=r['regime'];s=int(r['id']);m=mods[k]
 with np.load(k+'/c0_'+str(s)+'.npz') as d:
  digest=hashlib.sha256(d['demand'].tobytes()).hexdigest()
  assert digest==r['demand_sha256'] and digest not in seen and d['warnings'].size==0
  seen.add(digest)
 for x in m.estimates(s):
  z=x['y']-x['p'];v=x['var'];v=np.where(z*z>16*(v+m.R),np.maximum(v,z*z),v)
  assert (abs(x['x']-x['p']-v*z/(v+m.R))<=1).all()
  B[k,s,x['h'],x['age']]=abs(x['x']-x['p'])>1
assert len(B)==2304
print('192 schedules and 2304 hydraulic conditions verified',flush=True)
def network(k):return 'C-Town' if k=='ct' else 'KY4'
def ranks(k,s,h):
 rng=np.random.default_rng(4862+({'ct':83000,'early':1083000,'late':2083000}[k]+s)*100+h)
 a=np.repeat(range(4),[7,4,2,1])[rng.permutation(14)]
 return np.argsort(np.argsort(a,kind='stable'))
M=defaultdict(list);cross=defaultdict(lambda:np.zeros((3,2,16)));maxerr=0
def compare(row,k,s,h,g,path,j,b,order,exp,plan,finish):
 global maxerr
 assert [row[q] for q in 'regime seed slot gap profile group method order'.split()]==list(map(str,[k,s,h,g,path,gr[j],b,' '.join(map(str,order))]))
 assert sorted(order)==list(range(14)) and int(row['late'])==int(finish>2000)
 maxerr=max(maxerr,max(abs(float(row[x])-a) for x,a in zip(['exposure','plan','finish'],[exp,plan,finish])))
 assert maxerr<1e-7
rows=iter(read('replay'));pairs=set()
for l in open('replay.jsonl'):
 (k,s,h,path,n,arms),out=json.loads(l);p=profiles.index(path);ix=ranks(k,s,h)
 assert (k,s,h,p) not in pairs;pairs.add((k,s,h,p))
 assert len(out)==10 and set(map(tuple,arms))=={(g,b) for g in [0,1] for b in 'FDNTQ'}
 for (gi,b),ev in zip(arms,out):
  g=[120,300][gi];order,plan=map(list,zip(*ev));bad=B[k,s,h,g][order]
  times=np.cumsum(S[p][:,:,ix[order]]+plan,axis=2)
  E=times@bad/14
  cross[k,s,b][p]+=E/36
  for j in range(2):
   row=next(rows);compare(row,k,s,h,g,path,j,b,order,E[j,n],sum(plan),times[j,n,-1])
   M['replay',k,s,j,b].append([E[j,n],sum(plan),times[j,n,-1]])
assert len(pairs)==3456 and next(rows,None) is None
rows=iter(read('live'))
for _,(k,s,h,path,arms,cfg),out in lines('live'):
 for (gi,b,j),(plan,ev) in zip(arms,out):
  g=[120,300][gi];order=[a[2][0] for a in ev]
  assert all(a[2][6]==gr[j] for a in ev)
  end=np.array([a[0] for a in ev]);E=end@B[k,s,h,g][order]/14
  compare(next(rows),k,s,h,g,path,j,b,order,E,plan,end[-1]);M['live',k,s,j,b].append([E,plan,end[-1]])
assert next(rows,None) is None and len(M)==2064
print('69120 replay + 288 live arms max discrepancy',maxerr,flush=True)
T=list(read('tests'));report=[];sensitivity=[]
rng=np.random.default_rng(144)
for source in ['replay','live']:
 for net in ['C-Town','KY4']:
  ids=sorted((k,s) for u,k,s,j,b in M if source==u and j==1 and b=='Q' and net==network(k))
  assert len(ids)==(96 if source=='replay' else 12)
  strata=sorted(set((k,s%2) for k,s in ids))
  for b,a,metric in [('D',1.05,0),('D',.8,1),('T',1,0),('D',1,0),('classical Q',1,0)]:
   def key(k,s):return (0,'Q') if b=='classical Q' else (1,b)
   diffs=[];mat=[]
   for reg,par in strata:
    l=[];z=[]
    for k,s in ids:
     if (k,s%2)!=(reg,par):continue
     j0,b0=key(k,s)
     l.append(np.mean(M[source,k,s,1,'Q'],0)[metric]-a*np.mean(M[source,k,s,j0,b0],0)[metric])
     if source=='replay' and not metric:z.append(cross[k,s,'Q'][:,1]-a*cross[k,s,b0][:,j0])
    diffs.append(l);mat.append(z)
   diffs=np.array(diffs);u=diffs.mean();n=diffs.shape[1];v=diffs.var(axis=1,ddof=1)/n/len(strata)**2
   se=np.sqrt(sum(v));df=sum(v)**2/sum(v*v/(n-1)) if se else len(ids)-len(strata)
   upper=u+t.ppf(.95,df)*se
   metricname=['exposure','plan'][metric]
   r,=[r for r in T if r['source']==source and r['network']==net and r['subset']=='all' and r['metric']==metricname and r['comparator']==b and float(r['factor'])==a and r['group']==('hybrid-classical' if b=='classical Q' else gr[1])]
   assert abs(float(r['upper95'])-upper)<1e-8 and abs(float(r['mean'])-u)<1e-8
   report.append(dict(source=source,network=net,comparator=b,factor=a,metric=metricname,estimate=u,upper=upper,df=df,informative=int(se>0)))
   if source=='replay' and not metric:
    A=np.array(mat).reshape(96,48)
    W=np.hstack([rng.multinomial(n,np.ones(n)/n,size=10000) for _ in strata])/96
    J=np.hstack([rng.multinomial(16,np.ones(16)/16,size=10000) for _ in profiles])/16
    samples=np.sum((W@A)*J,axis=1)
    l,r=np.quantile(samples,[.025,.975])
    sensitivity.append(dict(network=net,comparator=b,factor=a,mean=A.sum(1).mean()/16,low=l,high=r))
save('recomputed',report);save('crossed',sensitivity)
print('Verified all 20 planned and selected secondary contrasts and 8 crossed sensitivities.')
