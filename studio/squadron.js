// Southwind's house rules. Amounts are thousands of dollars, as in gameflow.
// Only events travel in the save. Rebuild balances, airframe and crew availability on load.
export const weapons=['SWINDERJ','DURANDAL','MK20','MK82','GBU-15G','POD','AGM-65D','SWINDERM','AMRAAM'];
const initial=[44,16,36,44,2,10,14,10,10];
export const crew=['Echo','Hawk','Lark'],cost={ready:0,light:60,heavy:180,lost:500};
export function contract(){return {funds:1500,overhead:100,fee:350,record:true,autoRepair:true,entries:[]}}
export const systems=['Engine','Fuel','Rudder','Elevator','Aileron','Left wing','Right wing','Landing gear','Flaps','Brakes','Hydraulics','Gun','Radar','Radio','Pilot',...Array.from({length:8},(_,i)=>'Hardpoint '+(i+1)),'Flight controls'];
export function assess(values){
  require(Array.isArray(values)&&values.length===48);
  let points=0;
  const hits=[];
  for(const [i,name] of systems.entries()){
    const max=values[i],n=values[i+24];
    require(num(max,100)&&max>0&&num(n,max));
    points+=n;
    if(n)hits.push(name+' '+n+'/'+max);
  }
  // Southwind tariff, independent of the original game's in-flight response.
  const critical=[0,23].some(i=>values[24+i]===values[i]);
  const grade=points===0?'ready':critical||points>=10?'heavy':'light';
  return {points,grade,hits};
}
export const money=v=>(v<0?'-':'')+'$'+(Math.abs(v)*1000).toLocaleString('en-US');
function require(ok){if(!ok)throw Error('Invalid Southwind squadron record. Check the flight log, crew and budget.')}
const num=(v,max=65535)=>Number.isInteger(v)&&v>=0&&v<=max;
const fields=(o,list)=>o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).every(k=>list.includes(k));
export function resultEntry(r={}){
  return {jets:r.jets??0,dead:r.dead??[],killed:r.killed??false,score:r.score??0,
    air:r.air??0,ground:r.ground??0,pay:r.pay??0,stock:r.stock??null,damage:'ready',repairs:[],inspection:null};
}
export function settle(c,report,outcome){
  const entry=resultEntry(report);
  const q=c.squadron;
  if(q.record!==false&&report?.inspection!=null&&!entry.jets&&!entry.killed){
    const h=hangar(c);
    entry.inspection=report.inspection.slice();
    entry.damage=assess(entry.inspection).grade;
    const balance=h.funds-q.overhead+(entry.pay||(outcome==='success'?q.fee:0));
    if(q.autoRepair!==false&&entry.damage!=='ready'&&balance>=cost[entry.damage])entry.repairs.push(h.tail);
  }
  return entry;
}
export function hangar(c){
  const q=c.squadron;if(!q)return null;
  require(fields(q,['funds','overhead','fee','entries','record','autoRepair'])&&['record','autoRepair'].every(k=>!(k in q)||typeof q[k]==='boolean')&&[q.funds,q.overhead,q.fee].every(n=>num(n,99999))&&Array.isArray(q.entries)&&q.entries.length===c.history.length);
  const jets=['ready','ready','ready'],dead=new Set(),log=[];
  let funds=q.funds,score=0,stock=initial.slice(),losses=0;
  function dispatch(){
    const pilot=crew.find(x=>!dead.has(x.toUpperCase())),tail=jets.indexOf('ready');
    const hold=!pilot?'No surviving pilots.':tail<0?'No airworthy aircraft.':funds<q.overhead?'Insufficient funds for departure.':'';
    return {pilot,tail,hold};
  }
  for(const [i,e] of q.entries.entries()){
    const {pilot,tail,hold}=dispatch();
    require(!hold&&fields(e,Object.keys(resultEntry()))&&num(e.jets,16)&&typeof e.killed==='boolean'&&
     Array.isArray(e.dead)&&e.dead.length<=32&&e.dead.every(n=>typeof n==='string'&&/^[\x20-\x7e]{1,16}$/.test(n))&&
     num(e.score,4294967295)&&num(e.air)&&num(e.ground)&&num(e.pay)&&
     ['ready','light','heavy'].includes(e.damage)&&Array.isArray(e.repairs)&&e.repairs.length<=3);
    if(e.stock!==null){
      require(Array.isArray(e.stock)&&e.stock.length===9&&e.stock.every(n=>num(n)));
      // Southwind has no resupply step. A different starting template must not refill bins.
      stock=e.stock.map((n,j)=>Math.min(n,stock[j]));
    }
    const before=funds,casualties=[];
    const lose=name=>{if(!dead.has(name)){dead.add(name);casualties.push(name)}};
    if(e.killed)lose(pilot.toUpperCase());
    for(const name of e.dead){
      const key=name.trim().toUpperCase();require(key.length>0);
      lose(key==='PLAYER'?pilot.toUpperCase():key);
    }
    // The designer currently dispatches one squadron jet. Protected transports are not ours.
    const lost=Math.max(e.jets,+e.killed);
    if(e.inspection!=null)require(!lost&&e.damage===assess(e.inspection).grade);
    require(!lost||e.damage==='ready');
    losses+=lost;
    jets[tail]=lost?'lost':e.damage;
    for(let j=1;j<lost&&jets.includes('ready');j++)jets[jets.indexOf('ready')]='lost';
    const paid=e.pay||(c.history[i]==='success'?q.fee:0);
    funds+=paid-q.overhead-lost*cost.lost;score+=e.score;
    let service=0;
    for(const j of e.repairs){
      require(num(j,2)&&['light','heavy'].includes(jets[j])&&funds>=cost[jets[j]]);
      funds-=cost[jets[j]];service+=cost[jets[j]];jets[j]='ready';
    }
    log.push({pilot,tail,paid,service,lost,casualties,delta:funds-before,funds});
  }
  return {...dispatch(),jets,dead:[...dead],score,stock,losses,log,funds};
}
export function inspect(c,damage,repair){
  const q=c.squadron,e=q.entries.at(-1);
  if(!e)throw Error('Fly a mission first.');
  const next={...e,damage:damage??e.damage,repairs:repair==null?e.repairs:[...e.repairs,repair]};
  const test={...c,squadron:{...q,entries:[...q.entries.slice(0,-1),next]}};
  hangar(test);q.entries[q.entries.length-1]=next;
}
export function dispatch(c){
  const h=hangar(c);if(!h)return {};
  if(h.hold)throw Error(h.hold+' Check Squadron before flying.');
  return {callsign:h.pilot,stock:h.stock,recordDamage:c.squadron.record!==false};
}
export function fresh(c){
  const data={...c,history:[]};
  if(c.squadron)data.squadron={...c.squadron,entries:[]};
  return data;
}
