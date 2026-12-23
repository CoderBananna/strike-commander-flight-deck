// Flight Deck terrain desk. Reads the user's own CD. No game data embedded.
// See docs/engine/{graphics,materials}.md. Positions are in DOS world units.
const maps = [
  ['ALASKA',3407872,506671,'Alaska'], ['ANDMAL1',3915776,531179,'Peru · I'],
  ['ANDMAL2',4448256,553538,'Peru · II'], ['ARENA',5003264,485314,'Arena'],
  ['CANYON',30064640,523559,'Arizona'], ['EGYPT',30588928,496969,'Egypt'],
  ['EUROPE',31086592,495688,'Germany'], ['HAWAII',31602688,160566,'Hawaii'],
  ['IRELAND',32092160,284097,'Ireland'], ['MAURITAN',40441856,514955,'Mauritania'],
  ['NICARAGA',41172992,470089,'Nicaragua'], ['QUEBEC',43194368,522816,'Quebec'],
  ['RHODEI',43720704,493137,'Rhode Island'], ['SANFRAN',44214272,383423,'California'],
  ['SIBERIA',44613632,570132,'Siberia'], ['SOAFRICA',45185024,513854,'South Africa'],
  ['SYRIA',46446592,556754,'Syria'], ['TURKEY',90593280,503320,'Turkey']
].map(([base, offset, length, world])=>({pack:base+'.PAK',offset,length,world}))
  .sort((a,b)=>a.world.localeCompare(b.world));

const M=360, size=M*M, lo=-180000, hi=180000;
const asView=b=>new DataView(b.buffer,b.byteOffset,b.byteLength);
const word=(b,i)=>b[i]|(b[i+1]<<8);
const uint24=(b,i)=>word(b,i)|(b[i+2]<<16);
const stringAt=(b,i,n)=>String.fromCharCode(...b.subarray(i,i+n)).split('\0')[0].trim();
const within=(n,min,max)=>Number.isInteger(n)&&n>=min&&n<=max;
const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
const mapFor=pack=>maps.find(m=>m.pack===pack);
const check=(ok,msg='Unexpected map data. Use the supported CD edition.')=>{
  if(!ok)throw new Error(msg);
};

// PAK folders have a 24-bit end offset and tagged 24-bit member offsets.
function folder(data) {
  const count=uint24(data,4)/4-1;
  check(within(count,1,4096)&&data.length===uint24(data,0));
  const members=[];
  for(let k=0;k<count;k++){
    const start=uint24(data,4*k+4),end=uint24(data,(k+1)%count===0?0:4*k+8);
    check(start>=4*(count+1)&&end>=start&&end<=data.length);
    members.push(data.subarray(start,end));
  }
  return members;
}
function repack(original,members){
  const header=4*(members.length+1);
  const length=members.reduce((n,b)=>n+b.length,header);
  check(length<0x1000000);
  const out=new Uint8Array(length),view=asView(out);
  view.setUint32(0,length,true);
  let pos=header;
  members.forEach((b,i)=>{
    view.setUint32(4*i+4,pos|(original[4*i+7]<<24),true);
    out.set(b,pos);pos+=b.length;
  });
  return out;
}

// LSB-first LZW. The encoder follows the decoder's dictionary width,
// including the one-code delay before a newly emitted prefix is available.
function unpack(b,length) {
  check(asView(b).getUint32(0,true)===length);
  const out=new Uint8Array(length),from=new Uint16Array(4096),span=new Uint16Array(4096);
  let width=9,next=258,bit=32,pos=0,previous=-1;
  while(pos<length){
    check(bit+width<=b.length*8);
    const code=(uint24(b,bit>>3)>>(bit&7))&((1<<width)-1);
    bit+=width;
    if(code===256){width=9;next=258;previous=-1;continue;}
    const start=pos;
    if(code<256)out[pos++]=code;
    else{
      check(code>257 && code<=next && previous>=0);
      const p=code===next?previous:from[code];
      const n=code===next?start-previous+1:span[code];
      check(n>0&&p<pos&&pos+n<=out.length);
      for(let i=0;i<n;i++)out[pos++]=out[p+i];
    }
    if(previous>=0&&next<4096){
      from[next]=previous;span[next++]=start-previous+1;
      if(next===(1<<width)&&width<12)width++;
    }
    previous=start;
  }
  return out;
}
function compress(raw){
  const out=new Uint8Array(2*raw.length+10);
  asView(out).setUint32(0,raw.length,true);
  let width=9,bit=32,next=258;
  function emit(code){
    let i=bit>>3,v=code<<(bit&7);
    out[i]|=v;out[i+1]|=v>>8;out[i+2]|=v>>16;
    bit+=width;
    if(next===(1<<width)&&width<12)width++;
  }
  const dict=new Map();
  emit(256);
  let prev=raw[0];
  for(let i=1;i<raw.length;i++){
    const key=(prev<<8)|raw[i];
    if(dict.has(key))prev=dict.get(key);
    else{
      emit(prev);
      dict.set(key,next++);
      prev=raw[i];
    }
  }
  emit(prev);emit(257);
  const b=out.slice(0,Math.ceil(bit/8));
  check(unpack(b,raw.length).every((v,i)=>v===raw[i]),'Tile compression did not round-trip.');
  return b;
}

async function source(api,pack){
  const rec=mapFor(pack);
  check(rec,'Unknown terrain pack.');
  const data=await api.read(rec.offset,rec.length);
  check(data.length===rec.length&&stringAt(data,80,4)==='ELEV'&&word(data,88)===15);
  return data;
}

