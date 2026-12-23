// Original scenarios for the CD flight interpreter. No campaign script or actor rows are copied.
import {landscape,terrainHeight} from './maps.js';
import {inbound} from './inbound.js';

export const catalogue=[
 ['MIG21','MiG-21','MIG-21R','GUNLOAD'],['MIG29','MiG-29','TWPGOONA','M29LOADA'],
 ['MIRAGE','Mirage 2000','MIRAGER','MIRLOADA'],['F-16GRAY','F-16','F-16','F16LOADA'],
 ['F-15','F-15 Eagle','F-15','F15LOADA'],['F-18','F-18 Hornet','F-18A','F18LOADA'],
 ['A-10','A-10 Thunderbolt','A-10A','A10LOAD'],['C130DES','C-130 transport','C-130',''],
 ['HANGAR3','Large hangar','NULL','','HANGAR3D'],['HANGB22','Hangar','NULL','','HANGB22D'],
 ['RDRSTL2','Radar station','NULL','','DRADARST'],['TOWA24','Control tower','NULL','','TOWA24D'],
 ['DRUMD24','Fuel tanks','NULL','','DRUM1D'],['MILA10','Barracks','NULL','','MILA12D'],
 ['MILC20','Military building','NULL','','MILC22D'],['OILA8','Oil derrick','NULL','','OILA8D']
].map(([model,name,cast,load,wreck=''])=>({model,name,cast,load,wreck,kind:cast==='NULL'?'building':'aircraft'}));
const byId=id=>catalogue.find(o=>o.model===id);
export const regions=[["MAURITAN","Mauritania",-70000,130400,2580],
  ["ALASKA","Alaska",-134000,-58000,455],
  ["CANYON","Arizona",-128000,126000,2080],
  ["SANFRAN","California",74520,3550,160],
  ["EGYPT","Egypt",25720,57505,1720],
  ["EUROPE","Germany",-99600,-102000,2200],
  ["ANDMAL1","Peru I",-36390,-157500,1652],
  ["ANDMAL2","Peru II",-118860,121111,3970],
  ["QUEBEC","Quebec",121600,-75257,1050],
  ["RHODEI","Rhode Island",-128523,147400,1620],
  ["TURKEY","Turkey",99750,-146000,1845]].map(([f,name,x,y,z])=>({pack:f+'.PAK',name,x,y,z,heading:0,speed:0}));
