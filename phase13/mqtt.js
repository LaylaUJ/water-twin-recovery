const fs=require('fs'),tls=require('tls'),read=fs.readFileSync,{setTimeout:wait}=require('timers/promises')
const port=+process.argv[2],net=require('net'),proxies=[]
let path=port
let cfg
async function shim(){
 const s=net.createServer(a=>{
 const [d,rate,fail,backoff,stall]=cfg
 if(fail){a.once('data',()=>setTimeout(()=>a.destroy(),d+10));a.on('error',()=>{});return}
 const b=net.connect(port,'127.0.0.1')
 for(const [src,dst] of [[a,b],[b,a]]){
 let due=0,first=true,tail=Promise.resolve()
 src.setNoDelay();src.on('data',buf=>{
 const time=performance.now()
 due=Math.max(time+d,due)+8*buf.length/rate+(first&&src===a?stall:0);first=false
 const target=due
 tail=tail.then(async()=>{const ms=Math.ceil(target-performance.now());if(ms>0)await wait(ms);if(!dst.destroyed)dst.write(buf)})
 })
 src.on('end',()=>tail.then(()=>dst.end()));src.on('error',()=>dst.destroy())
 }
 })
 await new Promise(resolve=>s.listen(0,'127.0.0.1',resolve))
 proxies.push(s)
}
const groups=['X25519','X25519MLKEM768']
const contexts=groups.map(g=>tls.createSecureContext({ca:read('pilotca.crt'),cert:read('sensor.crt'),key:read('sensor.key'),minVersion:'TLSv1.3',maxVersion:'TLSv1.3',ecdhCurve:g,ciphers:'TLS_AES_128_GCM_SHA256'}))
const topic=Buffer.from([0,3,111,116,49]), now=()=>performance.now(),cat=Buffer.concat
let seed=23137,rand=()=> (seed=seed*16807%2147483647)/2147483647
function send(c,h,...b){let a=cat(b);if(a.length>=128)throw Error('length');c.write(cat([Buffer.from([h,a.length]),a]))}
function connect(j,id,handle){
 const c=tls.connect({host:'127.0.0.1',port:path,secureContext:contexts[j],servername:'localhost'})
 c.setNoDelay();c.on('error',e=>{throw e})
 let buf=Buffer.alloc(0)
 c.on('secureConnect',()=>{
 c.time=now();c.group=c.getEphemeralKeyInfo().name
 if(c.group!==groups[j]||c.isSessionReused()||!c.authorized||c.getProtocol()!=='TLSv1.3'||c.getCipher().name!=='TLS_AES_128_GCM_SHA256')throw Error('TLS mismatch '+c.group)
 send(c,16,Buffer.from([0,4,77,81,84,84,4,2,0,0,0,id.length]),Buffer.from(id))})
 c.on('data',b=>{buf=cat([buf,b]);while(buf.length>=2&&buf.length>=buf[1]+2){
 let h=buf[0],a=buf.subarray(2,buf[1]+2);buf=buf.subarray(buf[1]+2)
 if(h===32&&a.toString('hex')!=='0000')throw Error('connack')
 handle(c,h,a)}})
 return c
}
let pending=new Map(),timer
function watch(){clearTimeout(timer);timer=setTimeout(()=>{throw Error('timeout '+pending.size)},30000)}
async function run(){
 watch()
 const sub=await new Promise(resolve=>connect(0,'sink',(c,h,a)=>{
 if(h===32)send(c,130,Buffer.from([0,1]),topic,Buffer.from([1]))
 else if(h===144&&a[2]===1)resolve(c)
 else if(h===50){
 let time=now(),payload=a.subarray(7),id=payload.readUInt32BE(),r=pending.get(id)
 if(!r||!r.payload.equals(payload)||!a.subarray(0,5).equals(topic))throw Error('message')
 pending.delete(id);send(c,64,a.subarray(5,7));r.received(time,payload)
 }else throw Error('subscriber '+h)}))
 const map=new Map()
 let serial=0,token=0
 async function pub(key,j,i,v,stamp,start){
 const id=++serial
 let s=map.get(key)
 if(!s){
 const launch=now()-start
 s=await new Promise(go=>connect(j,'dev'+(++token),(c,h,a)=>{
 if(h===32){c.launch=launch;c.ready=now()-start;c.mid=0;c.j=j;go(c)}
 else if(h===64&&a.readUInt16BE()===c.mid)c.ack()
 else throw Error('bad ack')
 }))
 map.set(key,s)}
 if(s.j!==j)throw Error('wrong arm')
 const payload=Buffer.alloc(24);payload.writeUInt32BE(id);payload.writeUInt32BE(i,4);payload.writeDoubleBE(v,8);payload.writeDoubleBE(stamp,16)
 const mid=Buffer.alloc(2);mid.writeUInt16BE(++s.mid)
 const sent=now()-start
 const p=new Promise(resolve=>pending.set(id,{payload,received(t,b){resolve([b.readUInt32BE(4),b.readDoubleBE(8),b.readDoubleBE(16),t-start,s.launch,s.ready,s.group,sent])}}))
 const ack=new Promise(resolve=>s.ack=resolve)
 send(s,50,topic,mid,payload)
 const row=await p;await ack;return row
 }
 await shim();console.log('ready')
 for await(const l of require('readline').createInterface({input:process.stdin})){
 watch()
 const r=JSON.parse(l),start=now(),out=[]
 if(r.cmd==='close'){
 await Promise.all([...map.values()].map(c=>new Promise(resolve=>{c.once('close',resolve);send(c,224);c.end()})));map.clear()
 }else if(r.cmd==='end')break
 else if(r.cmd==='restore'){
 path=proxies[0].address().port;cfg=r.cfg.slice()
 if(cfg[2]){
 await new Promise((resolve,reject)=>{
 let failed=false
 const attempt=tls.connect({host:'127.0.0.1',port:path,secureContext:contexts[r.j],servername:'localhost'})
 attempt.once('secureConnect',()=>reject(Error('expected failure')))
 attempt.once('error',()=>failed=true)
 attempt.once('close',()=>failed?resolve():reject(Error('no failure')))
 })
 await wait(cfg[3]);cfg[2]=0
 }
 for(let i of r.order)out.push(await pub(r.arm+'-'+i,r.j,i,r.v[i],r.t,start))
 }else{
 await Promise.all(r.arms.map(async ([arm,j])=>{
 await Promise.all(r.v.map(async(v,i)=>out.push([arm,...await pub(arm+'-'+i,j,i,v,r.t,start)])))
 }))
 }
 console.log(JSON.stringify(out))
 }
 clearTimeout(timer);send(sub,224);sub.end();for(let s of proxies)s.close()
}
run().catch(e=>{console.error(e);process.exit(1)})