export function validateProject(api,p){
  const valid=(x,msg)=>check(x,msg||'Unrecognised map project.');
  valid(p&&p.format==='flight-deck-map'&&p.version===1&&mapFor(p.pack));
  valid((p.pack==='ARENA.PAK'&&p.mission===null)||api.missions.some(m=>m.code===p.mission&&m.pack===p.pack),
    'The mission and terrain pack do not match.');
  for(const [name,max] of [['heights',size],['areas',128],['route',128]])
    valid(Array.isArray(p[name])&&p[name].length<=max,'Invalid '+name+' list.');
  const points=new Set(),ids=new Set();
  for(const h of p.heights){
    valid(h&&within(h.col,0,359)&&within(h.row,0,359)&&within(h.z,-12000,24000),'Invalid height point.');
    const key=h.row*M+h.col;
    valid(!points.has(key),'Duplicate height point.');points.add(key);
  }
  for(const a of [...p.areas,...p.route])
    valid(a&&within(a.x,lo,hi)&&within(a.y,lo,hi),'Point outside terrain bounds.');
  for(const a of p.areas){
    valid(within(a.id,0,127)&&!ids.has(a.id),'Invalid area index.');ids.add(a.id);
  }
  for(const a of p.route)
    valid(typeof a.name==='string'&&a.name.trim().length&&a.name.length<=36,'Invalid route label.');
  valid(p.mission!==null||!p.areas.length);
  return p;
}

export async function buildPak(api,project) {
  validateProject(api,project);
  const original=await source(api,project.pack);
  if(!project.heights.length)return original;
  const pak=folder(original), touched=new Map();
  for(const {col,row,z} of project.heights){
    const cell=Math.floor(row/20)*18+Math.floor(col/20);
    if(!touched.has(cell))touched.set(cell,[]);
    touched.get(cell).push({x:col%20,y:row%20,z});
  }
  check(pak.length===7&&pak[6].length===648);
  pak[6]=Uint8Array.from(pak[6]);
  const max=asView(pak[6]);
  for(let level=1;level<=3;level++){
    const step=1<<(level-1),N=20/step,tiles=folder(pak[level]);
    check(tiles.length===324);
    for(const [cell,changes] of touched){
      const selected=changes.filter(({x,y})=>x%step===0&&y%step===0);
      if(!selected.length)continue;
      const raw=unpack(tiles[cell],N*N*6),view=asView(raw);
      for(const {x,y,z} of selected)view.setInt16((y*N+x)*6/step,z,true);
      if(level===1){
        let peak=-32768;
        for(let i=0;i<raw.length;i+=6)peak=Math.max(peak,view.getInt16(i,true));
        // Some stock bounds include additional clearance. Never reduce it.
        max.setInt16(cell*2,Math.max(peak,max.getInt16(cell*2,true)),true);
      }
      tiles[cell]=compress(raw);
    }
    pak[level]=repack(pak[level],tiles);
  }
  return repack(original,pak);
}

// MISN positions are signed 24.8 fixed-point, little-endian. Flight Deck
// uses DOS X/Y with Z up. libRealSpace uses X/Z with Y up and negates the
// second axis on read. See Rémi Léonard's RSMission.cpp (parseMISN_AREA).
export function readAreas(iff){
  const view=asView(iff),out=[];
  check(stringAt(iff,0,4)==='FORM'&&stringAt(iff,8,4)==='MISN','Expected a Strike Commander MISN form.');
  for(let pos=12;pos+8<=iff.length;){
    const name=stringAt(iff,pos,4),n=view.getUint32(pos+4,false);
    pos+=8;const end=pos+n;check(end<=iff.length);
    if(name==='AREA'){
      while(pos<end){
        const kind=String.fromCharCode(iff[pos]);
        const length={S:49,C:53,B:65}[kind];
        check(length&&pos+length<=end,'Unknown mission area.');
        const unit=offset=>view.getInt32(pos+offset,true)/256;
        const bounds=kind==='B'?{east:unit(45),west:unit(49),north:unit(53),south:unit(57),height:unit(61)}
          :kind==='C'?{radius:unit(49),height:unit(45)}:{radius:unit(45)};
        out.push({id:out.length,kind,start:pos,name:stringAt(iff,pos+1,32),
          x:unit(33),y:unit(37),z:unit(41),bounds});
        pos+=length;
      }
      return out;
    }
    pos=end+(n&1);
  }
  throw new Error('This mission has no AREA list.');
}
export function applyAreas(iff,project){
  const out=Uint8Array.from(iff),areas=readAreas(out);
  for(const {id,x,y} of project.areas){
    check(within(id,0,areas.length-1)&&within(x,lo,hi)&&within(y,lo,hi),'Invalid mission area.');
    const i=areas[id].start;
    asView(out).setInt32(i+33,x*256,true);
    asView(out).setInt32(i+37,y*256,true);
  }
  return out;
}

export async function missionIff(api,mission) {
  const [base,count,length]=mission.page?[5488640,545,24574801]:[47003648,584,14420784];
  const tree=await api.read(base,8+count*74),v=asView(tree);
  check(v.getUint32(0,true)===count,'Unknown mission archive.');
  for(let i=8;i<tree.length;i+=74){
    if(stringAt(tree,i+1,65).toUpperCase().endsWith('\\MISSIONS\\MISN-'+mission.code+'.IFF')){
      const off=v.getUint32(i+66,true),n=v.getUint32(i+70,true);
      check(off+n<=length&&n>0&&n<1024*1024);
      return api.read(base+off,n);
    }
  }
  throw new Error('Mission data missing for '+mission.code+'.');
}


