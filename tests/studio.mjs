// node tests/studio.mjs "/path/to/SC.dat"
// All inputs are read only. No extracted data or game paths are saved.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {isDeepStrictEqual} from 'node:util';
import {blankDesign,exampleDesign,waveDesign,regions,catalogue,compileDesign,validateDesign} from '../studio/compiler.js';
import {decode,check,native} from '../studio/workshop.js';
import {readAreas,missionIff,validateProject,buildPak} from '../studio/maps.js';
const json=f=>JSON.parse(fs.readFileSync(new URL(f,import.meta.url),'utf8').replace(/^\uFEFF/,''));
const missions=json('../SC-Deck/Missions.json'),ridge=json('../studio/Ridge Patrol.json');
const disc=fs.openSync(process.argv[2],'r'),bytes=fs.fstatSync(disc).size;
assert.ok([197502144,171974656].includes(bytes));
async function read(off,n){
  assert.ok(off>=0&&off+n<=171974656);
  const raw=bytes===197502144,first=Math.floor(off/2048),count=Math.ceil((off%2048+n)/2048);
  const sector=raw?2352:2048,b=Buffer.alloc(count*sector),out=new Uint8Array(count*2048);
  assert.equal(fs.readSync(disc,b,0,b.length,first*sector),b.length);
  for(let i=0;i<count;i++){
    const at=i*sector+(raw?16:0);
    out.set(b.subarray(at,at+2048),i*2048);
  }
  return out.slice(off%2048,off%2048+n);
}
const api={missions,read};
let people=0,areas=0;
try{
  for(const m of missions){
    const orig=await missionIff(api,m),base=decode(m,orig);
    const map={format:'flight-deck-map',version:1,mission:m.code,pack:m.pack,heights:[],areas:[],route:[]};
    const q={format:'flight-deck-sortie',version:1,title:m.title,map,actors:[],stores:base.stores};
    check(api,m,base,q);
    const same=native(base,q);
    assert.deepEqual(same.mission,orig);assert.deepEqual(same.inventory,base.inv);
    people+=base.actors.length;areas+=base.areas.length;
    if(m.code==='1A'){
      check(api,m,base,ridge);
      const {mission,inventory}=native(base,ridge),newAreas=readAreas(mission),newCast=decode(m,mission).actors;
      const idx=ridge.actors[0].id;
      for(const key of ['x','y','z','speed','heading'])assert.equal(newCast[idx][key],ridge.actors[0][key]);
      assert.equal(newAreas[4].x,-46000);
      assert.equal(Buffer.from(inventory).toString('ascii',base.pos+10,base.pos+18),'SWINDERM');
      assert.deepEqual(native(base,q).mission,orig);
      for(const mutation of [{actors:[{id:0,x:-999999,y:0}]},{actors:[{id:1,x:0,y:0,heading:360}]},
        {stores:base.stores.slice(1)},{map:{...map,heights:[{col:360,row:0,z:100}]}}])
        assert.throws(()=>check(api,m,base,{...q,...mutation}));
    }
  }
  // Assemble original missions without supplying any template script to the compiler.
  const sample=exampleDesign();
  assert.deepEqual(sample,json('../studio/Silent Relay.json'));
  const wave=waveDesign();
  assert.equal(wave.version,3);
  const narrated=json('../studio/Silent Relay II.json');
  assert.equal(narrated.version,4);
  assert.ok(narrated.presentation);
  // Comparing boolean results avoids dumping recordings into test logs.
  async function sameFlight(project,legacy){
    const copy=structuredClone(project);
    const result=await compileDesign(api,project),expected=await compileDesign(api,legacy);
    assert.ok(isDeepStrictEqual(project,copy),'The editor project changed during compilation.');
    assert.equal(result.request.design.version,legacy.version);
    assert.ok(!Object.hasOwn(result.request.design,'presentation'));
    validateDesign(result.request.design);
    for(const key of ['request','mission','inventory']){
      assert.ok(isDeepStrictEqual(result[key],expected[key]),key+' differs from version '+legacy.version);
    }
  }
  await sameFlight(narrated,wave);
  const pcm=n=>Buffer.alloc(n,128).toString('base64');
  const shortest=pcm(2222),longest=pcm(666660);
  const note={text:'Présentez-vous.\n着陸を確認 🌐'},voice={text:'',pcm:shortest};
  const presented=(presentation,design=sample)=>({...design,version:4,presentation});
  await sameFlight(presented({briefing:note}),sample);
  await sameFlight(presented({failure:voice},{...sample,radio:[]}),sample);
  const reserves=structuredClone(wave);
  delete reserves.radio;reserves.version=2;
  await sameFlight(presented({success:note,failure:voice},reserves),reserves);
  const callsOnly={...sample,version:3,radio:wave.radio};
  await sameFlight(presented({briefing:note,success:{text:'Done',pcm:longest},failure:voice},callsOnly),callsOnly);
  validateDesign(presented({briefing:{text:'🚀'.repeat(2400)}}));
  for(const n of [2223,2224])validateDesign(presented({success:{text:'',pcm:pcm(n)}}));
  for(const d of [sample,reserves,wave]){
    for(const presentation of [null,{},undefined,{briefing:note}]){
      assert.throws(()=>validateDesign({...d,presentation}),/version 4/);
    }
  }
  assert.throws(()=>validateDesign({...sample,version:4}));
  for(const presentation of [null,[],{},true,'text',{unexpected:note},{briefing:note,extra:voice},
      {briefing:note,success:note,failure:note,other:note},
      ...[null,[],'text',{},42,{pcm:shortest},{text:null},{text:1},{text:[]},{text:''},
        {text:'\t \n\u00a0'},{text:'🚀'.repeat(2400)+'\n'},{text:'bad\ud800'},{text:'x',extra:true}]
        .map(briefing=>({briefing,success:note}))]){
    assert.throws(()=>validateDesign(presented(presentation)));
  }
  for(const invalid of [null,undefined,[],123,'',pcm(2221),pcm(666661),shortest.slice(1),
      '!'+shortest.slice(1),'='+shortest.slice(1),' '+shortest.slice(1),
      shortest.slice(0,-3)+'===',shortest.slice(0,-2)+'B=',pcm(2224).slice(0,-3)+'B==']){
    assert.throws(()=>validateDesign(presented({failure:{text:'Text',pcm:invalid}})),/narration/);
  }
  assert.throws(()=>validateDesign(presented({success:note},{...wave,radio:[{...wave.radio[0],pcm:longest}]})),/radio recording/);
  console.log('Presentation OK. Unicode text, PCM boundaries and legacy v1/v2/v3 outputs without narration.');
  const waveBytes=Buffer.from((await compileDesign(api,wave)).mission);
  const flags=waveBytes.indexOf('FLAG');
  assert.equal(waveBytes.readUInt32BE(flags+4),16);
  const call=wave.radio[0],audio=Buffer.from(call.pcm,'base64');
  assert.ok(audio.length>2222&&audio.length<=55555);
  assert.ok(waveBytes.includes(Buffer.from([69,4,73,66,69,7,72,66,82,7,171,28,78,78,8,66])));
  assert.ok(!waveBytes.includes(audio.subarray(5000,5150)));
  const clean=structuredClone(wave);delete clean.radio;clean.version=2;
  const old=Buffer.from((await compileDesign(api,clean)).mission);
  assert.equal(old.readUInt32BE(old.indexOf('FLAG')+4),14);
  assert.equal(old.length,waveBytes.length-18);
  for(const change of [{index:3},{event:'enter',index:4},{text:'X'.repeat(41)},{text:''},
      {pcm:'bad!'},{pcm:'AA=='},{pcm:Buffer.alloc(55556).toString('base64')}]){
    assert.throws(()=>validateDesign({...wave,radio:[{...call,...change}]}));
  }
  assert.throws(()=>validateDesign({...wave,radio:[call,call]}));
  assert.throws(()=>validateDesign({...wave,version:2}));
  const multi=structuredClone(wave);
  multi.radio=[call,{...call,event:'enter',index:0},{...call,index:4},{...call,index:5}];
  const four=Buffer.from((await compileDesign(api,multi)).mission);
  for(let i=0;i<4;i++)assert.ok(four.includes(Buffer.from([82,7+i,171,28+i])));
  multi.radio.push(call);assert.throws(()=>validateDesign(multi));
  console.log('Radio OK. Base message hooks, separate sent flags, four slots, duplicate and invalid calls.');
  const programs=waveBytes.indexOf('PROG')+8,scene=waveBytes.indexOf('SCNE');
  const roster=waveBytes.subarray(scene+8+24,scene+8+waveBytes.readUInt32BE(scene+4));
  assert.deepEqual(Array.from(roster),[0,0,1,0,2,0,3,0,4,0,5,0]);
  const hook=waveBytes.readUInt16LE(waveBytes.indexOf('PART')+8+2*62+58);
  let ip=programs,remaining=hook;
  while(remaining&&ip<waveBytes.length){if(!waveBytes[ip])remaining--;ip+=2}
  assert.equal(remaining,0);
  assert.deepEqual(Array.from(waveBytes.subarray(ip,ip+14)),[0x45,4,0x48,65,0x52,4,0x90,6,0x90,7,0x08,65,0,0]);
  const variant=structuredClone(wave);
  variant.actors[4].arrival={event:'enter',index:0};
  variant.actors[5].arrival={event:'destroy',index:4};
  const linked=Buffer.from((await compileDesign(api,variant)).mission);
  assert.ok(linked.includes(Buffer.from([0x52,3,0x90,6,0x08,65])));
  assert.ok(linked.includes(Buffer.from([0x52,5,0x90,7,0x08,65])));
  for(const bad of [{event:'destroy',index:4},{event:'destroy',index:5},{event:'enter',index:1},
    {event:'destroy',index:3},{event:'destroy',index:1},{event:'enter',index:-1},{event:'other',index:0}]){
    variant.actors[4].arrival=bad;assert.throws(()=>validateDesign(variant));
  }
  assert.throws(()=>validateDesign({...wave,version:1}));
  variant.actors[4].arrival={event:'enter',index:0};
  variant.actors[1].arrival={event:'enter',index:0};
  assert.throws(()=>validateDesign(variant));
  console.log('Reinforcements OK. Deferred roster, paired and chained activations, zones and invalid trigger rejection.');
  const {mission,inventory,request}=await compileDesign(api,sample);
  assert.equal(request.code,'1A');
  assert.equal(Buffer.from(inventory).toString('ascii',20,27),'MISN-1A');
  const data=Buffer.from(mission);
  assert.equal(data.readUInt32BE(4)+8,data.length);
  assert.ok(data.length<=2540);
  const zone=readAreas(mission)[0];
  assert.deepEqual([zone.kind,zone.name,zone.x,zone.y,zone.bounds.radius],['C','South pass',-66000,120000,1000]);
  const fields={};
  for(let pos=12;pos<data.length;){
    const tag=data.toString('ascii',pos,pos+4),len=data.readUInt32BE(pos+4);
    assert.ok(pos+8+len<=data.length);
    fields[tag]=data.subarray(pos+8,pos+8+len);
    pos+=8+len+(len%2);
  }
  for(const n of [14,15,16,40]){
    const title='X'.repeat(n);
    const full=Buffer.from((await compileDesign(api,{...sample,title})).mission);
    const pos=full.indexOf('NAME'),info=full.indexOf('INFO');
    assert.equal(full.readUInt32BE(pos+4),15);
    assert.equal(full[pos+8+14],0);
    assert.equal(full.subarray(info+8,info+8+n).toString('ascii'),title);
  }
  assert.equal(fields.FORM.toString('ascii',0,8),'PLAYSCNE');
  assert.equal(fields.FORM.readInt16LE(13),-1); // global scene
  assert.ok(fields.FORM.readInt16LE(17)>=0&&fields.FORM.readInt16LE(19)>=0);
  assert.equal(fields.PART.length,62*6);
  assert.equal(fields.FLAG.length,2*5); // win, loss, report, South pass, radar
  assert.equal(fields.PART.readInt32LE(29),sample.player.x*256);
  assert.ok(fields.PART.readInt16LE(60)>=0); // start route
  for(const [i,a] of sample.actors.entries()){
    const pos=62*(i+2);
    assert.equal(fields.PART.readUInt16LE(pos),i+2);
    assert.equal(fields.PART.toString('ascii',pos+2,pos+2+a.model.length),a.model);
    assert.equal(fields.PART.readInt16LE(pos+58)>=0,a.goal!=='none');
  }
  assert.throws(()=>validateDesign(blankDesign()));
  assert.throws(()=>validateDesign({...sample,actors:Array(11).fill(sample.actors[0])}));
  assert.throws(()=>validateDesign({...sample,points:[...sample.points,...sample.points]}));
  assert.throws(()=>validateDesign({...sample,pack:'unlisted.PAK'}));
  assert.throws(()=>validateDesign({...sample,actors:[{...sample.actors[0],model:'unlisted'}]}));
  await assert.rejects(compileDesign(api,{...sample,player:{...sample.player,z:1}}),/clearance/);
  for(const r of regions){
    const d=blankDesign(r.pack);
    d.points.push({name:'Pass',x:d.player.x,y:d.player.y,radius:650});
    const result=await compileDesign(api,d);
    assert.equal(readAreas(result.mission)[0].bounds.radius,650);
    assert.equal(result.request.design.pack,r.pack);
  }
  for(const m of catalogue){
    const actor={...sample.actors[0],model:m.model,z:9000,speed:m.kind==='aircraft'?200:0};
    const out=await compileDesign(api,{...sample,actors:[actor],points:[]});
    assert.equal(readAreas(out.mission)[0].kind,'S');
    assert.ok(Buffer.from(out.mission).includes(Buffer.from(m.model)));
  }
  assert.deepEqual([regions.length,catalogue.length],[11,16]);
  console.log('Designer OK. Silent Relay, scene and actor hooks, selection limits, 11 regions and 16 models.');
  const packs=new Map(missions.map(m=>[m.pack,m.code]));packs.set('ARENA.PAK',null);
  for(const [pack,mission] of packs){
    const test={format:'flight-deck-map',version:1,mission,pack,heights:[{col:100,row:100,z:401}],areas:[],route:[]};
    validateProject(api,test);
    const data=await buildPak(api,test),v=new DataView(data.buffer,data.byteOffset,data.byteLength);
    assert.equal(v.getUint32(0,true),data.length);
    assert.equal(v.getUint32(4,true)&0xffffff,32);
  }
  assert.deepEqual([missions.length,people,areas,packs.size],[76,1971,366,18]);
  console.log('Studio OK. All 76 templates round trip, 1,971 actors, 366 areas, 18 packs and the Ridge Patrol edits.');
}finally{fs.closeSync(disc)}
