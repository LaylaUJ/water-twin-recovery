from pathlib import Path
import ctypes as c,numpy as np,hashlib,sys,re,time
raw=Path('../../lib/wntr/library/networks/ky4.inp').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='0f776ada1c8fb17dad50d04b8035b4b96421de5c85ee7756697d6df28d4f2579'
src=raw.decode('latin1')
dll=c.CDLL(str(Path('../../lib/wntr/epanet/libepanet/windows-x64/epanet22.dll').resolve()))
def section(k):
 return [l.split(';')[0].split() for l in src.split('['+k+']')[1].split('[',1)[0].splitlines() if l.split(';')[0].strip()]
coords={r[0]:tuple(map(float,r[1:3])) for r in section('COORDINATES')}
zones=np.array_split(sorted([r[0] for r in section('JUNCTIONS') if len(r)>2 and float(r[2])>0],key=coords.get),5)
ids=['T-1','T-2','T-3','T-4']
for zone in zones:
 a=sorted(zone,key=lambda i:coords[i][1]);ids.extend([str(a[len(a)//4]),str(a[3*len(a)//4])])
zoneid={n:'Z'+str(j+1) for j,zone in enumerate(zones) for n in zone}
shape=np.array([float(v) for r in section('PATTERNS') if r[0]=='1' for v in r[1:]])
assert len(shape)==24
def simulate(index,variant):
 rng=np.random.default_rng(20880015+index)
 grid=np.arange(2400)/360
 baseline=np.interp(grid+14,np.arange(24),shape)
 # Continuous new demand families independent of sampling endpoints.
 family=index%2
 schedule=np.broadcast_to(baseline,(5,len(grid))).copy()*rng.uniform(.9,1.1,(5,1))
 times=[];meta=[];event=[]
 if family==0:
  # Travelling trapezoidal demand fronts
  period=rng.uniform(660,1500);phase=rng.uniform(0,period)
  lag=rng.uniform(20,95)*rng.choice([-1,1]);amp=rng.uniform(.19,.36)
  for z in range(5):
   u=((grid*3600-phase-z*lag)/period)%1
   schedule[z]*=1+amp*(np.clip(np.minimum(u/.1,(.52-u)/.17),0,1)-.385)
   event.append([z,period,phase,lag,amp])
 else:
  # Random multi-zone load pulses with exponential recovery
  seconds=grid*3600
  for t in np.cumsum(rng.exponential(235,300)):
   if t>=seconds[-1]:break
   amp=rng.uniform(.18,.42)*rng.choice([-1,1]);tau=rng.uniform(75,270)
   for z in rng.choice(5,size=int(rng.integers(2,5)),replace=False):
    offset=t+rng.uniform(0,45);delta=seconds-offset
    change=amp*rng.uniform(.75,1.1)
    schedule[z]*=1+change*np.exp(-np.maximum(delta,0)/tau)*(delta>=0)
    event.append([z,offset,tau,change,0])
  base=np.broadcast_to(baseline,schedule.shape)
  schedule=np.clip(schedule,.5*base,1.65*base)
 for h in range(6):
  end=3600*(h+1);times.extend(range(end-420,end+1,10));meta.append([end-420,end,family,index])
 text=src
 for name in ['Hydraulic','Report','Pattern']:
  text,n=re.subn(r'(?im)^[ \t]*'+name+r' Timestep[ \t]+[0-9:]+',' '+name+' Timestep 0:00:10',text);assert n==1
 text,n=re.subn(r'(?im)^[ \t]*Duration[ \t]+[0-9:]+',' Duration 6:00',text);assert n==1
 Path(f'run{index%4}.inp').write_text(text,encoding='latin1')
 p=c.c_void_p();assert dll.EN_createproject(c.byref(p))==0
 warnings=[];now=-1
 def en(func,*args):
  e=getattr(dll,'EN_'+func)(p,*args)
  if e>=100:raise RuntimeError(index,variant,func,e)
  if e:warnings.append([now,e])
 en('open',f'run{index%4}.inp'.encode(),f'run{index%4}.rpt'.encode(),b'')
 def idx(name,typ='node'):
  i=c.c_int();en('get'+typ+'index',name.encode(),c.byref(i));return i.value
 for z in range(5):en('addpattern',('Z'+str(z+1)).encode())
 for n,k in zoneid.items():en('setdemandpattern',idx(n),1,idx(k,'pattern'))
 for z,v in enumerate(schedule):
  arr=np.ascontiguousarray(v,dtype='float64')
  en('setpattern',idx(f'Z{z+1}','pattern'),arr.ctypes.data_as(c.POINTER(c.c_double)),len(arr))
 nodes=list(map(idx,ids))
 def val(i,code):
  u=c.c_double();en('getnodevalue',i,code,c.byref(u));return u.value
 elev=np.array([val(i,0) for i in nodes[:4]])
 en('openH');en('initH',0)
 a=c.c_long();needed=set(times);values=[]
 while True:
  en('runH',c.byref(a));now=a.value
  if now in needed:
   values.append([*((np.array([val(i,10) for i in nodes[:4]])-elev)*304.8),*[val(i,11) for i in nodes[4:]]])
  if now>=times[-1]:break
  en('nextH',c.byref(a));assert a.value
 en('closeH');en('close');en('deleteproject')
 x=np.array(values).reshape(6,43,14)
 assert np.isfinite(x).all()
 path=f'c{variant}_{index}.npz'
 np.savez_compressed(path,x=x,meta=np.array([meta]),events=np.array(event),warnings=np.array(warnings),demand=schedule)
 print(path,'warnings',len(warnings),warnings[:3],'min',x[:,-1,4:].min(),flush=True)