// Display a relief chart, with the original tile materials and generated
// hillshade. The palette here is cartographic, independent of DOS lighting.
export async function landscape(api,pack) {
  const pak=folder(await source(api,pack)),base=new Int16Array(size),surface=new Uint8Array(size);
  const objects=[],runways=[];
  check(pak.length===7&&folder(pak[1]).length===324);
  folder(pak[1]).forEach((tile,t)=>{
    const raw=unpack(tile,2400),v=asView(raw);
    const first=(t%18)*20+Math.floor(t/18)*20*M;
    for(let n=0;n<400;n++){
      const index=first+(n%20)+Math.floor(n/20)*M;
      base[index]=v.getInt16(n*6,true);
      surface[index]=raw[n*6+3];
    }
  });
  for(const tile of folder(pak[5])){
    const v=asView(tile);
    for(let i=2;i+70<=tile.length;i+=70){
      objects.push({name:stringAt(tile,i,8),x:v.getInt32(i+22,true)/256,
        y:v.getInt32(i+26,true)/256,z:v.getInt32(i+30,true)/256});
    }
  }
  // Runway/ground detail vertices are fixed-point, 13 bytes each.
  for(const t of folder(pak[4])){
    if(t.length<8)continue;
    const v=asView(t),count=word(t,0),verts=[];
    for(let j=8;j+13<=8+count*13&&j+13<=t.length;j+=13)
      verts.push({x:v.getInt32(j,true)/256,y:v.getInt32(j+4,true)/256});
    const triangles=[];
    const start=8+count*13,end=start+word(t,2)*16;
    check(end<=t.length);
    for(let j=start;j<end;j+=16){
      const tri=[verts[word(t,j+1)],verts[word(t,j+3)],verts[word(t,j+5)]];
      check(tri.every(Boolean));
      triangles.push(tri);
    }
    if(verts.length)runways.push({verts,triangles});
  }
  // Guard the four corners of each cell under a runway vertex or placed
  // object. The original overlays and object altitudes do not follow edits.
  const protectedCells=new Set();
  function protect(p){
    const x=Math.floor((p.x-lo)/1000),y=Math.floor((hi-p.y)/1000);
    for(const c of [x,x+1])for(const r of [y,y+1])
      if(within(c,0,M-1)&&within(r,0,M-1))protectedCells.add(r*M+c);
  }
  for(const a of objects)protect(a);
  for(const strip of runways)for(const v of strip.verts)protect(v);
  return {pack,base,surface,objects,runways,protectedCells};
}

// Each original cell splits from north-west to south-east. Interpolate
// only the three vertices of the triangle beneath this world position.
export function terrainHeight(land,x,y){
  const c=clamp((x-lo)/1000,0,M-1),r=clamp((hi-y)/1000,0,M-1);
  const i=Math.min(Math.floor(c),M-2),j=Math.min(Math.floor(r),M-2);
  const u=c-i,v=r-j,k=j*M+i,h=land.base;
  const nw=h[k],ne=h[k+1],sw=h[k+M],se=h[k+M+1];
  return Math.round(nw+(u>=v?u*(ne-nw)+v*(se-ne):v*(sw-nw)+u*(se-sw)));
}

// Shared cartographic shading for the map editor and blank mission editor.
export function shadeChart(land,image,levels=land.base){
  const palette=[[25,82,110],[172,132,87],[136,139,86],[210,167,101],[67,121,94],[146,141,131],[208,219,218]];
  const {surface}=land;
  for(let i=0;i<size;i++){
    const z=levels[i],water=surface[i]===0;
    const west=i%M?levels[i-1]:z,east=(i+1)%M?levels[i+1]:z;
    const north=i>=M?levels[i-M]:z,south=i<size-M?levels[i+M]:z;
    const slope=Math.atan((east-west+south-north)/650);
    const elevation=clamp(z/9000,0,1);
    const shade=(water?0.9:0.79)+slope*.34+elevation*.25;
    const base=palette[surface[i]]||palette[1];
    const coast=water&&(north>0||south>0||east>0||west>0);
    const ice=water?0:elevation*0.4;
    for(let c=0;c<3;c++)image.data[4*i+c]=base[c]*shade*(1-ice)+ice*238+(coast?28:0);
    image.data[4*i+3]=255;
  }
}

// Mission actors are different from placed objects in the terrain. Those
// relative to the player's current attitude only acquire positions at runtime.
function actors(iff){
  if(!iff)return [];
  const view=asView(iff),out=[];
  for(let start=12;start+8<=iff.length;){
    const n=view.getUint32(start+4,false);
    const tag=stringAt(iff,start,4);
    start+=8;
    check(start+n<=iff.length);
    if(tag==='PART'){
      check(n%62===0);
      for(let i=start;i<start+n;i+=62){
        const unit=off=>view.getInt32(i+off,true)/256;
        out.push({name:stringAt(iff,i+2,8),slot:out.length,team:iff[i+45],anchor:word(iff,i+26),
          relative:!!iff[i+28],x:unit(29),y:unit(33),z:unit(37)});
      }
    }
    start+=n+(n&1);
  }
  return out;
}
const nameOf=a=>a.name.replace(/^\./,'')||'Area '+(a.id+1);
const origin={x:0,y:0};
const indexOf=(pos)=>clamp(Math.round((pos.x-lo)/1000),0,359)+
  M*clamp(Math.round((hi-pos.y)/1000),0,359);
const inside=pos=>pos&&pos.x>=lo&&pos.x<=hi&&pos.y>=lo&&pos.y<=hi;
const mapTools=[
 ['explore','Explore'],['elevation','Terrain'],['area','Mission areas'],['route','Flight plan']
];

function saveFile(name,data){
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([data],{type:name.endsWith('.json')?'application/json':'application/octet-stream'}));
  link.download=name;
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),30000);
}

