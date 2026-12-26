import csv,sys,numpy as np
from collections import defaultdict
sys.path.insert(0,'../phase6/deps')
from scipy.stats import t
def read(p):
 with open(p+'.csv') as f:return list(csv.DictReader(f))
def save(p,rows):
 with open(p+'.csv','w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def contrast(y,z,factor):
 # dictionaries with (regime, family) arrays in ascending schedule order
 assert y.keys()==z.keys()
 D=[y[k]-factor*z[k] for k in y]
 u=np.mean([d.mean() for d in D])
 v=np.array([d.var(ddof=1)/len(d) for d in D])
 sd=np.sqrt(v.sum())/len(v)
 df=v.sum()**2/sum(x*x/(len(d)-1) for x,d in zip(v,D)) if sd else sum(len(d)-1 for d in D)
 half=t.ppf(.975,df)*sd
 base=np.mean([d.mean() for d in z.values()])
 return dict(factor=factor,ratio=np.mean([d.mean() for d in y.values()])/base if base else None,mean=u,lo95=u-half,hi95=u+half,upper95=u+t.ppf(.95,df)*sd,df=df,p=t.cdf(u/sd,df) if sd else None)
results=[];tests=[];units=[];services=[]
for source in sys.argv[1:] or ['replay','live']:
 raw=read(source);sim=source=='replay';meth='FDNTQ' if sim else 'DTQ'
 metrics=['exposure','plan','finish','late']+(['equal'] if sim else [])
 index=defaultdict(list);seen=set()
 for r in raw:
  k=tuple(r[x] for x in 'regime seed slot gap profile group method'.split())
  assert k not in seen;seen.add(k)
  for label in (['all','impaired' if r['profile']!='reference' else None,r['profile'],r['family'],r['regime'],r['gap']] if sim else ['all']):
   if label:index[r['network'],label,r['group'],r['method']].append(r)
 for net in ['C-Town','KY4']:
  for label in sorted({k[1] for k in index if k[0]==net}):
   ctx=dict(source=source,network=net,subset=label);X={};ids=None
   for group in ['X25519','X25519MLKEM768']:
    for b in meth:
     R=index[net,label,group,b];A=defaultdict(list)
     for r in R:A[r['regime'],r['family'],r['seed']].append([float(r[m]) for m in metrics])
     if ids is None:ids=sorted(A)
     assert ids==sorted(A) and len(set(map(len,A.values())))==1
     M=defaultdict(list)
     for k,f,s in ids:
      a=np.mean(A[k,f,s],0);M[k,f].append(a)
      if label=='all':units.append(dict(**ctx,group=group,method=b,regime=k,family=f,seed=s,**dict(zip(metrics,a))))
     assert len(set(map(len,M.values())))==1
     X[group,b]={m:{k:np.array(v)[:,j] for k,v in M.items()} for j,m in enumerate(metrics)}
     E=np.array([float(r['exposure']) for r in R]);Z=np.vstack([v for v in M.values()])
     results.append(dict(**ctx,group=group,method=b,n=len(ids),windows=len(R),positive=sum(E>0),positive_units=sum(Z[:,0]>0),p95=np.quantile(E,.95),**dict(zip(metrics,Z.mean(0)))))
    for b in meth.replace('Q',''):
     for metric in metrics:
      for factor in ([1,1.05] if b=='D' and metric=='exposure' else [1,.80] if b=='D' and metric=='plan' else [1]):
       tests.append(dict(**ctx,group=group,metric=metric,comparator=b,**contrast(X[group,'Q'][metric],X[group,b][metric],factor)))
   for metric in ['exposure','finish','late']:
    tests.append(dict(**ctx,group='hybrid-classical',metric=metric,comparator='classical Q',**contrast(X['X25519MLKEM768','Q'][metric],X['X25519','Q'][metric],1)))
data=read('measured')
for path in ['reference','queue','retry']:
 for group in ['X25519','X25519MLKEM768']:
  R=[r for r in data if r['profile']==path and r['group']==group]
  e=[float(r['elapsed']) for r in R];assert len(e)==224
  services.append(dict(profile=path,group=group,n=len(e),retries=sum(int(r['retry']) for r in R),mean=np.mean(e),median=np.median(e),p95=np.quantile(e,.95)))
for name,a in [('results',results),('tests',tests),('units',units),('services',services)]:save(name,a)
