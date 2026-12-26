from gate import *
J,K=np.triu_indices(14,1)
P=np.arange(len(J))
tiers={float(v):i for i,v in enumerate(avg)}
tables={}
def build(m,h,n=41):
 # For each probe, pair of remaining sensors and nominal tier pair,
 # integrate the positive benefit of reversing prior precedence.
 mu,C=m.priors[h];p=m.prob(mu,np.diag(C))
 nodes,weights=np.polynomial.hermite.hermgauss(n);weights/=math.sqrt(math.pi)
 table=np.zeros((2,14,len(P),4,4))
 for i in range(14):
  sd=math.sqrt(C[i,i]+m.R[i])
  for x,w in zip(nodes,weights):
   a,H=m.update(mu,C,i,mu[i]+sd*math.sqrt(2)*x)
   q=m.prob(a,np.diag(H))
   d=q[K,None,None]*avg[None,:,None]-q[J,None,None]*avg[None,None,:]
   table[0,i]+=w*np.maximum(d,0);table[1,i]+=w*np.maximum(-d,0)
  table[:,i,(J==i)|(K==i)]=0
 return p,table
def prepare():
 for k,m in models.items():
  for h in range(12):tables[k,h]=build(m,h)
def choice(p,A,c):
 t=np.array([tiers[x] for x in c])
 diff=c[:,None]*p[None,:]-p[:,None]*c[None,:]
 penalty=np.maximum(diff,0).sum(1)
 # For j before k, gain = max(c_j*q_k - c_k*q_j,0).
 # Reverse orientation needs the opposite positive part. Store both
 # explicitly to avoid subtracting a prior mean from quadrature.
 swap=(p[J]/c[J]<p[K]/c[K])
 gain=np.where(swap,A[1][:,P,t[J],t[K]],A[0][:,P,t[J],t[K]]).sum(1)
 return (gain-penalty)/14
class Probe:
 def __init__(self,b,k,m,r,c):
  self.b=b;self.c=c;self.m=m;self.h=2*r['h']+int(r['age']==300)
  p,A=tables[k,self.h];self.p=p
  g=int(np.argmax(p/c));i=g;self.gain=None
  if b in 'VB':
   v=choice(p,A,c)
   i=int(np.argmax(v)) if v.max()>v[g]+1e-10 else g
   self.gain=float(v[i]-v[g])
  self.first=i;self.active=b in 'QV';self.queue=[i];self.j=0
 def next(self):
  i=self.queue[self.j];self.j+=1;return i
 def reveal(self,i,z):
  if self.j!=1:return
  p=self.p
  if self.active:
   a,H=self.m.update(*self.m.priors[self.h],i,z)
   p=self.m.prob(a,np.diag(H))
  s=-p/self.c;s[i]=np.inf
  self.queue.extend(np.argsort(s,kind='stable')[:-1].tolist())
def make(b,k,m,r,c):
 return Probe(b,k,m,r,c) if b in 'TQBV' else Gate(b,k,m,r,c)
