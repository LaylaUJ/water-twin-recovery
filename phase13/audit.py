from trial import *
from itertools import zip_longest
def check(m,r,c,k,b,order):
 assert sorted(order)==list(range(14))
 q=make(b,k,m,r,c)
 for i in order:
  assert q.next()==i
  q.reveal(i,r['y'][i]*m.eps[i]/m.eps[i]-r['p'][i])
 if b in 'QT':
  mu,C=m.priors[2*r['h']+int(r['age']==300)]
  p=m.prob(mu,np.diag(C))
  i=max(range(14),key=lambda j:p[j]/c[j]);assert i==order[0]
  if b=='Q':
   a,H=m.update(mu,C,i,r['y'][i]*m.eps[i]/m.eps[i]-r['p'][i]);p=m.prob(a,np.diag(H))
  assert order[1:]==sorted([j for j in range(14) if j!=i],key=lambda j:-p[j]/c[j])
def score(m,r,order,times):
 assert min(np.diff([0]+list(times)))>0
 e=r['x']-r['p'];last=0;total=0;bad=abs(e)>1
 for i,t in zip(order,times):
  total+=(t-last)*sum(bad);last=t
  bad[i]=abs(e[i]-m.correct(r['var'],i,r['y'][i]-r['p'][i]))>1
 return total/14,int(sum(bad))
def item(k,s,h,g,path,j,b,order,times,plan,m,r,zero=None):
 a,left=score(m,r,order,times)
 assert plan>=0 and times[-1]>plan
 if left==0:assert abs(a-sum(times[pos] for pos,i in enumerate(order) if abs(r['x'][i]-r['p'][i])>1)/14)<1e-7
 return dict(network=domain(k),regime=k,family=['front','pulse'][s%2],seed=s,slot=h,gap=r['age'],profile=path,group=groups[j],method=b,exposure=a,plan=plan,finish=times[-1],late=int(times[-1]>2000),remaining=left,equal=score(m,r,order,zero)[0] if zero is not None else '',order=' '.join(map(str,order)))
def run(mode):
 rows=[]
 if mode=='replay':
  R=pool()
  for idx,(line,expected) in enumerate(zip_longest(open('replay.jsonl'),assignments())):
   block,out=json.loads(line);assert block==expected
   k,s,h,path,n,arms=block;assert len(out)==10
   for (g,b),ev in zip(arms,out):
    m,r,c,ix=state(k,s,h,g);order=[v[0] for v in ev];dt=np.array([v[1] for v in ev])
    assert min(dt)>=0;check(m,r,c,k,b,order)
    for j in range(2):
     z=R[path,n,j][ix[order]]
     rows.append(item(k,s,h,g,path,j,b,order,np.cumsum(z+dt),sum(dt),m,r,np.cumsum(z)))
   if (idx+1)%576==0:print(idx+1,flush=True)
 else:
  for (k,s,h,path,arms,cfg),out in logs('live'):
   assert len(out)==12
   for (g,b,j),(plan,ev) in zip(arms,out):
    m,r,c,ix=state(k,s,h,g);order=[]
    for t,elapsed,row in ev:
     i=row[0];order.append(i)
     assert row[1]==r['y'][i]*m.eps[i] and row[2]==r['t'] and row[6]==groups[j] and elapsed>=cfg[ix[i]][3]
    check(m,r,c,k,b,order)
    rows.append(item(k,s,h,g,path,j,b,order,[v[0] for v in ev],plan,m,r))
 assert len(rows)==(69120 if mode=='replay' else 288)
 print(mode,len(rows),'terminal',sum(r['remaining'] for r in rows));save(mode,rows)
if __name__=='__main__':
 verify();warm();prepare()
 for mode in sys.argv[1:] or ['replay','live']:run(mode)
