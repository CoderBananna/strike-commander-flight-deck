// Only the original CD's music banks. All offsets are relative to the user's
// verified archives, including in raw-sector Steam and GOG installations.
const text=(a,i,n)=>String.fromCharCode(...a.subarray(i,i+n));
const view=a=>new DataView(a.buffer,a.byteOffset,a.length);
function need(ok){if(!ok)throw Error('Unexpected music data. Check your Strike Commander CD files.')}
async function directory(read,start,size){
 const n=view(await read(start,8)).getUint32(0,true);need(n>0&&n<4096);
 const table=await read(start+8,n*74),v=view(table),files={};
 for(let i=0;i<table.length;i+=74){
  const key=text(table,i+1,65).split('\0')[0].split('\\').pop();
  const offset=v.getUint32(i+66,true),length=v.getUint32(i+70,true);
  if(offset+length<=size&&length<=512*1024)files[key]=()=>read(start+offset,length);
 }
 return files;
}
function unpack(a,depth=0){
 need(a.length>=8&&depth<7);
 if(text(a,0,4)==='FORM')return [a];
 const v=view(a),top=v.getUint32(0,true),offset=i=>v.getUint32(i,true)&0xffffff,head=offset(4);
 need(top===a.length&&head>=8&&head<=top&&head<=8192&&head%4===0);
 const out=[];
 for(let i=4;i<head;i+=4){
  const l=offset(i),r=i+4===head?top:offset(i+4);
  need(l>=head&&l<=r&&r<=top);if(r>l)out.push(...unpack(a.subarray(l,r),depth+1));
 }
 return out;
}
export function parse(a){
 const v=view(a),patches=[],events=[];
 let tick=0,finish=0,endEvent=false;
 function chunk(begin,end,depth){
  need(depth<=6);
  for(let p=begin;p+8<=end;){
   const id=text(a,p,4),len=v.getUint32(p+4);p+=8;
   const stop=p+len;need(stop<=end);
   if(id==='FORM'||id==='CAT '){chunk(p+4,stop,depth+1)}
   if(id==='TIMB'){
    const count=v.getUint16(p,true);need(2+2*count<=len);
    for(let j=p+2;j<p+2+count*2;j+=2)patches.push([a[j],a[j+1]]);
   }
   if(id==='EVNT'){
    function take(){need(p<stop);return a[p++]}
    function vlq(){let x=0;for(let i=0;i<4;i++){const b=take();x=x*128+(b&127);if(b<128)return x}need(false)}
    while(p<stop){
     let status=take();
     while(status<128){tick+=status;status=take()}
     need(tick<120*600&&events.length<150000);
     if(status===255){
      const type=take(),size=vlq();p+=size;need(p<=stop);
      if(type===47){endEvent=true;break}
     }else if(status>=240){
      const size=vlq();need(p+size<=stop&&size<65536);
      if(status===240)events.push([tick,status,a.slice(p,p+size)]);
      p+=size;
     }else{
      const type=status>>4,x=take(),y=type===12||type===13?0:take();
      need(x<128&&y<128);
      events.push([tick,status,x,y]);
      if(type===9){
       const until=tick+vlq();need(until<120*600);
       events.push([until,status-16,x,0]);finish=Math.max(finish,until);
      }
     }
    }
   }
   p=stop+(len&1);
  }
 }
 chunk(0,a.length,0);need(endEvent);
 return {events:events.sort((a,b)=>a[0]-b[0]),patches,ticks:Math.max(tick,finish)};
}
export function instruments(data){
 const map=new Map(),v=view(data);
 for(let i=0;i+6<=data.length&&data[i]!==255;i+=6){
  const start=v.getUint32(i+2,true),len=v.getUint16(start,true);
  need(len>=2&&start+len<=data.length);
  map.set(data[i]+128*data[i+1],data.slice(start+2,start+len));
 }
 return map;
}
const names=['Intro','Unknown S','Unknown F','Returning from the final mission','Alley and Janet S','Alley and Janet F','Ending? S','Ending? F','Stealing a plane?','Janet break-up S','Janet break-up F','Unknown S','Unknown F','Ending S','Ending F','Unknown S','Unknown F','Own funeral S','Own funeral F','Funeral S','Funeral F','Ending S','Ending F','Main menu','End credits','View objects','Start new game','Kills when landed','Training'];
const base=['Selim’s Bar','Mission pool','Prideaux’s corner',null,null,null,null,'Select payload','Strike base','Strike base','Select payload','Transfer to Strike base','Strike base','Select payload','Transfer to Strike base','Strike base','Select payload S','Ending','Strike base','Select payload'];
export const groups=['Cinematics','Gameflow','Combat'];
export async function catalogue(api,fm){
 const big=await directory(api.read,5488640,24574801),little=await directory(api.tre,0,8034056);
 const keys=fm?['AMUSIC.PAK','GAMEFLOW.ADL','COMBAT.ADL']:['RMUSIC.PAK','GAMEFLOW.ROL','COMBAT.ROL'];
 const patch=await little[fm?'STRIKE.AD':'STRIKE.MT']();
 const tracks=[];
 for(const [group,bank] of keys.entries()){
  const pieces=unpack(await (group?little:big)[bank]());
  for(const [i,bytes] of pieces.entries()){
   const n=group?i+1:i,title=group===0?names[i]:group===1?base[n-101]||'Loop part '+n:n>47?'Extra CD cue '+n:'Combat cue '+n;
   const file=(group?'':'FILE')+n+'.XMI';
   tracks.push({id:group+'-'+n,bank,group,title:title||'Cue '+n,file,bytes});
  }
 }
 return {tracks,patch};
}
