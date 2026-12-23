// Flight Deck campaigns live outside the original pilot's career.
// Progress is an ordered list of confirmed results. Replay it to find the next flight.
import {validateDesign, exampleDesign} from './compiler.js';
import {contract,hangar,settle} from './squadron.js';

export const maxFlights=24,maxBytes=24*1024*1024;
function check(ok,message){if(!ok)throw Error(message)}
const result=s=>s==='success'||s==='failure';
const keys=(o,names)=>o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).every(k=>names.includes(k));
export function campaign(title,missions){
  return {format:'flight-deck-campaign',version:1,title,start:0,
    flights:missions.map((mission,i)=>({mission:structuredClone(mission),success:i+1<missions.length?i+1:null,failure:null})),history:[]};
}
export function replay(c){
  let current=c.start;
  const path=[];
  for(const outcome of c.history){
    check(current!==null&&result(outcome),'The flight log contains an invalid or out-of-sequence result.');
    const next=c.flights[current][outcome];
    path.push({from:current,outcome,next});
    current=next;
  }
  return {current,path};
}
export function validateCampaign(c){
  check(keys(c,['format','version','title','start','flights','history','squadron'])&&c.format==='flight-deck-campaign'&&
    (c.version===1?!('squadron' in c):c.version===2&&!!c.squadron),'Open a Flight Deck campaign JSON file.');
  check(typeof c.title==='string'&&c.title.trim()&&c.title.length<=60&&!/[\x00-\x1f]/.test(c.title),'Enter a campaign title of up to 60 characters.');
  check(Array.isArray(c.flights)&&c.flights.length>=1&&c.flights.length<=maxFlights,'A campaign holds 1 to '+maxFlights+' missions.');
  const valid=i=>Number.isInteger(i)&&i>=0&&i<c.flights.length;
  check(valid(c.start),'Choose an existing first mission.');
  for(const [i,f] of c.flights.entries()){
    check(keys(f,['mission','success','failure'])&&[f.success,f.failure].every(n=>n===null||valid(n)),'Check both destinations for mission '+(i+1)+'.');
    try{validateDesign(f.mission)}catch(e){throw Error('Mission '+(i+1)+' · '+e.message)}
  }
  check(Array.isArray(c.history)&&c.history.length<=4096,'The flight log is missing or too long.');
  check(new Blob([JSON.stringify(c)]).size<=maxBytes,'Keep the campaign under 24 MB. Remove a recording or split the campaign.');
  const route=replay(c);hangar(c);return route;
}
export function routing(c){
  const seen=new Set([c.start]),exits=new Set();
  for(const i of seen)for(const n of [c.flights[i].success,c.flights[i].failure])if(n!==null)seen.add(n);
  // Compute a fixed point, including branches that merge and retry loops.
  for(let last=-1;last!==exits.size;){
    last=exits.size;
    for(const i of seen)if([c.flights[i].success,c.flights[i].failure].some(n=>n===null||exits.has(n)))exits.add(i);
  }
  return {unreachable:c.flights.map((_,i)=>i).filter(i=>!seen.has(i)),trapped:[...seen].filter(i=>!exits.has(i))};
}
export function advance(c,source,step,outcome,report){
  const {current}=replay(c);
  check(current!==null&&current===source&&step===c.history.length,'That flight has already been processed or the route changed.');
  if(['cancelled','incomplete'].includes(outcome))return current;
  check(result(outcome),'Unrecognised result.');
  check(c.history.length<4096,'Flight log full. Save your campaign and start a new run.');
  if(c.squadron){
    const entries=[...c.squadron.entries,settle(c,report??{},outcome)];
    const updated={...c,history:[...c.history,outcome],squadron:{...c.squadron,entries}};
    validateCampaign(updated);c.squadron=updated.squadron;
  }
  c.history.push(outcome);
  return c.flights[current][outcome];
}
export function removeFlight(c,index){
  check(!c.history.length&&c.flights.length>1&&Number.isInteger(index)&&!!c.flights[index],'Restart the campaign before changing its route.');
  c.flights.splice(index,1);
  const remap=n=>n===index?null:n>index?n-1:n;
  c.start=remap(c.start)??0;
  for(const f of c.flights){f.success=remap(f.success);f.failure=remap(f.failure)}
}
export function southwind(relay){
  const base=exampleDesign();
  const gate=(name,y)=>({name,x:-66000,y,radius:1200});
  const player={...base.player,z:3680,speed:190};
  function mission(title,actors,points,briefing,success,failure){
    return {...base,version:4,title,player:{...player},actors,points,
      presentation:{briefing:{text:briefing},success:{text:success},failure:{text:failure}}};
  }
  const corridor=mission('Open Corridor',
    [{...base.actors[3],x:-67500,y:122200},{...base.actors[2],x:-57000,y:97900}],
    [gate('North gate',119500),gate('South gate',114000)],
    'The radar is silent. Our transport has a narrow window to get through. Fly south through both gates and keep the C-130 alive. Watch the eastern approach for a MiG-21.',
    'The transport is through. The last patrol is yours.','We lost the corridor. Strike Base has recalled the remaining flights.');
  const fuel=mission('Fuel Cut',
    [{...base.actors[0],model:'DRUMD24'},base.actors[1],{...base.actors[2],x:-56000,y:105000}],
    [gate('South pass',120000)],
    'The first strike fell short. A second patrol is refuelling near the large hangar. Cross the approach gate, then destroy the fuel tanks just west of the hangar. A MiG-21 is already airborne.',
    'Fuel stores destroyed. We have one last chance to secure the route.','The depot is still in enemy hands. The operation has been called off.');
  fuel.player={...base.player};
  const home=mission('Last Light',
    [{...base.actors[2],model:'MIG29',x:-65990,y:115000,z:3480,heading:0,speed:175,goal:'destroy'}],
    [gate('Patrol line',118000)],
    'One final contact eight kilometres south, heading straight for you. Cross the patrol line and bring down the MiG-29. Both objectives must be complete before Strike Base can clear the route.',
    'The last contact is down. The pass is clear. Operation Southwind is complete.',
    'The patrol could not secure the pass. Strike Base is closing the route.');
  const c=campaign('Operation Southwind',[relay,corridor,fuel,home]);
  c.version=2;c.squadron=contract();
  c.flights[0].failure=2;c.flights[1].success=3;
  validateCampaign(c);return c;
}
