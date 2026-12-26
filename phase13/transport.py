import asyncio,time,json,sys,socket,logging,csv,numpy as np
sys.path.insert(0,'../phase2/deps')
from amqtt.broker import Broker
clock=lambda:time.perf_counter_ns()/1e6
async def serve(fn):
 logging.basicConfig(level=logging.CRITICAL)
 with socket.socket() as s:
  s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 b=Broker({'listeners':{'default':dict(type='tcp',bind=f'127.0.0.1:{port}',ssl=True,cafile='pilotca.crt',certfile='localhost.crt',keyfile='localhost.key',client_cert='required')},'plugins':{'amqtt.plugins.authentication.AnonymousAuthPlugin':{'allow_anonymous':True}}})
 await b.start()
 p=await asyncio.create_subprocess_exec('node','mqtt.js',str(port),stdin=-1,stdout=-1)
 assert (await p.stdout.readline()).strip()==b'ready'
 async def cmd(what,**kw):
  p.stdin.write((json.dumps(dict(cmd=what,**kw))+'\n').encode());await p.stdin.drain()
  if what!='end':return json.loads(await asyncio.wait_for(p.stdout.readline(),30))
 async def pub(i,j,tier,v,t):
  start=clock()
  r=(await cmd('restore',order=[int(i)],j=int(j),tier=int(tier),arm='run',v=v,t=t))[0]
  elapsed=clock()-start
  assert r[0]==i and r[1]==v[i] and r[2]==t and r[6]==['X25519','X25519MLKEM768'][j]
  return elapsed,r
 try:await fn(cmd,pub)
 finally:
  if p.returncode==None:await cmd('end');p.stdin.close();await p.wait()
  await b.shutdown()
