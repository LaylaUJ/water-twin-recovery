# Initialize the inherited Stage 12 prior tables before the frozen driver.
import trial as t
import sys,subprocess,asyncio
t.verify()
mode=sys.argv[1]
if mode=='live' and len(sys.argv)==2:
 print(t.ssl.OPENSSL_VERSION,t.sha('lock.json'),flush=True)
 jobs=[subprocess.Popen([sys.executable,'run.py',mode,str(i)],stdout=open(f'live{i}.log','a'),stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) for i in range(4)]
 status=[p.wait() for p in jobs];print(status);assert not any(status)
else:
 t.prepare();t.warm()
 if mode=='replay':t.replay()
 elif mode=='live':asyncio.run(t.serve(lambda cmd,pub:t.lane(cmd,pub,mode,int(sys.argv[2]))))
