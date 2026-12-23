// Read-only check for the supported Strike Commander CD. No game files are exported.
import fs from 'node:fs';
import assert from 'node:assert/strict';

const fd=fs.openSync(process.argv[2],'r');
const size=fs.fstatSync(fd).size;
assert([197502144,171974656].includes(size),'Expected the supported SC.dat or its 2048-byte sector image.');
function read(off,n){
  const bytes=Buffer.alloc(n);
  for(let at=0;at<n;){
    const pos=off+at,within=pos%2048,len=Math.min(2048-within,n-at);
    const absolute=size===171974656?pos:Math.floor(pos/2048)*2352+16+within;
    assert.equal(fs.readSync(fd,bytes,at,len,absolute),len);
    at+=len;
  }
  return bytes;
}
function chunks(b){
  const records=[];
  for(let i=0;i<b.length;){
    const tag=b.toString('ascii',i,i+4),n=b.readUInt32BE(i+4);i+=8;
    assert(i+n<=b.length,'Invalid IFF length');
    const value=b.subarray(i,i+n);
    records.push(tag==='FORM'?[value.toString('ascii',0,4),value.subarray(4)]:[tag,value]);
    i+=n+(n&1);
  }
  return records;
}
const all=(b,tag)=>chunks(b).filter(([key])=>key===tag).map(([,v])=>v);
const one=(b,tag)=>all(b,tag)[0];
function effects(b,singleSave=false){
  const values=one(b,'EFCT')||[];
  // Tactical Operations scene 29, sprite 104 has a lone SAVE_GAME byte.
  // Do not consume the following IFF pad as a second byte.
  if(singleSave&&values.length===1&&values[0]===16)return [[16,null]];
  assert.equal(values.length%2,0);
  return Array.from({length:values.length/2},(_,i)=>[values[2*i],values[2*i+1]]);
}
function inspect(name,base,offset,length,expected){
  const d=read(base+offset,length),states=all(one(d,'GAME'),'MISS'),data=one(one(d,'MLST'),'DATA');
  const names=Array.from({length:data.length/8},(_,i)=>data.toString('ascii',i*8,i*8+8).replaceAll('\0',''));
  const scripts=new Map(),selected=new Set();
  for(const m of states){
    const id=one(m,'INFO')[0],entry=effects(m);
    const collect=program=>{for(const [k,v] of program)if([3,5,12].includes(k))selected.add(v)};
    collect(entry);scripts.set(String(id),entry);
    for(const scene of all(m,'SCEN'))for(const sprite of all(scene,'SPRT')){
      const singleSave=name==='Tactical Operations'&&one(scene,'INFO')[0]===29&&one(sprite,'INFO')[0]===104;
      const script=effects(sprite,singleSave);collect(script);
      const key=[id,one(scene,'INFO')[0],one(sprite,'INFO')[0]].join('/');
      if(!scripts.has(key))scripts.set(key,[]);
      scripts.get(key).push(script);
    }
  }
  assert.deepEqual([states.length,names.length,selected.size],expected);
  console.log(name,states.length,'states,',selected.size,'selected flights in',names.length,'slots');
  return {scripts,names};
}
try{
  const {scripts,names}=inspect('Original',5488640,5138741,41468,[49,47,46]);
  assert(scripts.get('36').some(([k,n])=>k===13&&n===37));
  assert.deepEqual(scripts.get('36/20/12'),[[[12,32],[0,185],[22,3]]]);
  assert.deepEqual(scripts.get('37/20/12'),[[[32,32],[12,33],[6,73],[30,0],[12,46],[7,73],[31,0],[0,191],[22,13]]]);
  assert.deepEqual([32,33,46].map(i=>names[i].toUpperCase()),['MISN-11A','MISN-11B','MISN-11X']);
  console.log('State 37, scene 20, sprite 12 branches on 11A to 11B / 11X, then conversation 191.');
  inspect('Tactical Operations',47003648,1530927,28242,[28,37,30]);
}finally{fs.closeSync(fd)}