export function blankDesign(pack='MAURITAN.PAK'){
  const b=regions.find(m=>m.pack===pack);
  check(b,'Unsupported region.');
  return {format:'flight-deck-mission',version:1,title:'New mission',pack,
    player:{x:b.x+4000,y:b.y-7400,z:pack==='MAURITAN.PAK'?4050:Math.max(4800,b.z+2300),heading:b.y < -125000?0:180,speed:215},actors:[],points:[]};
}
export function exampleDesign(){
  return {...blankDesign(),title:'Silent Relay',
    player:{x:-66000,y:123000,z:2970,heading:180,speed:150},actors:[
    {model:'RDRSTL2',team:'enemy',x:-66000,y:117000,z:2590,heading:0,speed:0,goal:'destroy'},
    {model:'HANGAR3',team:'enemy',x:-64800,y:117500,z:2555,heading:90,speed:0,goal:'none'},
    {model:'MIG21',team:'enemy',x:-61700,y:101000,z:4250,heading:345,speed:190,goal:'none'},
    {model:'C130DES',team:'friendly',x:-69900,y:119000,z:3900,heading:180,speed:145,goal:'protect'}
  ],points:[{name:'South pass',x:-66000,y:120000,radius:1000}]};
}
export function waveDesign(){
  const d=exampleDesign();
  d.title='Silent Relay II';d.version=3;
  d.radio=[{event:'destroy',index:0,text:'Two MiG-29s inbound from the south!',pcm:inbound}];
  for(const side of [-1,1])d.actors.push({
    model:'MIG29',team:'enemy',x:-66000+side*2000,y:103000,z:3600,heading:side<0?10:350,
    speed:240,goal:'destroy',arrival:{event:'destroy',index:0}
  });
  return d;
}
// Indices refer to the editable roster, before adding PLAYER and STRIBASE.
export function triggerSource(d,a){
  const t=a.arrival;
  if(!t||!Number.isInteger(t.index))return undefined;
  return t.event==='enter'?d.points[t.index]:t.event==='destroy'?d.actors[t.index]:undefined;
}
export function dependsOn(d,a,source){
  const seen=new Set();
  while(a&&!seen.has(a)){
    if(a===source)return true;
    seen.add(a);a=triggerSource(d,a);
  }
  return false;
}
function check(test,text){if(!test)throw Error(text)}
const within=(n,l,h)=>Number.isInteger(n)&&n>=l&&n<=h;
const label=(s,n)=>typeof s==='string'&&s.trim().length>0&&s.length<=n&&/^[ -~]+$/.test(s);
const xy=a=>a&&within(a.x,-175000,175000)&&within(a.y,-175000,175000);
const record=value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
function narration(pcm){
  // Unsigned 8-bit mono PCM, 11,111 samples/s. Check encoded size before scanning.
  if(typeof pcm!=='string'||pcm.length<2964||pcm.length>888880||pcm.length%4!==0||
     !/^[a-zA-Z0-9+/]+={0,2}$/.test(pcm))return false;
  const last=pcm.slice(-4),tail=atob(last);
  // Reject noncanonical padding without decoding the entire recording on every edit.
  return btoa(tail)===last&&within((pcm.length/4-1)*3+tail.length,2222,666660);
}
function validatePresentation(p){
  check(record(p),'Version 4 needs mission presentation content.');
  const names=Object.keys(p);
  check(within(names.length,1,3)&&names.every(k=>['briefing','success','failure'].includes(k)),
    'Use one to three presentation entries for briefing, success or failure.');
  for(const name of names){
    const entry=p[name];
    check(record(entry)&&Object.hasOwn(entry,'text')&&Object.keys(entry).every(k=>k==='text'||k==='pcm'),
      'Each presentation entry needs a text field and may include a recording.');
    const {text}=entry,hasAudio=Object.hasOwn(entry,'pcm');
    // Count Unicode code points, including newlines, without splitting surrogate pairs.
    check(typeof text==='string'&&text.length<=4800&&!/[\uD800-\uDFFF]/u.test(text)&&Array.from(text).length<=2400,
      'Use up to 2,400 Unicode characters per presentation entry.');
    if(hasAudio)check(narration(entry.pcm),'Use 0.2 to 60 seconds of base64-encoded narration.');
    check(text.trim()||hasAudio,'Add text or a recording to each presentation entry.');
  }
}
export function validateDesign(d){
  check(d?.format==='flight-deck-mission'&&[1,2,3,4].includes(d.version)&&regions.some(r=>r.pack===d.pack),'Choose a supported mission project and an original campaign region.');
  if(d.version===4)validatePresentation(d.presentation);
  else check(!Object.hasOwn(d,'presentation'),'Presentation entries require a version 4 mission.');
  check(label(d.title,40),'Use 1–40 plain English characters for the mission name.');
  check(Array.isArray(d.actors)&&d.actors.length<=10&&Array.isArray(d.points)&&d.points.length<=4,'Limit the mission to ten placed units and four checkpoints.');
  for(const [i,a] of [d.player,...d.actors].entries()){
    const obj=i?byId(a?.model):{name:'Player',kind:'aircraft'};
    check(obj,'Unknown model.');const air=obj.kind==='aircraft';
    check(xy(a)&&within(a.z,air?0:-12000,12000)&&within(a.heading,0,359)&&within(a.speed,air?100:0,air?450:0),'Check the position, speed and heading for '+obj.name+'.');
    if(i)check(['friendly','enemy'].includes(a.team)&&['protect','destroy','none'].includes(a.goal),'Choose a team and objective for each unit.');
  }
  for(const a of d.points)check(xy(a)&&label(a.name,24)&&within(a.radius,250,30000),'Each checkpoint needs a name, position and radius between 250 and 30,000 m.');
  check(d.player.arrival==null&&d.points.every(p=>p.arrival==null),'Only placed aircraft can arrive as reinforcements.');
  for(const a of d.actors)if(a.arrival!=null){
    check(d.version>=2&&byId(a.model).kind==='aircraft','Only placed aircraft in version 2 or later can arrive as reinforcements.');
    const source=triggerSource(d,a);
    check(source&&(a.arrival.event==='enter'||(source.team==='enemy'&&source.goal==='destroy')),'Choose a fly-through zone or a marked enemy target as the trigger.');
    check(!dependsOn(d,source,a),'An aircraft cannot trigger its own arrival, even through another unit.');
  }
  if(d.radio!=null){
    check(d.version>=3&&Array.isArray(d.radio)&&d.radio.length<=4,'Use version 3 or later with up to four radio calls.');
    const sources=new Set();
    for(const call of d.radio){
      const source=triggerSource(d,{arrival:call});
      check(source&&(call.event==='enter'||(source.team==='enemy'&&source.goal==='destroy')),'Choose a marked target or zone for each radio call.');
      check(!sources.has(source),'Assign only one radio call to each trigger.');sources.add(source);
      check(label(call.text,40),'Give each call a caption of 1 to 40 printable English characters.');
      check(typeof call.pcm==='string'&&call.pcm.length<=74076&&/^[a-zA-Z0-9+/]+={0,2}$/.test(call.pcm)&&call.pcm.length%4===0&&within(atob(call.pcm).length,2222,55555),'A radio recording must last 0.2 to 5 seconds.');
    }
  }
  for(const [i,p] of d.points.entries())for(const q of d.points.slice(0,i)){
    check(Math.hypot(p.x-q.x,p.y-q.y)>Math.abs(p.radius-q.radius),'Move the smaller checkpoint outside the larger one so both can be triggered.');
  }
  check(d.points.length||d.actors.some(a=>a.goal==='destroy'),'Place a checkpoint or mark at least one unit for destruction.');
}
const enc=new TextEncoder(),ascii=s=>enc.encode(s),pad=n=>new Uint8Array(n);
function cat(...arr){
  const r=pad(arr.reduce((s,b)=>s+b.length,0));let at=0;
  for(const b of arr){r.set(b,at);at+=b.length}
  return r;
}
const field=(s,n)=>{const r=pad(n);r.set(ascii(s.slice(0,n)));return r};
const w=n=>[n&255,n>>>8&255],fixed=n=>[0,n&255,n>>>8&255,n>>>16&255];
const xyz=(x,y,z)=>[...fixed(x),...fixed(y),...fixed(z)];
const chunk=(id,b)=>cat(ascii(id),[0,0,b.length>>8,b.length&255],b,pad(b.length%2));
const form=(id,...chunks)=>chunk('FORM',cat(ascii(id),...chunks));
const effects='FLARE CHAFF FUELEXP1 FUELEXP2 EXPLODE1 EXPLODE2 GUNSPARK GENDEB1 GENDEB2 GENDEB3 GENDEB4 GENDEB5 GENDEB6 GENDEB7 GENDEB8 GENDEB9 F16DDEB2 F16GDEB3 F16GDEB4 EJECSEAT EJGUY CHUTE DCHUTE SMOKEGEN DEBGRAY DEBDES'.split(' ');

