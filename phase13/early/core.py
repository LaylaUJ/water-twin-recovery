import numpy as np,math,csv
from pathlib import Path
names=['1T1', '1T2', '1T3', '1T4', '1P460', '1P296', '1P722', '1P805', '1P643', '1P780', '1P651', '1P542', '1P886', '1P102']
variant=0
N=len(names);net=np.array([int(s[0]) for s in names]);tank=np.array(['T' in s for s in names])
eps=np.where(tank,10.,1.);R=np.where(tank,.65**2,.18**2)/eps**2
def load(day):
 v=0 if 100<=day<148 else variant
 with np.load(Path(__file__).parent/f'c{v}_{day}.npz') as d:
  assert d['warnings'].size==0
  return d['x'],d['meta']
def estimates(day):
 x,meta=load(day);rng=np.random.default_rng(10811810+day)
 offset=rng.uniform(-1,1,N)*np.where(tank,.5,.18)
 drift=np.zeros(N);col=np.zeros(N);prev=0;res=np.where(tank,.1,.01)
 for h in range(6):
  start,end,typ,_=meta[0,h];obs=[]
  for t,v in zip(range(start,end+1,10),x[h]):
   dt=t-prev;prev=t;rho=np.exp(-dt/15)
   drift+=np.sqrt(dt/3600)*rng.normal(size=N)*np.where(tank,.05,.01)
   col=rho*col+np.sqrt(1-rho*rho)*rng.normal(size=N)*np.where(tank,.25,.06)
   obs.append(np.round((v+offset+drift+col+rng.normal(size=N)*np.where(tank,.35,.08))/res)*res)
  for age in (120,300):
   j=(300-age)//10
   samples=obs[j:j+13]+[obs[-1]]
   a=R*eps**2;b=np.zeros(N);c=np.where(tank,.25,0.);pred=samples[0].copy();rate=np.zeros(N)
   for z,dt in zip(samples[1:],[10]*12+[age]):
    pred+=dt*rate
    a+=2*dt*b+dt**2*c+np.where(tank,1e-5*dt**3/3,.0003*dt)
    b+=dt*c+np.where(tank,1e-5*dt**2/2,0);c+=np.where(tank,1e-5*dt,0)
    if dt==age:break
    innov=z-pred;v=R*eps**2
    a=np.where(innov**2>16*(a+v),np.maximum(a,innov**2),a)
    den=a+v;pred+=a*innov/den;rate+=b*innov/den
    a*=v/den;c-=b*b/den;b*=v/den
   yield dict(day=day,h=h,age=int(age),kind=['aligned','staggered','opposed'][typ],t=int(end),p=pred/eps,y=samples[-1]/eps,x=x[h,-1]/eps,rate=rate/eps,var=a/eps**2)
def valid(i):
 with np.load(Path(__file__).parent/f"c0_{i}.npz") as d:return d["warnings"].size==0
train=np.array([[r['x']-r['p'] for r in estimates(i)] for i in range(32) if valid(i)])
def params(h):
 v=train[:,h];C=np.cov(v.T)
 # Network blocks, 35% off-diagonal shrinkage, measurement-scale floor
 C=C*(net[:,None]==net[None,:])*.65+np.diag(.35*np.diag(C)+R)
 return v.mean(0),C
priors=[params(h) for h in range(12)]
def update(mu,C,i,delta):
 w=C[:,i]/(C[i,i]+R[i])
 return mu+w*(delta-mu[i]),C-w[:,None]*C[i]
def prob(m,v):
 u=np.sqrt(2*np.maximum(v,1e-12))
 return np.array([.5*(math.erfc((1-a)/b)+math.erfc((1+a)/b)) for a,b in zip(m,u)])
methods=['TwinMax','MaxCost','EnsembleMax','RiskFrozen','RiskNoCost','Dynamic']
def score(method,h,age,rate,var,mu,C,cost):
 if method in ('TwinMax','MaxCost'):
  jump=(ref[:,h,-1]-ref[:,h,-2])/eps
  benefit=np.max(np.abs(jump-rate*age),axis=0)
 elif method=='EnsembleMax':
  benefit=np.max(np.abs(train[:,h]),axis=0)
 else:
  v=np.diag(C);k=var/(var+R)
  benefit=prob(mu,v)-prob((1-k)*mu,(1-k)**2*v+k*k*R)
 return benefit if method in ('TwinMax','RiskNoCost') else benefit/cost
class Ranker:
 def __init__(self,m,h,age,rate,var,cost):
  self.m=m;self.h=h;self.args=(h,age,rate,var);self.cost=cost
  self.mu,self.C=priors[h];self.reorder=m in ('Dynamic','RiskNoCost')
  self.remaining=set(range(N));self.s=None
 def choose(self):
  if self.s is None:
   self.s=score(self.m,*self.args,self.mu,self.C,self.cost)
  i=max(sorted(self.remaining),key=self.s.__getitem__)
  self.remaining.remove(i);return i
 def reveal(self,i,z):
  if self.reorder:
   self.mu,self.C=update(self.mu,self.C,i,z);self.s=None
def correct(priorvar,i,d):
 v=priorvar[i];r=R[i]
 if d*d>16*(v+r):v=max(v,d*d)
 return d*v/(v+r)
def profiles(day,h):
 rng=np.random.default_rng(4862+day*100+h)
 ix=rng.permutation(N)
 # Each tier index maps to a particular loopback path.
 mixed=np.array([0]*7+[1]*4+[2]*2+[3])[ix]
 jitter=rng.integers(0,3,N)
 real=np.where(rng.random(N)<.35,rng.integers(0,4,N),jitter)
 return {'flat':(np.zeros(N,int),np.zeros(N,int)),'mixed':(mixed,mixed),'jitter':(jitter,real)}
def timings():
 D=np.zeros((64,4,2))
 for r in csv.DictReader(open('calibration.csv')):
  D[int(r['pair']),int(r['tier']),int(r['hybrid'])]=float(r['ms'])
 assert np.all(D>0)
 return D[:24].mean(0),D[24:]



