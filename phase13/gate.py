import numpy as np,math,json,csv,hashlib,functools,time
from pathlib import Path
import ct.core,early.core,late.core
from base import Policy,assess
models={'ct':ct.core,'early':early.core,'late':late.core}
starts={'ct':13000,'early':23000,'late':33000}
pathseeds={'ct':83000,'early':1083000,'late':2083000}
paths=['flat','mixed','jitter']
avg=ct.core.timings()[0][:,1]
clock=lambda:time.perf_counter_ns()/1e6
def domain(k):return 'C-Town' if k=='ct' else 'KY4'
def save(file,rows):
 with open(file+'.csv','w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def read(file):
 with open(file+'.csv') as f:return list(csv.DictReader(f))
@functools.cache
def episodes(k,s):
 a=list(models[k].estimates(s))
 for b,c in zip(a[::2],a[1::2]):
  assert b['age']==120 and c['age']==300 and b['t']==c['t'] and all(np.array_equal(b[z],c[z]) for z in ['x','y'])
 return a
def setup(k,s,h,g,path):
 m=models[k];r=episodes(k,s)[h*2+g]
 nom,a=m.profiles(pathseeds[k]+s,h)[path]
 return m,r,avg[nom],a
@functools.cache
def prior(k,h,g):
 m=models[k];mu,C=m.priors[h*2+g];p=m.prob(mu,np.diag(C))
 return p,float(p.sum()),np.sqrt(np.diag(C)+m.R),mu
def features(k,r,c,i,z,include):
 g=int(r['age']==300);p,risk,sd,mu=prior(k,r['h'],g)
 u=(risk-p[i])/13;v=float(c.mean())/100;w=float(c.std())/100
 rate=math.log1p(abs(r['rate'][i])*r['age']/models[k].eps[i])
 f=[g,float(k=='late'),u,float(p[i]),v,w,float(c[i])/100,float(models[k].tank[i]),rate,g*v,g*w,u*v,u*w,g*u]
 if include:
  a=math.log1p(abs(z));b=min(5.,abs((z-mu[i])/sd[i]))
  f.extend([a,b,g*a,g*b,a*v,b*w,a*u,b*u])
 return f
@functools.cache
def params(net,key):
 d=json.loads(Path('model.json').read_text())[net][key]
 return np.array(d['slope']),d['intercept']
class Gate(Policy):
 def __init__(self,method,k,m,r,c):
  super().__init__(method,r,c,m);self.regime=k;self.r={j:r[j] for j in ['h','age','rate']}
 def reveal(self,i,z):
  if self.k not in ('N','A'):return super().reveal(i,z)
  if self.gain is None:
   x=features(self.regime,self.r,self.cost,i,z,self.k=='N')
   b,a=params(domain(self.regime),self.k)
   self.gain=float(b@x+a);self.active=self.q.reorder=self.gain>.01
  self.q.reveal(i,z)
def warm():
 for k in models:
  for h in range(6):
   for g in range(2):prior(k,h,g)
  for j in 'NA':params(domain(k),j)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify():
 for name,digest in json.loads(Path('lock.json').read_text()).items():assert sha(name)==digest,name
def ids(k):
 return [s for s in range(starts[k],starts[k]+(96 if k=='ct' else 48)) if models[k].valid(s)]