function build(d){
  const base=regions.find(r=>r.pack===d.pack);
  const programs=[],rows=[],roles=[],scenes=[],areas=[],spots=[],messages=[];
  function prog(...ops){programs.push([...ops,0,0]);return programs.length-1}
  function part(a,role,model,load,wreck,team,active=-1,update=-1,killed=-1,init=-1){
    const index=rows.length;
    roles.push(field(role,9));
    rows.push(cat(w(index),field(model,8),field(wreck,8),field(load,8),[255,255,0],
      xyz(a.x,a.y,a.z),w(a.heading),w(a.speed),[team,255,255],pad(6),w(active),w(update),w(killed),w(init)));
  }
  function scene(area,enter,tick,leave,members){
    return chunk('SCNE',cat([1],w(area),w(enter),w(tick),w(leave),[0],w(180),pad(12),...members.map(w)));
  }
  const route=[];
  function target(a,name){
    const id=spots.length;spots.push(cat(w(-1),xyz(a.x,a.y,Math.max(3500,a.z||0))));
    messages.push(cat(ascii(name.slice(0,24)),[0]));route.push(0xa5,id,0xab,id);
  }
  let flag=3;
  const goals=new Map();
  function complete(source){
    const arrivals=[];
    d.actors.forEach((a,i)=>{if(triggerSource(d,a)===source)arrivals.push(0x90,i+2)});
    const id=flag++;
    goals.set(source,id);
    // Latch before activating the reserves. A second crossing must not respawn them.
    return arrivals.length?prog(0x45,id,0x48,65,0x52,id,...arrivals,0x08,65):prog(0x52,id);
  }
  for(const a of d.points){
    areas.push(cat([67],field(a.name,32),xyz(a.x,a.y,-1000),fixed(20000),fixed(a.radius)));
    scenes.push(scene(areas.length-1,complete(a),-1,-1,[]));target(a,a.name);
  }
  for(const a of d.actors)if(a.goal==='destroy')target(a,'Strike '+a.model);
  if(!areas.length)areas.push(cat([83],field('Base',32),xyz(base.x,base.y,base.z),fixed(2000)));
  const nav=prog(...route);
  part(d.player,'PLAYER','F-16DES','','',1,-1,-1,-1,nav);
  const report=prog(0x45,2,0x48,78,0x45,1,0x49,65,0xab,21,0x52,2,0x08,65,0x45,0,0x49,78,0xab,20,0x52,2,0x08,78);
  part(base,'STRIBASE','STRIBASE','','',1,-1,report);
  const escort=d.actors.findIndex(a=>!a.arrival&&a.team==='friendly'&&a.goal==='protect'&&byId(a.model).kind==='aircraft');
  let assigned=false;
  const primary=d.actors.findIndex(a=>!a.arrival&&a.team==='enemy'&&byId(a.model).kind==='aircraft');
  const hasInitialFighter=d.actors.some(a=>!a.arrival&&a.team==='enemy'&&byId(a.model).kind==='aircraft'&&a.model!=='C130DES');
  for(const a of d.actors){
    const o=byId(a.model),air=o.kind==='aircraft',friendly=a.team==='friendly';
    const shown=air?prog(0xb6,255):-1;
    let action=-1;
    if(air&&a.model!=='C130DES'){
      if(!friendly){
        const first=!assigned&&(!a.arrival||!hasInitialFighter);
        action=prog(0xa7,first&&escort>=0?escort+2:0);
        if(first)assigned=true;
      }
      else if(primary>=0)action=prog(0xa7,primary+2);
    }
    const dead=a.goal==='destroy'?complete(a):a.goal==='protect'?prog(0x52,1,0x53,0):-1;
    part(a,o.cast,a.model,o.load,o.wreck,friendly?1:255,shown,action,dead);
  }
  const work=[0x45,1,0x48,70];
  for(let i=3;i<flag;i++)work.push(0x45,i,0x49,78);
  // Calls belong to the base's update program. Their sent bits never gate victory.
  const radio=[];
  (d.radio||[]).forEach((call,i)=>{
    const done=flag++,next=66+i,goal=goals.get(triggerSource(d,{arrival:call}));
    radio.push(0x45,goal,0x49,next,0x45,done,0x48,next,0x52,done,0xab,28+i,0x4e,78,0x08,next);
  });
  programs[report].unshift(...radio);
  const tick=prog(...work,0x52,0,0x08,70,0xa0,5,0x46,78,0x0f,1,0x08,78);
  const exit=prog(0x11,0,0x14,0,0x11,1,0x14,7,0x10,122,0x14,6);
  scenes.unshift(scene(-1,-1,tick,exit,rows.map((_,i)=>i).filter(i=>i<2||!d.actors[i-2].arrival)));
  // NAME with 15 characters plus NUL halts the CD loader (9018-FFFF). INFO retains the full title.
  return form('MISN',chunk('VERS',w(1280)),chunk('INFO',cat(ascii(d.title),[0])),chunk('TUNE',[1]),chunk('NAME',cat(ascii(d.title.slice(0,14)),[0])),
    form('WRLD',chunk('FILE',field(base.pack.split('.')[0],8))),chunk('AREA',cat(...areas)),chunk('SPOT',cat(...spots)),chunk('NUMS',[]),chunk('MSGS',cat(...messages)),
    chunk('FLAG',pad(2*flag)),chunk('CAST',cat(...roles)),chunk('PROG',cat(...programs)),chunk('PART',cat(...rows)),chunk('TEAM',w(0)),
    form('PLAY',...scenes),chunk('LOAD',cat(...effects.map(x=>field(x,9)))),chunk('CACH',[]));
}
export async function compileDesign(api,project){
  validateDesign(project);
  const d=structuredClone(project);
  if(d.version===4){
    // Briefings and debriefings play only in Studio. Keep the original launcher protocol.
    delete d.presentation;
    d.version=d.radio?.length?3:d.actors.some(a=>a.arrival)?2:1;
    if(d.version<3)delete d.radio;
  }
  const land=await landscape(api,d.pack);
  for(const a of [d.player,...d.actors]){
    const floor=terrainHeight(land,a.x,a.y);
    if(a!==d.player&&byId(a.model).kind==='building')a.z=floor;
    else check(a.z>=floor+200,(a.model||'Player')+' needs 200 m of ground clearance. Raise the altitude to '+(floor+200)+' m or more.');
  }
  const mission=build(d);
  check(mission.length<=2540,'The mission is too large for the reserved practice slot.');
  const inventory=Uint8Array.from(atob(api.missions.find(m=>m.code==='1B').stores),c=>c.charCodeAt(0));
  check(new TextDecoder().decode(inventory.slice(20,28))==='MISN-1B\0','Unexpected player inventory.');
  inventory[26]=65;
  return {mission,inventory,request:{code:'1A',design:d}};
}
