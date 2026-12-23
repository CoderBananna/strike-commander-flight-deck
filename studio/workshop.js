import {missionIff,applyAreas,readAreas,validateProject,buildPak} from './maps.js';
const weapons={SWINDERJ:'AIM-9J',SWINDERM:'AIM-9M',AMRAAM:'AIM-120',DURANDAL:'Durandal',MK20:'Mk20 Rockeye',MK82:'Mk82', 'GBU-15G':'GBU-15','AGM-65D':'Maverick',POD:'Rocket pod','20MM':'20 mm gun'};
const decoder=new TextDecoder('windows-1252'),encoder=new TextEncoder();
const word=(b,i)=>b[i]|(b[i+1]<<8),i24=(b,i)=>((word(b,i)|(b[i+2]<<16))<<8)>>8;
const str=(b,i,n)=>decoder.decode(b.subarray(i,i+n)).split('\0')[0].trim();
function require(ok,reason='This project is incomplete or from another version.'){if(!ok)throw new Error(reason)}
const range=(x,l,h)=>Number.isInteger(x)&&x>=l&&x<=h;
function chunk(b,tag){
  const v=new DataView(b.buffer,b.byteOffset,b.byteLength);
  for(let i=12;i+8<=b.length;){
    const len=v.getUint32(i+4);require(i+8+len<=b.length);
    if(str(b,i,4)===tag)return {start:i+8,len};
    i+=8+len+(len&1);
  }
  throw new Error('Missing '+tag+' record.');
}
export function decode(m,b){
  const part=chunk(b,'PART'),cast=chunk(b,'CAST'),actors=[],stores=[];
  require(part.len%62===0);
  for(let i=part.start;i<part.start+part.len;i+=62){
    const n=word(b,i),name=n*9+9<=cast.len?str(b,cast.start+n*9,9):'';
    actors.push({id:actors.length,start:i,name,model:str(b,i+2,8).toUpperCase(),load:str(b,i+18,8),
      x:i24(b,i+30),y:i24(b,i+34),z:i24(b,i+38),heading:word(b,i+41),speed:word(b,i+43),anchor:word(b,i+26),relative:!!b[i+28]});
  }
  const inv=Uint8Array.from(atob(m.stores),c=>c.charCodeAt(0)),raw=decoder.decode(inv),pos=raw.indexOf('WPNS',raw.indexOf('PLYR'));
  require(pos>0);
  const len=new DataView(inv.buffer).getUint32(pos+4);
  require(len%10===0&&len+pos+8<=inv.length);
  for(let i=pos+8;i<pos+8+len;i+=10)stores.push({weapon:str(inv,i+2,8),count:word(inv,i)});
  return {actors,stores,inv,pos,areas:readAreas(b),b};
}
function blank(m){return {format:'flight-deck-map',version:1,pack:m.pack,mission:m.code,heights:[],areas:[],route:[]}}
function fresh(m,base){return {format:'flight-deck-sortie',version:1,title:m.title,map:blank(m),actors:[],stores:structuredClone(base.stores)}}
export function check(api,m,base,p){
  require(p?.format==='flight-deck-sortie'&&p.version===1&&typeof p.title==='string'&&p.title.trim().length&&p.title.length<=72,'Give this mission a name, up to 72 characters.');
  validateProject(api,p.map);
  require(p.map.mission===m.code&&p.map.areas.every(a=>base.areas[a.id]));
  require(Array.isArray(p.actors)&&new Set(p.actors.map(a=>a.id)).size===p.actors.length);
  for(const a of p.actors)require(range(a.id,0,base.actors.length-1)&&range(a.x,-180000,180000)&&range(a.y,-180000,180000),'Actor coordinates must be whole numbers from −180000 to 180000.');
  for(const a of p.actors)require((a.z==null||range(a.z,-12000,24000))&&(a.heading==null||range(a.heading,0,359))&&(a.speed==null||range(a.speed,0,450)),'Use whole numbers. Z ranges from −12000 to 24000, heading from 0 to 359 and speed from 0 to 450.');
  require(Array.isArray(p.stores)&&p.stores.length===base.stores.length);
  require(new Set(p.stores.map(a=>a.weapon)).size===p.stores.length,'Choose a different weapon for each group.');
  let n=0;
  for(const [i,w] of p.stores.entries()){
    const gun=base.stores[i].weapon==='20MM';
    require(typeof w.weapon==='string'&&Object.hasOwn(weapons,w.weapon)&&gun===(w.weapon==='20MM'));
    require(range(w.count,1,gun?1000:6),'Use 1–6 stores per group and 1–1000 gun rounds.');
    if(!gun)n+=w.count;
  }
  require(n<=10,'Limit external stores to ten in total.');
}
export function native(base,p){
  const mission=applyAreas(base.b,p.map),inventory=base.inv.slice();
  for(const a of p.actors){
    const j=base.actors[a.id].start;
    for(let k=0;k<3;k++){mission[j+30+k]=a.x>>(8*k);mission[j+34+k]=a.y>>(8*k);if(a.z!=null)mission[j+38+k]=a.z>>(8*k)}
    const view=new DataView(mission.buffer,mission.byteOffset,mission.byteLength);
    if(a.heading!=null)view.setUint16(j+41,a.heading,true);
    if(a.speed!=null)view.setUint16(j+43,a.speed,true);
  }
  p.stores.forEach((w,i)=>{
    const at=base.pos+8+10*i;
    inventory.fill(0,at,at+10);inventory[at]=w.count;inventory[at+1]=w.count>>8;
    inventory.set(encoder.encode(w.weapon),at+2);
  });
  return {mission,inventory};
}
function base64(b){let s='';for(let i=0;i<b.length;i+=8192)s+=String.fromCharCode(...b.subarray(i,i+8192));return btoa(s)}
function save(name,b,type='application/octet-stream'){
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([b],{type}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
export async function mount(root,api){
  root.innerHTML=`<div class="workspace workshop">
  <aside class="rail"><label class="eyebrow" for="template">Mission template</label>
  <select id="template"></select><div id="edition" class="muted"></div>
  <div class="wk-brief"><span id="jet" class="eyebrow"></span><h3 id="objective"></h3>
  <p id="brief"></p><small id="guide"></small></div>
  <div class="wk-map"><div class="eyebrow">Terrain &amp; objectives</div><p id="edits"></p>
  <button id="editmap">Edit in Maps ↗</button></div>
  <div class="toolbar"><button id="load">Import project</button><input hidden type="file" id="import" accept=".json,application/json">
  <button id="reset">Reset</button></div>
  <button id="example">Try Ridge Patrol · 1A</button>
  <small>Save your project before you reload or close this tab, or you’ll lose your edits.</small>
  </aside>
  <section class="stage">
   <div class="panel wk-head"><div><label class="eyebrow" for="title">Custom practice flight</label><input id="title" maxlength="72"></div>
    <div class="toolbar"><button id="save">Save project</button><button id="fly" class="primary">▶ Test flight</button></div>
    <div id="notice" role="status"></div></div>
   <div class="panel"><div class="wk-row"><h3>Player loadout</h3><small id="total"></small></div>
    <div id="stations"></div>
    <small>Keep the template’s weapon groups. Fit up to six stores per group and ten in total. A different loadout can change how hard the mission is.</small></div>
   <div class="panel"><div class="wk-row"><h3>Cast &amp; starting positions</h3><small id="count"></small></div>
    <div class="wk-people"><div id="roster" class="listing"></div>
    <div class="wk-detail"><div class="eyebrow" id="part"></div><h2 id="who"></h2><p id="kit" class="muted"></p>
      <div class="wk-xy"><label>Record X<input type="number" id="east" min="-180000" max="180000"></label>
      <label>Record Y<input type="number" id="north" min="-180000" max="180000"></label>
      <label>Record Z<input type="number" id="alt" min="-12000" max="24000"></label>
      <label>Heading °<input type="number" id="heading" min="0" max="359"></label>
      <label>Speed<input type="number" id="speed" min="0" max="450"></label></div>
      <div class="toolbar"><button id="inspect">View model ↗</button><button id="restore">Restore position</button></div>
      <small id="anchor"></small>
    </div></div>
   </div>
   <details class="panel"><summary>Export game files for local testing</summary>
    <p>Use these CD files with your own tools and keep the originals intact. Share the project JSON so other players can rebuild the files from their own copies.</p>
    <div class="toolbar"><button id="iff">Mission IFF</button><button id="inventory">Player inventory IFF</button><button id="pak">Terrain PAK</button></div>
    <p class="muted">Your custom name and route notes stay in the project. The mission keeps the original code, scripts and win conditions. Compatibility with Rémi’s engine is unverified.</p></details>
   </section></div>`;
  const $=id=>root.querySelector('#'+id),drafts=api.sorties||(api.sorties=new Map());
  let m,base,p,selected=0,seq=0;
  const status=(text,error=false)=>{$('notice').textContent=text;$('notice').classList.toggle('warning',error)};
  const report=e=>status(e.message||String(e),true);
  const trigger=fn=>async()=>{try{await fn()}catch(e){report(e)}};
  for(const [group,main] of [['Strike Commander',true],['Tactical Operations',false]]){
    const opt=document.createElement('optgroup');opt.label=group;
    for(const ms of api.missions.filter(x=>!!x.page===main))opt.append(new Option(ms.code+' · '+ms.title,ms.code));
    $('template').append(opt);
  }
  function validate(){
    $('fly').hidden=!api.info.canFly;
    $('total').textContent=p.stores.reduce((n,w)=>w.weapon==='20MM'?n:n+(w.count||0),0)+' / 10 external stores';
    try{
      check(api,m,base,p);
      status(!api.info.canFly?'To fly this mission, export the project and open it in Flight Deck on Windows.':
        (p.map.heights.length?'Includes custom terrain. ':'')+'Confirm in Flight Deck to fly in a separate profile.');
      for(const id of ['save','fly','iff','inventory','pak'])$(id).disabled=false;
      return true;
    }catch(e){
      report(e);for(const id of ['save','fly','iff','inventory','pak'])$(id).disabled=true;return false;
    }
  }
  function refreshRoster(){
    for(const a of base.actors){
      const btn=$('roster').children[a.id];
      btn.setAttribute('aria-pressed',String(selected===a.id));
      btn.textContent=(p.actors.some(x=>x.id===a.id)?'● ':'')+String(a.id+1).padStart(2,'0')+'   '+(a.name||a.model||'Script')+(a.model&&a.name!==a.model?'   /   '+a.model:'');
    }
  }
  function pick(id){
    selected=id;const a=base.actors[id],entry=p.actors.find(x=>x.id===id)||a;
    refreshRoster();
    $('who').textContent=a.name||a.model||'Script';
    $('part').textContent='PART  /  '+String(id+1).padStart(2,'0')+'   ·   '+(a.model||'No model');
    $('kit').textContent=a.load?'Loadout   /   '+a.load:'No fixed loadout on this actor';
    const anchor=base.areas[a.anchor];
    $('anchor').textContent=(a.relative?'Player-relative offset':anchor?'Offset from area '+(anchor.name||('#'+a.anchor)):'World coordinates')+' · Scripts may move this actor after spawn.';
    $('alt').value=entry.z??a.z;$('heading').value=entry.heading??a.heading;$('speed').value=entry.speed??a.speed;
    $('inspect').disabled=!a.model||a.model==='NULL';$('east').value=entry.x??'';$('north').value=entry.y??'';
  }
  function draw(){
    $('template').value=m.code;$('title').value=p.title;
    $('edition').textContent=m.page?'Strike Commander':'Tactical Operations';
    $('jet').textContent=m.jet+'   /   '+m.world;$('objective').textContent=m.title;$('brief').textContent=m.brief;
    $('guide').textContent=m.page?'Playtesters’ Guide · p. '+m.page:'Tactical Operations · CD mission';
    $('edits').textContent=p.map.pack+' · '+p.map.heights.length+' elevations, '+p.map.areas.length+' area moves, '+p.map.route.length+' route notes.';
    $('stations').replaceChildren();
    p.stores.forEach((w,i)=>{
      const group=document.createElement('div'),type=document.createElement('select'),qty=document.createElement('input'),gun=w.weapon==='20MM';
      for(const [key,name] of Object.entries(weapons))if((key==='20MM')===gun)type.append(new Option(name,key));
      type.value=w.weapon;type.disabled=gun;type.setAttribute('aria-label','Weapon group '+(i+1));
      qty.type='number';qty.min=1;qty.max=gun?1000:6;qty.value=w.count??'';qty.setAttribute('aria-label','Quantity '+(i+1));
      type.onchange=()=>{w.weapon=type.value;validate()};qty.oninput=()=>{w.count=qty.value===''?null:Number(qty.value);validate()};
      group.append(type,qty);$('stations').append(group);
    });
    $('count').textContent=base.actors.length+' records';$('roster').replaceChildren();
    for(const a of base.actors){const btn=document.createElement('button');btn.onclick=()=>pick(a.id);$('roster').append(btn)}
    pick(Math.max(0,base.actors.findIndex(x=>x.name==='PLAYER')));$('roster').scrollTop=$('roster').children[selected].offsetTop-$('roster').children[0].offsetTop;
    validate();
  }
  async function open(code,input){
    const job=++seq,ms=api.missions.find(q=>q.code===code);require(ms,'Choose a campaign template. The training arena has no campaign script.');
    const source=decode(ms,await missionIff(api,ms));if(job!==seq)return;
    let draft=drafts.get(code)||fresh(ms,source);
    if(api.mapDrafts?.has(code))draft.map=structuredClone(api.mapDrafts.get(code));
    if(input){
      const candidate=input.format==='flight-deck-map'?{...draft,map:input}:input;
      check(api,ms,source,candidate);draft=candidate;
    }
    m=ms;base=source;p=draft;api.lastSortie=code;drafts.set(code,p);
    if(input){
      (api.mapDrafts??=new Map()).set(code,structuredClone(p.map));
      api.mapDesk={pack:m.pack,code};
    }
    draw();
  }
  $('template').onchange=trigger(async()=>{
    const panel=root.querySelector('.workshop');panel.inert=true;
    try{await open($('template').value)}finally{panel.inert=false;if(m)$('template').value=m.code}
  });
  $('title').oninput=()=>{p.title=$('title').value;validate()};
  $('east').oninput=$('north').oninput=$('alt').oninput=$('heading').oninput=$('speed').oninput=()=>{
    const a=base.actors[selected],x=$('east').valueAsNumber,y=$('north').valueAsNumber;
    p.actors=p.actors.filter(q=>q.id!==selected);
    const z=$('alt').valueAsNumber,heading=$('heading').valueAsNumber,speed=$('speed').valueAsNumber;
    if(a.x!==x||a.y!==y||a.z!==z||a.heading!==heading||a.speed!==speed)p.actors.push({id:selected,x,y,z,heading,speed});
    refreshRoster();validate();
  };
  $('restore').onclick=()=>{p.actors=p.actors.filter(q=>q.id!==selected);pick(selected);validate()};
  $('inspect').onclick=()=>api.toObject(base.actors[selected].model);
  $('editmap').onclick=()=>api.toMap(p.map);
  $('example').onclick=trigger(async()=>{
    const response=await fetch('ridge.json');
    require(response.ok,'Sample unavailable. Reopen Studio from Flight Deck.');
    const sample=await response.json();
    const ms=api.missions.find(q=>q.code==='1A');
    if(drafts.has('1A')||api.mapDrafts?.has('1A')){
      const original=fresh(ms,decode(ms,await missionIff(api,ms)));
      if((api.mapDrafts?.has('1A')||JSON.stringify(drafts.get('1A'))!==JSON.stringify(original))&&!confirm('Replace your 1A draft with Ridge Patrol?'))return;
    }
    await open('1A',sample);
  });
  $('load').onclick=()=>$('import').click();
  $('import').onchange=trigger(async()=>{
    const f=$('import').files[0];$('import').value='';if(!f)return;
    require(f.size<10000000,'Project is too large.');
    const next=JSON.parse(await f.text()),code=next.map?.mission??next.mission;
    if(drafts.has(code)&&!confirm('Replace the current draft for this template?'))return;
    await open(code,next);
  });
  $('reset').onclick=()=>{if(confirm('Reset this flight to the original template?')){p=fresh(m,base);drafts.set(m.code,p);api.mapDrafts?.delete(m.code);draw()}};
  $('save').onclick=()=>{if(validate())save(m.code+'-'+p.title.replace(/[^a-z0-9_-]+/gi,'-')+'.json',JSON.stringify(p,null,2),'application/json')};
  $('iff').onclick=trigger(()=>save('MISN-'+m.code+'.IFF',native(base,p).mission));
  $('inventory').onclick=trigger(()=>save('OP2MISN.IFF',native(base,p).inventory));
  $('pak').onclick=trigger(async()=>save(m.pack,await buildPak(api,p.map)));
  $('fly').onclick=trigger(async()=>{
    if(!validate())return;
    const q=structuredClone(p);$('fly').disabled=true;
    try{
      const terrain=q.map.heights.length?base64(await buildPak(api,q.map)):'';
      await api.fly({code:q.map.mission,actors:q.actors,areas:q.map.areas,stores:q.stores,terrain});
      status('Request sent. Switch to Flight Deck and confirm the test flight.');
    }finally{validateButtons()}
  });
  function validateButtons(){try{check(api,m,base,p);$('fly').disabled=false}catch{}}
  const incoming=api.openProject;api.openProject=null;
  root.querySelector('.workshop').inert=true;
  await open(incoming?.mission||api.lastSortie||'1A',incoming);
  root.querySelector('.workshop').inert=false;
  return ()=>{seq++};
}