export async function mount(root,api){
  root.innerHTML=`<div class="workspace fd-map">
    <div class="rail">
      <div class="panel">
        <label>Region<select data-field="map"></select></label>
        <label>Mission<select data-field="mission"></select></label>
        <div class="fdm-tabs">${mapTools.map(([id,name])=>'<button class="btn" data-tool="'+id+'">'+name+'</button>').join('')}</div>
        <div data-section="explore">
          <div data-field="intro"></div>
          <p class="muted">Drag to pan. Scroll to zoom. Select a gold marker to inspect the mission area.</p>
          <div data-field="inspect">
            <label>Models in this region<select data-field="object"></select></label>
            <p class="muted" data-field="objectInfo"></p>
            <div class="fdm-row"><button class="btn" data-field="locateModel">Locate</button>
            <button class="btn" data-field="viewModel">View model</button></div>
          </div>
          <div class="eyebrow">Mission areas</div>
          <div data-field="locations" class="listing"></div>
        </div>
        <div hidden data-section="elevation">
          <label>Brush<select data-field="brush"><option value="1">Raise</option><option value="-1">Lower</option><option value="level">Set height</option><option value="restore">Restore original</option></select></label>
          <label>Radius · <output data-field="radiusText">5</output> cells<input data-field="radius" type="range" min="0" max="18" value="5"></label>
          <label data-field="stepField">Change per stroke<input data-field="step" type="number" value="400" min="1" max="4000"></label>
          <label hidden data-field="heightField">Target height<input data-field="height" type="number" value="1500" min="-12000" max="24000"></label>
          <label class="fdm-protect"><input data-field="protect" type="checkbox" checked>Protect airfields and objects</label>
          <p class="muted">Drag to paint or hold Shift and drag to pan. The brush skips protected blue points. Edits carry across matching terrain detail levels. Textures and buildings stay put.</p>
        </div>
        <div hidden data-section="area">
          <label>Mission area<select data-field="area"></select></label>
          <p class="muted" data-field="areaInfo"></p>
          <p class="muted">Drag a marker or enter its coordinates below. Triggers and units placed relative to the area may move with it. Scripts and fixed targets stay put.</p>
        </div>
        <div hidden data-section="route">
          <p class="muted">Click to plot your route and drag points to adjust it. The JSON keeps these notes for you. They won’t change your flight in the game.</p>
          <label>Route point<select data-field="pin"></select></label>
          <label>Callout<input data-field="name" maxlength="36"></label>
          <button class="btn" data-field="remove">Delete point</button>
        </div>
        <div data-field="coords" hidden>
          <div class="fdm-row"><label>X<input type="number" data-field="x" min="-180000" max="180000"></label>
          <label>Y<input type="number" data-field="y" min="-180000" max="180000"></label></div>
          <div class="fdm-row"><button class="btn" data-field="move">Set position</button><button class="btn" data-field="focus">Locate</button></div>
        </div>
      </div>
    </div>
    <div class="stage">
      <div class="toolbar">
        <button class="btn" data-field="minus" aria-label="Zoom out">−</button>
        <button class="btn" data-field="fit">Fit</button>
        <button class="btn" data-field="plus" aria-label="Zoom in">+</button>
        <label><input type="checkbox" data-field="grid" checked> Grid</label>
        <label><input type="checkbox" data-field="labels" checked> Areas</label>
        <label><input type="checkbox" data-field="models" checked> Objects</label>
        <label title="Fixed and area-relative spawn points"><input type="checkbox" data-field="spawns"> Spawns</label>
        <button class="btn" data-field="undo">Undo</button>
        <button class="btn" data-field="reset">Reset</button>
      </div>
      <div class="fdm-screen">
        <canvas tabindex="0" aria-label="Terrain map. Zoom with plus and minus. Pan with arrow keys."></canvas>
        <div class="fdm-key">
          <span class="fdm-gold">◆</span> Area &nbsp;
          <span class="fdm-white">■</span> Object &nbsp;
          <span data-field="actorKey" hidden>▲ Spawn &nbsp;</span>
          <span class="fdm-aqua">●</span> Plan
        </div>
        <span class="fdm-north">▲<br>N</span>
      </div>
      <div class="fdm-readout"><span data-field="position">Loading terrain…</span><span data-field="scale"></span></div>
      <div class="panel">
        <div class="toolbar">
          <button class="btn primary" data-field="workshop">Open in workshop</button>
          <button class="btn" data-field="save">Save project</button>
          <button class="btn" data-field="load">Import JSON</button>
          <input type="file" accept=".json,application/json" hidden data-field="file">
          <span class="muted" data-field="changes"></span>
        </div>
        <div role="status" class="fdm-status" data-field="message"></div>
        <details><summary>Local game files · experimental</summary>
          <p>Share only the project JSON. These exports include original game data, so use them in a separate test copy of your game. Maps exports terrain and mission areas. Use Mission workshop to include unit and weapon changes.</p>
          <div class="fdm-row"><button class="btn" data-field="pak">Export terrain PAK</button><button class="btn" data-field="iff">Export mission IFF</button></div>
        </details>
      </div>
    </div>
  </div>`;
  const $=key=>root.querySelector('[data-field="'+key+'"]');
  const canvas=root.querySelector('canvas'),ctx=canvas.getContext('2d');
  const raster=document.createElement('canvas');
  raster.width=raster.height=M;
  const painter=raster.getContext('2d'),image=painter.createImageData(M,M);
  const tools=root.querySelectorAll('[data-tool]'),sections=root.querySelectorAll('[data-section]');
  const regions=api.missions;
  const drafts=api.mapDrafts||(api.mapDrafts=new Map());
  let models=[],selected=-1;
  let land,levels,areas=[],original=[],route=[],mission,iff,mode='explore',history=[];
  let zoom=1,mid=origin,cursor,drag,area=0,pin=0,w=0,h=0,scale=1;
  let changed=true,frame,busy=true,disposed=false,epoch=0;
  const chosen=()=>mode==='area'?areas[area]:mode==='route'?route[pin]:null;
  const setOptions=(select,items,empty='None')=>{
    select.replaceChildren(...(items.length?items:[['',empty]]).map(([v,text])=>new Option(text,v)));
    select.disabled=!items.length;
  };
  const say=(msg,error=false)=>{$('message').textContent=msg;$('message').classList.toggle('fdm-error',error);};
  const report=e=>say(e.message||String(e),true);
  const draftKey=()=>mission?.code||land.pack;
  function project(){
    const heights=[];
    for(let i=0;i<size;i++)if(levels[i]!==land.base[i])
      heights.push({col:i%M,row:Math.floor(i/M),z:levels[i]});
    const edits=areas.filter((a,i)=>a.x!==original[i].x||a.y!==original[i].y).map(({id,x,y})=>({id,x,y}));
    return {format:'flight-deck-map',version:1,pack:land.pack,mission:mission?.code??null,
      heights,areas:edits,route:route.map(({name,x,y})=>({name,x,y}))};
  }
  function restore(p){
    levels=land.base.slice();
    areas=original.map(a=>({...a}));
    route=[];
    if(p){
      for(const a of p.heights)levels[a.row*M+a.col]=a.z;
      for(const {id,x,y} of p.areas)Object.assign(areas[id],{x,y});
      route=p.route.map(({name,x,y})=>({name,x,y}));
    }
    area=Math.min(area,Math.max(areas.length-1,0));
    pin=Math.min(pin,Math.max(route.length-1,0));
    changed=true;
  }
  function snapshot(){
    history.push({levels:levels.slice(),areas:areas.map(a=>({...a})),route:route.map(a=>({...a})),area,pin});
    if(history.length>30)history.shift();
  }
  function positionOf(model){
    if(!model||model.relative)return null;
    const a=areas[model.anchor];
    return a?{...model,x:a.x+model.x,y:a.y+model.y,z:a.z+model.z}:model;
  }
  function inspect(){
    const model=models[selected];
    $('inspect').hidden=!models.length;
    $('viewModel').hidden=!api.toObject;
    $('viewModel').disabled=!model;
    $('object').value=model?selected:'';
    const p=positionOf(model);
    $('locateModel').disabled=!inside(p);
    const info=!model?'Choose a model to find it on the map.'
      :!p?'Player-relative spawn. The game sets its position when it appears.'
      :(model.slot!==undefined?'Spawn · ':'')+'X '+Math.round(p.x)+'   Y '+Math.round(p.y)+'   Z '+Math.round(p.z);
    $('objectInfo').textContent=info;
  }
  function update(){
    inspect();
    const a=areas[area];
    if(a){
      const kind={S:'Sphere',C:'Cylinder',B:'Box'}[a.kind],b=a.bounds;
      const span=a.kind==='B'?(b.east+b.west)+' × '+(b.north+b.south):'Radius '+b.radius;
      $('areaInfo').textContent=kind+' · '+span+' · Z '+a.z;
    }
    const p=project();
    if(p.heights.length||p.areas.length||p.route.length)drafts.set(draftKey(),p);else drafts.delete(draftKey());
    const other=api.sorties?.get(mission?.code);
    if(other)other.map=p;
    const count=(n,label)=>n+' '+label+(n===1?'':'s');
    $('changes').textContent=[count(p.heights.length,'height'),count(p.areas.length,'area'),count(p.route.length,'note')].join(' · ');
    $('undo').disabled=!history.length;
    $('reset').disabled=!drafts.has(draftKey());
    $('pak').disabled=!p.heights.length;
    $('iff').disabled=!p.areas.length;
    $('workshop').hidden=!api.toWorkshop||!mission;
    $('coords').hidden=!chosen();
    $('name').disabled=$('remove').disabled=!route[pin];
    $('name').value=route[pin]?.name||'';
    setOptions($('pin'),route.map((v,i)=>[i,(i+1)+' · '+v.name]));
    $('pin').value=pin;
    $('area').value=area;
    if(chosen()){$('x').value=chosen().x;$('y').value=chosen().y;}
    for(const b of $('locations').querySelectorAll('button'))b.setAttribute('aria-pressed',String(+b.value===area));
    draw();
  }
  function selectTool(next){
    if(busy)return;
    mode=next;
    for(const b of tools)b.setAttribute('aria-pressed',String(b.dataset.tool===mode));
    for(const s of sections)s.hidden=s.dataset.section!==mode;
    canvas.style.cursor=mode==='explore'?'grab':'crosshair';
    if(mode==='area')$('labels').checked=true;
    update();
  }


  async function open(pack,code,imported=null){
    const ticket=++epoch;
    busy=true;
    root.querySelector('.fd-map').setAttribute('aria-busy','true');
    drag=null;cursor=null;
    try{
      const options=regions.filter(m=>m.pack===pack);
      const next=options.find(m=>m.code===code)||options[0];
      const [terrain,bytes]=await Promise.all([
        pack===land?.pack?land:landscape(api,pack),
        next?missionIff(api,next):null
      ]);
      if(ticket!==epoch||disposed)return;
      const positions=bytes?readAreas(bytes):[];
      const key=next?.code||pack;
      let p=imported||drafts.get(key);
      if(p){
        validateProject(api,p);
        check(p.areas.every(a=>a.id<positions.length),'Area does not exist in this mission.');
      }
      if(imported&&drafts.has(key)&&JSON.stringify(drafts.get(key))!==JSON.stringify(imported)&&
          !confirm('Replace the unsaved edits for '+key+' with the imported project?')){
        if(land)return;
        imported=null;p=drafts.get(key);
      }
      const actorList=actors(bytes);
      for(const edit of api.sorties?.get(next?.code)?.actors||[]){
        const actor=actorList[edit.id];
        if(actor&&within(edit.x,lo,hi)&&within(edit.y,lo,hi)){
          actor.x=edit.x;actor.y=edit.y;actor.z=edit.z??actor.z;actor.edited=true;
        }
      }
      mission=next;land=terrain;iff=bytes;original=positions;
      selected=-1;
      models=[...terrain.objects,...actorList].map((m,i)=>({...m,index:i}));
      const list=$('object');
      list.replaceChildren(new Option('Select object or actor…',''));
      for(const [label,start,end] of [['Placed objects',0,land.objects.length],['Mission actors',land.objects.length,models.length]]){
        if(start===end)continue;
        const group=document.createElement('optgroup');group.label=label;
        for(const m of models.slice(start,end)){
          const team=m.team===1?' · Ally':m.team===255?' · Enemy':'';
          group.append(new Option((m.index-start+1)+' · '+m.name+team+(m.edited?' · Edited':''),m.index));
        }
        list.append(group);
      }
      area=pin=0;history=[];zoom=1;mid=origin;
      restore(p);
      $('map').value=pack;
      setOptions($('mission'),options.map(m=>[m.code,m.code+' · '+m.title]),'Terrain only');
      $('mission').value=mission?.code||'';
      setOptions($('area'),areas.map(a=>[a.id,nameOf(a)]));
      $('intro').textContent=mission?.brief||'Terrain study. Arena has no campaign mission.';
      $('locations').replaceChildren(...areas.map(a=>{
        const b=document.createElement('button');
        b.textContent=nameOf(a);
        b.value=a.id;
        b.onclick=()=>{area=a.id;locate(a);update();};
        return b;
      }));
      for(const b of tools)b.disabled=b.dataset.tool==='area'&&!areas.length;
      busy=false;
      selectTool('explore');
      say((imported?'Project loaded. ':p?'Draft restored. ':'')+
        pack+' · '+land.objects.length+' map objects · '+areas.length+' areas. Coordinates use game units.');
    }catch(e){
      if(!land)throw e;
      $('map').value=land.pack;$('mission').value=mission?.code||'';
      report(e);
    }finally{
      if(ticket===epoch&&!disposed){busy=false;root.querySelector('.fd-map').removeAttribute('aria-busy');}
    }
  }
  function paintRelief(){
    shadeChart(land,image,levels);
    painter.putImageData(image,0,0);changed=false;
  }

  const px=x=>w/2+(x-mid.x)*scale,py=y=>h/2-(y-mid.y)*scale;
  const onScreen=p=>px(p.x)>-8&&px(p.x)<w+8&&py(p.y)>-8&&py(p.y)<h+8;
  const point=e=>{
    const r=canvas.getBoundingClientRect();
    return {x:Math.round(mid.x+(e.clientX-r.left-w/2)/scale),y:Math.round(mid.y-(e.clientY-r.top-h/2)/scale)};
  };
  function closest(group,p,r=12){
    let found=null,dist=r/scale;
    for(const a of group){
      const d=Math.hypot(p.x-a.x,p.y-a.y);
      if(d<dist){found=a;dist=d;}
    }
    return found;
  }
  function draw(){
    if(!frame&&!disposed)frame=requestAnimationFrame(render);
  }
  function render(){
    frame=null;
    if(!land||disposed)return;
    const ratio=clamp(devicePixelRatio||1,1,2);
    w=canvas.clientWidth;h=canvas.clientHeight;
    if(!w||!h)return;
    if(canvas.width!==Math.round(w*ratio)||canvas.height!==Math.round(h*ratio)){
      canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
    }
    scale=Math.min(w,h)*zoom/(2*hi);
    ctx.setTransform(ratio,0,0,ratio,0,0);
    ctx.clearRect(0,0,w,h);
    if(changed)paintRelief();
    ctx.imageSmoothingEnabled=zoom<5;
    ctx.drawImage(raster,px(lo-500),py(hi+500),2*hi*scale,2*hi*scale);

    if($('grid').checked){
      ctx.strokeStyle='#10233145';ctx.lineWidth=1;
      ctx.beginPath();
      const spacing=zoom>=8?5000:20000;
      for(let v=lo;v<=hi;v+=spacing){
        ctx.moveTo(px(v),py(hi));ctx.lineTo(px(v),py(lo));
        ctx.moveTo(px(lo),py(v));ctx.lineTo(px(hi),py(v));
      }
      ctx.stroke();
    }
    const occupied=[];
    function label(a,text,color,priority){
      const left=px(a.x),top=py(a.y);
      ctx.font='600 12px "Segoe UI", sans-serif';
      const width=Math.ceil(ctx.measureText(text).width)+12;
      const x=left+10+width<=w?left+10:left-width-10;
      for(const offset of [-10,-28,9]){
        const y=top+offset;
        if(!priority&&(y<0||y>h-20||occupied.some(o=>x<o.right&&x+width>o.x&&Math.abs(o.y-y)<21)))continue;
        occupied.push({x,y,right:x+width});
        ctx.fillStyle='rgba(5,19,30,0.88)';ctx.fillRect(x,y,width,20);
        ctx.fillStyle=color;ctx.fillText(text,x+6,y+14);
        break;
      }
    }
    if(mode==='elevation'&&$('protect').checked&&$('brush').value!=='restore'){
      const s=Math.max(2,scale*1000);
      ctx.fillStyle='#73cfff77';
      for(const k of land.protectedCells)
        ctx.fillRect(px((k%M)*1000+lo)-s/2,py(hi-Math.floor(k/M)*1000)-s/2,s,s);
    }
    if(mode==='area'&&areas[area]){
      const a=areas[area],b=a.bounds;
      ctx.fillStyle='rgba(255,204,77,0.12)';ctx.strokeStyle='#ffe094';
      ctx.lineWidth=1.7;ctx.setLineDash([6,4]);ctx.beginPath();
      if(a.kind==='B')
        ctx.rect(px(a.x-b.west),py(a.y+b.north),(b.east+b.west)*scale,(b.north+b.south)*scale);
      else ctx.arc(px(a.x),py(a.y),Math.abs(b.radius)*scale,0,2*Math.PI);
      ctx.fill();ctx.stroke();ctx.setLineDash([]);
    }
    if($('models').checked){
      for(const strip of land.runways){
        ctx.fillStyle='#d2dbe0';ctx.strokeStyle='#e3f2f6';ctx.lineWidth=.9;
        ctx.beginPath();
        for(const [a,b,c] of strip.triangles){
          ctx.moveTo(px(a.x),py(a.y));ctx.lineTo(px(b.x),py(b.y));ctx.lineTo(px(c.x),py(c.y));ctx.closePath();
        }
        ctx.fill();ctx.stroke();
      }
      for(const a of land.objects){
        if(!onScreen(a))continue;
        ctx.fillStyle='#08263a';ctx.fillRect(px(a.x)-3,py(a.y)-3,7,7);
        ctx.fillStyle='#fafbfc';ctx.fillRect(px(a.x)-2,py(a.y)-2,5,5);
      }
    }
    $('actorKey').hidden=!$('spawns').checked;
    const visible=shownModels();
    if($('spawns').checked){
      for(const a of visible){
        if(a.slot===undefined||!onScreen(a))continue;
        const x=px(a.x),y=py(a.y);
        ctx.fillStyle=a.team===1?'#92e4ff':a.team===255?'#ff957a':'#d0d6e9';
        ctx.strokeStyle='#0b1e2c';ctx.lineWidth=1.6;
        ctx.beginPath();ctx.moveTo(x,y-6);ctx.lineTo(x+5,y+4);ctx.lineTo(x-5,y+4);ctx.closePath();ctx.fill();ctx.stroke();
      }
    }
    const hovered=cursor&&$('labels').checked&&closest(areas,cursor);
    const overObject=cursor&&closest(visible,cursor,8);
    const gold='#ffcb57',aqua='#87f4db';
    if(route.length){
      ctx.strokeStyle='#041625';ctx.lineWidth=4;ctx.beginPath();
      for(const p of route)ctx.lineTo(px(p.x),py(p.y));
      ctx.stroke();ctx.strokeStyle=aqua;ctx.lineWidth=2;ctx.setLineDash([5,5]);ctx.stroke();ctx.setLineDash([]);
      for(const [i,p] of route.entries()){
        if(!onScreen(p))continue;
        ctx.fillStyle=aqua;ctx.strokeStyle='#061b2d';
        ctx.beginPath();ctx.arc(px(p.x),py(p.y),chosen()===p?7:5,0,Math.PI*2);ctx.fill();ctx.stroke();
        label(p,(i+1)+' · '+p.name,aqua,p===chosen());
      }
    }
    if($('labels').checked){
      for(const a of areas){
        if(!onScreen(a))continue;
        const x=px(a.x),y=py(a.y);
        if(a.id===area&&mode!=='route'){
          ctx.strokeStyle='#ffda89';ctx.lineWidth=1.8;
          ctx.beginPath();ctx.arc(x,y,11,0,Math.PI*2);ctx.stroke();
        }
        ctx.beginPath();ctx.moveTo(x,y-7);ctx.lineTo(x+7,y);ctx.lineTo(x,y+7);ctx.lineTo(x-7,y);ctx.closePath();
        ctx.fillStyle=gold;ctx.strokeStyle='#051b2b';ctx.lineWidth=2;ctx.fill();ctx.stroke();
      }
      if(hovered)label(hovered,nameOf(hovered),gold,true);
      for(const a of areas)if(onScreen(a)&&a!==hovered)label(a,nameOf(a),gold,false);
    }
    const selectedModel=mode==='explore'&&visible.find(a=>a.index===selected);
    if(selectedModel&&onScreen(selectedModel)){
      const x=px(selectedModel.x),y=py(selectedModel.y);
      ctx.strokeStyle='#ecffff';ctx.lineWidth=1.8;
      ctx.strokeRect(x-9,y-9,18,18);label(selectedModel,selectedModel.name,'#ecffff',true);
    }
    if(overObject&&!hovered&&overObject.index!==selected)label(overObject,overObject.name,'#f4fbff',true);
    if(mode==='elevation'&&inside(cursor)){
      const idx=indexOf(cursor);
      const x=px((idx%M)*1000+lo),y=py(hi-Math.floor(idx/M)*1000);
      ctx.beginPath();ctx.arc(x,y,Math.max(3,(+$('radius').value+.5)*1000*scale),0,Math.PI*2);
      ctx.fillStyle='#81efd723';ctx.strokeStyle='#d4fff7';ctx.lineWidth=1.6;ctx.fill();ctx.stroke();
    }
    const pos=inside(cursor)?cursor:chosen();
    $('position').textContent=inside(pos)?'X '+pos.x+'   Y '+pos.y+'   Ground '+levels[indexOf(pos)]+
      (overObject?'   '+overObject.name+' · Z '+Math.round(overObject.z):''):'360 × 360 · 1,000 units per cell';
    $('scale').textContent=zoom.toFixed(1)+'×';
  }

  function shownModels(){
    return models.filter(m=>m.slot===undefined?$('models').checked:$('spawns').checked)
      .map(positionOf).filter(Boolean);
  }
  function locate(p){
    mid={x:clamp(p.x,lo,hi),y:clamp(p.y,lo,hi)};zoom=Math.max(zoom,3);draw();
  }
  function magnify(by,p=mid){
    const next=clamp(zoom*by,1,64);
    const ratio=zoom/next;
    mid=next===1?origin:{x:clamp(p.x+(mid.x-p.x)*ratio,lo,hi),y:clamp(p.y+(mid.y-p.y)*ratio,lo,hi)};
    zoom=next;draw();
  }
  function paintAt(p){
    if(!inside(p))return;
    const idx=indexOf(p),x=idx%M,y=Math.floor(idx/M),r=+$('radius').value;
    const tool=$('brush').value,from=history.at(-1).levels;
    const guard=$('protect').checked&&tool!=='restore';
    const strength=clamp(Math.round(+$('step').value),1,4000);
    for(let j=Math.max(0,y-r);j<=Math.min(M-1,y+r);j++){
      for(let i=Math.max(0,x-r);i<=Math.min(M-1,x+r);i++){
        const d=Math.hypot(i-x,j-y);if(d>r)continue;
        const k=j*M+i;
        if(guard&&land.protectedCells.has(k))continue;
        let z=from[k];
        if(tool==='restore')z=land.base[k];
        else if(tool==='level')z=Math.round(+$('height').value);
        else{
          const amount=Math.round(strength*(1-d/(r+1)));
          z=tool==='1'?Math.max(levels[k],z+amount):Math.min(levels[k],z-amount);
        }
        levels[k]=clamp(z,-12000,24000);
      }
    }
    changed=true;draw();
  }


  canvas.onpointerdown=e=>{
    if(busy||drag||e.button>1)return;
    e.preventDefault();canvas.focus({preventScroll:true});
    cursor=point(e);
    drag={id:e.pointerId,mode:'pan',start:cursor,prev:cursor};
    canvas.setPointerCapture(e.pointerId);
    if(e.button===1||e.shiftKey)return;
    if(mode==='explore'){
      const obj=closest(shownModels(),cursor,8);
      if(obj){
        selected=obj.index;
        inspect();draw();return;
      }
      selected=-1;inspect();
    }
    if((mode==='area'||mode==='explore')&&$('labels').checked){
      const target=closest(areas,cursor);
      if(target){
        area=target.id;
        if(mode==='area')drag.mode='move';
        update();
      }
    }else if(mode==='route'&&inside(cursor)){
      const target=closest(route,cursor);
      if(target){
        pin=route.indexOf(target);
        drag.mode='move';
      }else if(route.length<128){
        snapshot();
        pin=route.length;
        route.push({...cursor,name:'Point '+(pin+1)});
        drag.mode='move';drag.snapshot=true;
      }else say('A flight plan can have up to 128 points.',true);
      update();
    }else if(mode==='elevation'&&inside(cursor)){
      snapshot();drag.mode='brush';
      paintAt(cursor);
    }
  };
  canvas.onpointermove=e=>{
    if(busy||drag&&drag.id!==e.pointerId)return;
    cursor=point(e);
    if(drag?.mode==='pan'){
      mid={x:clamp(mid.x+drag.start.x-cursor.x,lo,hi),y:clamp(mid.y+drag.start.y-cursor.y,lo,hi)};
      cursor=point(e);
    }else if(drag?.mode==='brush'){
      const dx=cursor.x-drag.prev.x,dy=cursor.y-drag.prev.y;
      const n=Math.max(1,Math.min(720,Math.ceil(Math.hypot(dx,dy)/850)));
      for(let j=1;j<=n;j++)paintAt({x:drag.prev.x+dx*j/n,y:drag.prev.y+dy*j/n});
      drag.prev=cursor;
    }else if(drag?.mode==='move'&&inside(cursor)){
      if(!drag.snapshot){snapshot();drag.snapshot=true;}
      Object.assign(chosen(),cursor);
      $('x').value=cursor.x;$('y').value=cursor.y;
    }
    draw();
  };
  canvas.onlostpointercapture=e=>{
    if(!drag||e.pointerId!==drag.id)return;
    drag=null;update();
  };
  canvas.onpointerleave=()=>{cursor=null;draw();};
  canvas.onwheel=e=>{
    if(busy)return;
    e.preventDefault();magnify(e.deltaY<0?1.25:0.8,point(e));
  };
  canvas.onkeydown=e=>{
    if(busy||drag)return;
    const d=Math.round(hi/zoom*.3);
    switch(e.key){
      case 'ArrowLeft':mid={...mid,x:clamp(mid.x-d,lo,hi)};break;
      case 'ArrowRight':mid={...mid,x:clamp(mid.x+d,lo,hi)};break;
      case 'ArrowDown':mid={...mid,y:clamp(mid.y-d,lo,hi)};break;
      case 'ArrowUp':mid={...mid,y:clamp(mid.y+d,lo,hi)};break;
      case '=':case '+':magnify(1.5);break;
      case '-':magnify(1/1.5);break;
      case '0':zoom=1;mid=origin;break;
      default:return;
    }
    e.preventDefault();draw();
  };

  setOptions($('map'),maps.map(m=>[m.pack,m.world]));
  $('map').onchange=()=>open($('map').value);
  $('mission').onchange=()=>open(land.pack,$('mission').value);
  for(const b of tools)b.onclick=()=>selectTool(b.dataset.tool);
  for(const key of ['labels','grid','models','spawns','protect'])$(key).onchange=draw;
  $('object').onchange=()=>{
    selected=$('object').value===''?-1:+$('object').value;
    if(selected>=0)$(models[selected].slot===undefined?'models':'spawns').checked=true;
    inspect();draw();
  };
  $('locateModel').onclick=()=>{
    const m=models[selected];
    $(m.slot===undefined?'models':'spawns').checked=true;
    zoom=24;locate(positionOf(m));
  };
  $('viewModel').onclick=()=>api.toObject(models[selected].name);
  $('minus').onclick=()=>magnify(1/1.5);
  $('plus').onclick=()=>magnify(1.5);
  $('fit').onclick=()=>{zoom=1;mid=origin;draw();};
  $('radius').oninput=()=>{$('radiusText').value=$('radius').value;draw();};
  $('brush').onchange=()=>{
    const value=$('brush').value;
    $('heightField').hidden=value!=='level';
    $('stepField').hidden=!['1','-1'].includes(value);draw();
  };
  $('area').onchange=()=>{area=+$('area').value;update();};
  $('pin').onchange=()=>{pin=+$('pin').value;update();};
  $('focus').onclick=()=>locate(chosen());
  $('move').onclick=()=>{
    const x=$('x').valueAsNumber,y=$('y').valueAsNumber;
    if(!within(x,lo,hi)||!within(y,lo,hi))return say('Enter whole coordinates between −180000 and 180000.',true);
    snapshot();Object.assign(chosen(),{x,y});update();
  };
  $('name').onchange=()=>{
    const str=$('name').value.trim();
    if(!str){$('name').value=route[pin].name;return;}
    snapshot();route[pin].name=str;update();
  };
  $('remove').onclick=()=>{
    snapshot();route.splice(pin,1);pin=Math.max(0,Math.min(pin,route.length-1));update();
  };
  $('undo').onclick=()=>{
    if(!history.length||drag)return;
    ({areas,route,levels,area,pin}=history.pop());changed=true;update();
  };
  $('reset').onclick=()=>{snapshot();restore();update();say('Original terrain and areas restored. Undo brings the previous edits back.');};
  $('workshop').onclick=()=>api.toWorkshop(project());
  $('pak').onclick=async()=>{
    try{const p=project();saveFile(p.pack,await buildPak(api,p));}catch(e){report(e);}
  };
  $('iff').onclick=()=>{
    try{saveFile('MISN-'+mission.code+'.IFF',applyAreas(iff,project()));}catch(e){report(e);}
  };
  $('save').onclick=()=>{
    const p=project();
    saveFile((p.mission||'arena')+'.flight-deck-map.json',JSON.stringify(p,null,2)+'\n');
    say('Project saved with edits and notes only. Open the same CD edition to use it.');
  };
  $('load').onclick=()=>$('file').click();
  $('file').onchange=async()=>{
    const f=$('file').files[0];$('file').value='';
    if(!f)return;
    try{
      check(f.size<12*1024*1024,'Project file is too large.');
      const p=validateProject(api,JSON.parse(await f.text()));
      if(!disposed)await open(p.pack,p.mission,p);
    }catch(e){report(e);}
  };
  const incoming=api.openMap;
  api.openMap=null;
  const first=incoming&&validateProject(api,incoming);
  const previous=api.mapDesk||{};
  await open(first?.pack||previous.pack||'MAURITAN.PAK',first?.mission||previous.code,first);
  if(!first&&previous.pack===land?.pack&&previous.code===mission?.code){
    zoom=previous.zoom||1;mid=previous.mid||origin;
    if(previous.selected>=0&&models[previous.selected]){
      selected=previous.selected;
      $(models[selected].slot===undefined?'models':'spawns').checked=true;
      inspect();
    }
    draw();
  }
  const observer=new ResizeObserver(draw);
  observer.observe(canvas);
  return ()=>{
    disposed=true;observer.disconnect();cancelAnimationFrame(frame);
    api.mapDesk={pack:land.pack,code:mission?.code,zoom,mid,selected};
  };
}

