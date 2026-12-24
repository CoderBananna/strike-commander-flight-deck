// Asset Studio plays a single XMI from the local game. No scores or samples
// are embedded here. One worker owns one decoder and is stopped on navigation.
import {parse,instruments} from './score.js';
const rate=32000;
const channels=()=>Array.from({length:16},()=>({bank:0,program:0,bend:0,volume:100,expression:127,range:2,pedal:false}));
export async function engine(bytes){
 // No filesystem or network is exposed to the synth. WASI output is discarded.
 const deny=()=>8;
 const result=await WebAssembly.instantiate(bytes,{wasi_snapshot_preview1:{fd_write:deny,fd_seek:deny,fd_close:deny,fd_fdstat_get:deny}});
 const w=(result.instance||result).exports;w._initialize();return w;
}
function roland(w,pool,ctrl,pcm){
 const copy=(i,d)=>new Uint8Array(w.memory.buffer,w.buf(i),d.length).set(d);
 if(![65536,131072].includes(ctrl.length)||![524288,1048576].includes(pcm.length))throw Error('Check your control and PCM ROMs.');
 copy(0,ctrl);copy(1,pcm);
 if(!w.start(ctrl.length,pcm.length))throw Error('Munt could not open this pair of ROMs.');
 const channelsById=channels(),slots=new Map(),patches=new Map();
 function queued(ok){
  if(!ok)throw Error('The Roland MIDI queue filled up. Playback stopped to avoid missing notes.');
 }
 function sendPacket(packet){
  if(packet.length>65536)throw Error('Roland configuration message too large.');
  copy(2,packet);queued(w.sysex(packet.length));
 }
 function write(area,addr,data){
  const hi=(addr>>7)&127,lo=addr&127;
  const sum=area+hi+lo+data.reduce((n,b)=>n+b,0);
  const packet=Uint8Array.of(240,65,16,22,18,area,hi,lo,...data,(-sum)&127,247);
  sendPacket(packet);
 }
 function install(program,bank){
  const key=bank*128+program;
  if(slots.has(key))return slots.get(key);
  const data=pool.get(key),pos=slots.size;
  if(!data||data.length!==246||pos>=64)throw Error('Missing Roland instrument '+bank+'/'+program);
  slots.set(key,pos);
  // One 14-byte common block and four 58-byte partials. Split at exactly
  // the boundaries used by the CD driver, including the address carry.
  write(8,pos*256,data.subarray(0,14));
  for(let off=14;off<246;off+=58)write(8,pos*256+off,data.subarray(off,off+58));
  return pos;
 }
 function select(program,bank){
  if(patches.get(program)===bank)return;
  const choice=bank===0?[program>>6,program&63]:[2,install(program,bank)];
  write(5,program*8,choice);patches.set(program,bank);
 }
 // Device configuration observed at cold boot. The rhythm settings refer
 // to program numbers in STRIKE.MT, never to a hard-coded sample or note.
 write(16,13,[1,2,3,4,5,6,7,8,9]);write(16,4,[3,4,3,4,3,4,3,4,4]);write(16,1,[0,3,2]);
 const rhythm=[
  [0,90,7,1,80],[1,75,14,1,52],[1,75,9,1,53],[1,80,7,1,55],[1,80,3,1,57],[1,80,0,1,59],
  [2,85,7,0,58],[4,90,7,0,28],[5,90,5,0,74],[5,90,6,0,76],[5,90,7,0,77],[5,90,8,0,79],
  [5,90,9,0,81],[6,100,7,1,78],[7,100,7,0,29],[10,95,7,1,31],[11,90,7,1,71,72],
  [12,95,7,1,82],[13,100,4,1,83,84],[13,100,6,1,85],[13,100,7,1,86],[13,100,8,1,87],
  [14,90,7,0,35],[15,95,11,1,34]
 ];
 for(const program of [0,1,2,4,5,6,7,10,11,12,13,14,15,16])select(program,64);
 for(const [program,volume,pan,verb,...keys] of rhythm)
  for(const key of keys)write(3,144+(key-24)*4,[install(program,64),volume,pan,verb]);
 write(3,144+(33-24)*4,[install(16,64)]);
 write(3,144+(30-24)*4,[70,100,11,1]);write(3,144+(32-24)*4,[70,100,3,1]);
 return (s,x,y)=>{
  const id=s&15,c=channelsById[id],type=s>>4;
  if(s===240){sendPacket(Uint8Array.of(240,...x));return}
  if(type===11){
   if(x===114){c.bank=y;return}
   if(x>=61&&x<=63){write(16,x-60,[y]);return}
   if(x===59||x===60){
    const offset=x===59?6:4,value=x===59?Number(y>=64):Math.min(24,y);
    if(id>0&&id<9)write(3,(id-1)*16+offset,[value]);
    return;
   }
   if(x>=110&&x<120)return;
  }
  if(type===12&&id!==9){select(x,c.bank);c.program=x}
  queued(w.msg(s|(x<<8)|(y<<16)));
 };
}
function adlib(w,pool){
 w.start();w.reg(1,32);
 const parts=channels(),voices=Array.from({length:9},(_,i)=>({i,op:[0,1,2,8,9,10,16,17,18][i],seq:0,active:false}));
 let seq=0;
 function pitch(v){
  const p=v.part;
  const hz=440*Math.pow(2,(v.pitch-69+p.bend*p.range)/12);
  let f=hz*1048576/49716,b=0;
  while(f>1023&&b<7){b++;f/=2}
  const n=Math.min(1023,Math.round(f));w.reg(160+v.i,n&255);w.reg(176+v.i,(n>>8)|(b<<2)|32);
 }
 function gain(v){
  const a=v.patch,p=v.part,g=Math.max(.0001,v.velocity*p.volume*p.expression/127**3);
  const atten=raw=>(raw&192)|Math.min(63,(raw&63)+Math.round(-26.66*Math.log10(g)));
  w.reg(64+v.op,a[6]&1?atten(a[2]):a[2]);w.reg(67+v.op,atten(a[8]));
 }
 function release(v){w.reg(176+v.i,0);v.active=false;v.held=false}
 return (s,x,y)=>{
  const id=s&15,p=parts[id],type=s>>4;
  const active=voices.filter(v=>v.active&&v.part===p);
  if(type===11){
   if(x===114)p.bank=y;
   if(x===7)p.volume=y;
   if(x===11)p.expression=y;
   if(x===60)p.range=y;
   if(x===64){p.pedal=y>=64;if(!p.pedal)active.filter(v=>v.held).forEach(release)}
   if(x===7||x===11)active.forEach(gain);
   if(x===120||x===123)active.forEach(release);
  }else if(type===12)p.program=x;
  else if(type===14){p.bend=((y*128+x)-8192)/8192;active.forEach(pitch)}
  else if(type===8||type===9&&!y){
   const v=active.filter(v=>v.note===x&&!v.held).sort((a,b)=>a.seq-b.seq)[0];
   if(v){if(p.pedal)v.held=true;else release(v)}
  }else if(type===9){
   const a=pool.get(id===9?127*128+x:p.bank*128+p.program);
   if(!a||a.length<12)return;
   const v=voices.slice().sort((l,r)=>Number(l.active)-Number(r.active)||l.seq-r.seq)[0];
   release(v);
   Object.assign(v,{active:true,seq:++seq,part:p,note:x,velocity:y,patch:a,pitch:id===9?a[0]:x+(a[0]<<24>>24)});
   for(const [reg,j] of [[32,1],[96,3],[128,4],[224,5]]){w.reg(reg+v.op,a[j]);w.reg(reg+v.op+3,a[j+6])}
   w.reg(192+v.i,a[6]);gain(v);pitch(v);
  }
 };
}
export function render(w,{bytes,patch,ctrl,pcm},progress=()=>{},limit=Infinity){
 const {ticks,events}=parse(bytes),pool=instruments(patch);
 const send=ctrl?roland(w,pool,ctrl,pcm):adlib(w,pool);
 const frames=Math.min(Math.ceil(rate*(ticks/120+1.5)),rate*limit);
 const wav=new ArrayBuffer(44+frames*4),h=new DataView(wav),data=new Int16Array(wav,44);
 function tag(at,s){for(const c of s)h.setUint8(at++,c.charCodeAt(0))}
 tag(0,'RIFF');h.setUint32(4,wav.byteLength-8,true);tag(8,'WAVEfmt ');h.setUint32(16,16,true);
 h.setUint16(20,1,true);h.setUint16(22,2,true);h.setUint32(24,rate,true);h.setUint32(28,rate*4,true);
 h.setUint16(32,4,true);h.setUint16(34,16,true);tag(36,'data');h.setUint32(40,frames*4,true);
 let cursor=0,last=0;
 function to(end){
  while(cursor<end){
   const n=Math.min(4096,end-cursor);w.pump(n);
   data.set(new Int16Array(w.memory.buffer,w.buf(3),n*2),cursor*2);cursor+=n;
   if(cursor-last>rate*2){progress(cursor/frames);last=cursor}
  }
 }
 // XMIDI uses a fixed 120 Hz tick. AIL loop markers are left as one pass,
 // so even adaptive combat fragments can be auditioned without a flight.
 for(const [tick,status,x,y] of events){
  const pos=Math.round(tick*rate/120);if(pos>=frames)break;
  to(pos);send(status,x,y);
 }
 to(frames);return wav;
}
if(typeof self!=='undefined')self.onmessage=async({data})=>{
 try{
  const get=async name=>{const r=await fetch(name,{cache:'no-store'});if(!r.ok)throw Error('Reopen Studio from Flight Deck and check the selected ROMs.');return r.arrayBuffer()};
  const fm=data.model==='adlib';
  const w=await engine(await get(fm?'opl.wasm':'munt.wasm'));
  if(!fm){
   const rom=s=>get('synth/'+data.model+'/'+s).then(bytes=>new Uint8Array(bytes));
   [data.ctrl,data.pcm]=await Promise.all([rom('control'),rom('pcm')]);
  }
  const wav=render(w,data,progress=>postMessage({progress}));
  postMessage({wav},[wav]);
 }catch(e){postMessage({error:e.message})}
};
