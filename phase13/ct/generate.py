from pathlib import Path
import ctypes as c,numpy as np,hashlib,sys,re,time
raw=Path('CTOWN.INP').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='9198b0bb43f551b29bfb550e206ff95f1df220118fc0068c7f130cec78d58d9e'
src=raw.decode('latin1')
dll=c.CDLL(str(Path('../../lib/wntr/epanet/libepanet/windows-x64/epanet22.dll').resolve()))
ids='T1 T2 T3 T4 T5 T6 T7 J174 J1157 J93 J38 J157 J324 J54'.split()
patterns=np.array([[float(x) for row in src.split('[PATTERNS]')[1].split('[')[0].splitlines() if row.strip().startswith(f'DMA{i}_pat') for x in row.split()[1:]] for i in range(1,6)])
assert patterns.shape==(5,168)
def simulate(index,variant):
 rng=np.random.default_rng(880015+index)
 shape=patterns.reshape(5,7,24).mean(1)
 grid=np.arange(2400)/360
 baseline=np.array([np.interp(grid,np.arange(24),row) for row in shape])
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
 for typ in ['Hydraulic','Report','Pattern']:
  text,n=re.subn(r'(?im)^\s*'+typ+r' Timestep[ \t]+[0-9:]+',lambda m:'\n '+typ+' Timestep 0:00:10',text);assert n==1
 text=re.sub(r'(?im)^\s*Duration[ \t]+[0-9:]+','\n Duration 13:10',text)
 def adjust(section,col,scale):
  nonlocal text
  head,tail=text.split('['+section+']');body,rest=tail.split('[',1);rows=[]
  for row in body.splitlines():
   parts=row.split()
   if parts and not parts[0].startswith(';'):
    parts[col]=str(float(parts[col])*scale);row=' '+' '.join(parts)
   rows.append(row)
  text=head+'['+section+']'+'\n'.join(rows)+'\n['+rest
 if variant:adjust('PIPES',5,[1,.95,.9][variant])
 if variant==2:adjust('TANKS',5,1.1)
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
 for z,v in enumerate(schedule):
  arr=np.ascontiguousarray(v,dtype='float64')
  en('setpattern',idx(f'DMA{z+1}_pat','pattern'),arr.ctypes.data_as(c.POINTER(c.c_double)),len(arr))
 nodes=list(map(idx,ids))
 def val(i,code):
  u=c.c_double();en('getnodevalue',i,code,c.byref(u));return u.value
 elev=np.array([val(i,0) for i in nodes[:7]])
 en('openH');en('initH',0)
 a=c.c_long();needed=set(times);values=[]
 while True:
  en('runH',c.byref(a));now=a.value
  if now in needed:
   values.append([*((np.array([val(i,10) for i in nodes[:7]])-elev)*1000),*[val(i,11)*1.42233433 for i in nodes[7:]]])
  if now>=times[-1]:break
  en('nextH',c.byref(a));assert a.value
 en('closeH');en('close');en('deleteproject')
 x=np.array(values).reshape(6,43,14)
 assert np.isfinite(x).all()
 path=f'c{variant}_{index}.npz'
 np.savez_compressed(path,x=x,meta=np.array([meta]),events=np.array(event),warnings=np.array(warnings),demand=schedule)
 print(path,'warnings',len(warnings),warnings[:3],'min',x[:,-1,7:].min(),flush=True)

