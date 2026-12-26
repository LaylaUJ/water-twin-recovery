from voi import *
import ssl,asyncio,subprocess,sys
from transport import serve
profiles=['reference','queue','retry']
groups=['X25519','X25519MLKEM768']
nom=np.array([0]*7+[1]*4+[2]*2+[3])
def config(path,seed):
 rng=np.random.default_rng(seed)
 cfg=[]
 for tier in nom:
  d=[0,2,8,16][tier];rate=100000;stall=fail=back=0
  if path!='reference':
   d+=int(rng.integers(1,6));rate=2000
   if rng.random()<.24:stall=int(rng.integers(20,76))
  cfg.append([d,rate,fail,back,stall])
 if path=='retry':
  for i in rng.choice(14,2,replace=False):
   cfg[i][2:4]=[1,int(rng.integers(75,151))]
 return cfg
def pooldesign():
 r=np.random.default_rng(131304)
 blocks=[]
 for path in profiles:
  for j in range(16):
   arms=[0,1];r.shuffle(arms);order=r.permutation(14).tolist()
   blocks.append([path,j,arms,order,config(path,1300000+profiles.index(path)*100+j)])
 r.shuffle(blocks);return blocks
def liveplan():
 rng=np.random.default_rng(130405);blocks=[]
 for k in models:
  for l,s in enumerate(ids(k)[:12 if k=='ct' else 6]):
   # full 2 x 3 combinations per six schedules, swap families each cycle
   h=(l+{'ct':0,'early':1,'late':2}[k])%6
   path=profiles[(l+{'ct':0,'early':1,'late':2}[k])%3]
   ix=1310000+s
   arms=[[g,b,j] for g in [0,1] for b in 'DTQ' for j in [0,1]]
   rng.shuffle(arms);blocks.append([k,s,h,path,arms,config(path,ix)])
 rng.shuffle(blocks);return blocks
def state(k,s,h,g):
 m,r,c,a=setup(k,s,h,g,'mixed')
 ranks=np.argsort(a,kind='stable');assert np.array_equal(a[ranks],nom)
 return m,r,c,np.argsort(ranks)
async def send(cmd,i,j,cfg,v,t):
 start=clock()
 row=(await cmd('restore',order=[int(i)],j=j,cfg=cfg,arm='run',v=v,t=t))[0]
 elapsed=clock()-start
 assert row[:3]==[i,v[i],t] and row[6]==groups[j]
 return elapsed,row
async def lane(cmd,pub,mode,l):
 fn=Path(f'{mode}{l}.jsonl')
 seen={json.loads(x)[0] for x in fn.read_text().splitlines()} if fn.exists() else set()
 for j in list(range(2))*(24 if mode=="smoke" else 1):
  await send(cmd,0,j,[1,2000,1,25,5],[10.],0);await cmd('close')
 if mode=='smoke':return
 with open(fn,'a') as f:
  for idx,block in enumerate(pooldesign() if mode=='pool' else liveplan()):
   if idx%4!=l or idx in seen:continue
   out=[]
   if mode=='pool':
    path,n,arms,order,cfg=block
    for j in arms:
     ev=[]
     for i in order:ev.append(await send(cmd,i,j,cfg[i],list(range(14)),n))
     await cmd('close');out.append(ev)
   else:
    k,s,h,path,arms,cfg=block
    for g,b,j in arms:
     m,r,c,ix=state(k,s,h,g);v=(r['y']*m.eps).tolist()
     ev=[];start=clock();q=make(b,k,m,r,c);plan=clock()-start
     for pos in range(14):
      t=clock();i=q.next();plan+=clock()-t
      elapsed,row=await send(cmd,i,j,cfg[ix[i]],v,r['t'])
      t=clock();q.reveal(i,row[1]/m.eps[i]-r['p'][i]);plan+=clock()-t
      ev.append([clock()-start,elapsed,row])
     await cmd('close');out.append([plan,ev])
   print(json.dumps([idx,block,out]),file=f,flush=True);print(idx,flush=True)
def logs(mode):
 seen=set();design=pooldesign() if mode=='pool' else liveplan()
 for l in range(4):
  for line in open(f'{mode}{l}.jsonl'):
   idx,block,out=json.loads(line)
   assert block==design[idx] and idx%4==l and idx not in seen
   seen.add(idx);yield block,out
 assert len(seen)==len(design)
def pool():
 R={};data=[]
 for (path,n,arms,order,cfg),out in logs('pool'):
  assert len(out)==2
  for j,ev in zip(arms,out):
   service=np.zeros(14)
   for i,(dt,row) in zip(order,ev):
    assert row[:3]==[i,i,n] and row[6]==groups[j] and dt>=cfg[i][3]
    service[i]=dt
    data.append(dict(profile=path,block=n,group=groups[j],rank=i,tier=nom[i],retry=cfg[i][2],elapsed=dt))
   assert min(service)>0
   R[path,n,j]=service
 assert len(R)==96;save('measured',data)
 return R
def assignments():
 rng=np.random.default_rng(130919)
 units=[(k,s,h,path) for k in models for s in ids(k) for h in range(6) for path in profiles]
 rng.shuffle(units)
 for k,s,h,path in units:
  arms=[[g,b] for g in range(2) for b in 'FDNTQ'];rng.shuffle(arms)
  yield [k,s,h,path,int(rng.integers(16)),arms]
def replay():
 pool()
 with open('replay.jsonl','w') as f:
  for idx,block in enumerate(assignments()):
   k,s,h,path,n,arms=block;out=[]
   for g,b in arms:
    m,r,c,ix=state(k,s,h,g);v=r['y']*m.eps;events=[]
    start=clock();q=make(b,k,m,r,c)
    for pos in range(14):
     if pos:start=clock()
     i=q.next();before=clock()-start
     z=v[i]/m.eps[i]-r['p'][i];start=clock();q.reveal(i,z);cost=clock()-start+before
     events.append((i,cost))
    out.append(events)
   print(json.dumps([block,out]),file=f)
   if (idx+1)%288==0:print(idx+1,flush=True)
if __name__=='__main__':
 mode=sys.argv[1];warm()
 if mode!='smoke':verify()
 if mode=='replay':replay()
 elif mode=='smoke' or len(sys.argv)>2:asyncio.run(serve(lambda cmd,pub:lane(cmd,pub,mode,0 if mode=='smoke' else int(sys.argv[2]))))
 else:
  print(ssl.OPENSSL_VERSION,sha('lock.json'),flush=True)
  jobs=[subprocess.Popen([sys.executable,'trial.py',mode,str(i)],stdout=open(f'{mode}{i}.log','a'),stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) for i in range(4)]
  status=[p.wait() for p in jobs];print(status);assert not any(status)

