// Mission folders use the local CD for chart data and the current project
// for all text and audio. The chart represents the plan in every stage.
import {landscape,shadeChart,terrainHeight} from './maps.js';
import {catalogue,regions,triggerSource} from './compiler.js';

const modes={
  briefing:{label:'Mission briefing',title:'Flight orders'},
  success:{label:'Mission debrief',title:'Mission successful'},
  failure:{label:'Mission debrief',title:'Mission failed'},
  incomplete:{label:'Mission debrief',title:'Flight incomplete'}
};
const models=new Map(catalogue.map(model=>[model.model,model]));
const compass=n=>String(n).padStart(3,'0')+'°';
const length=m=>m<1000?Math.round(m)+' m':(m/1000).toFixed(1)+' km';
const group=n=>Math.round(n).toLocaleString('en-US');
const clock=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
const tone={friendly:'#8fd8ff',enemy:'#ff9178',zone:'#ffce67',player:'#86f5d8'};
const make=(tag,text,cls)=>{
  const el=document.createElement(tag);
  el.textContent=text;
  if(cls)el.className=cls;
  return el;
};
function fromPlayer(p,a){
  const x=a.x-p.x,y=a.y-p.y,dist=Math.hypot(x,y);
  return dist<1?'At start':compass((Math.round(Math.atan2(x,y)*180/Math.PI)+360)%360)+' · '+length(dist);
}

function manifest(d){
  const {actors,points,player}=d;
  const actorName=a=>{
    const others=actors.filter(v=>v.model===a.model);
    const name=models.get(a.model)?.name||a.model;
    return others.length>1?name+' #'+(others.indexOf(a)+1):name;
  };
  const units=[{obj:player,name:'Your F-16',team:'player',action:'Start'}];
  const add=(obj,action,name,team)=>units.push({obj,action,name,team});
  for(const p of points)add(p,'Enter',p.name,'zone');
  for(const goal of ['protect','destroy','none']){
    for(const a of actors.filter(v=>v.goal===goal)){
      add(a,goal==='protect'?'Protect':goal==='destroy'?'Destroy':'',actorName(a),a.team);
    }
  }
  for(const [i,unit] of units.entries()){
    unit.number=i;
    unit.range=fromPlayer(player,unit.obj);
    unit.source=units.find(v=>v.obj===triggerSource(d,unit.obj));
    unit.reserves=actors.filter(a=>triggerSource(d,a)===unit.obj);
    unit.call=d.radio?.some(r=>triggerSource(d,{arrival:r})===unit.obj);
    unit.fixed=models.get(unit.obj.model)?.kind==='building';
  }
  return units;
}

function defaultText(d,stage){
  switch(stage){
    case 'success':return 'The mission was completed successfully. Review the original plan and starting positions before your next sortie.';
    case 'failure':return 'Review your approach and the assigned objectives before trying again. The plan below shows the original positions.';
    case 'incomplete':return 'The flight ended without a confirmed result. Your original flight plan is shown below.';
    default:{
      const parts=[];
      if(d.points.length)parts.push(d.points.length===1?'Pass through the marked zone.':'Pass through all marked zones in any order.');
      if(d.actors.some(a=>a.goal==='destroy'))parts.push('Destroy every marked target.');
      if(d.actors.some(a=>a.goal==='protect'))parts.push('Keep the protected units alive until the mission ends.');
      if(d.actors.some(a=>a.arrival))parts.push('Check the reserve arrivals before committing to your approach.');
      return parts.join(' ')||'The mission designer has not assigned any objectives yet.';
    }
  }
}

// Decode only after the pilot requests playback. A fresh source is used
// for each play, while the AudioContext belongs only to this open dialog.
function narration(ui,pcm){
  if(!pcm)return ()=>{};
  const rate=11111;
  let raw;
  try{raw=atob(pcm);}catch{raw='';}
  if(!raw.length){
    ui.audioError.hidden=false;
    ui.audioError.textContent='The attached recording could not be read.';
    return ()=>{};
  }
  ui.audio.hidden=false;
  const duration=raw.length/rate,ctx=ui.wave.getContext('2d'),bars=[];
  for(let i=0;i<96;i++){
    const end=Math.floor((i+1)*raw.length/96);
    let level=0;
    for(let j=Math.floor(i*raw.length/96);j<end;j++)level=Math.max(level,Math.abs(raw.charCodeAt(j)-128));
    bars.push(Math.max(4,Math.round(level*.52)));
  }
  let audio,buffer,node,tick,start=0,dead=false;
  function paint(t){
    ctx.clearRect(0,0,576,72);
    for(const [i,v] of bars.entries()){
      ctx.fillStyle=i<bars.length*(t/duration)?'#83edd5':'#59849c';
      ctx.fillRect(i*6,36-v/2,4,v);
    }
    const total=Math.max(1,Math.ceil(duration));
    ui.time.textContent=clock(t>=duration?total:t)+' / '+clock(total);
  }
  function progress(){
    if(!dead&&node){
      paint(Math.min(duration,audio.currentTime-start));
      tick=requestAnimationFrame(progress);
    }
  }
  function stop(finished=false){
    cancelAnimationFrame(tick);
    if(node){
      node.onended=null;
      if(!finished)node.stop();
      node.disconnect();node=null;
    }
    ui.play.disabled=false;ui.play.textContent='Replay';
    ui.stop.disabled=true;paint(finished?duration:0);
  }
  ui.play.onclick=async()=>{
    ui.play.disabled=true;ui.audioError.hidden=true;
    try{
      audio??=new AudioContext();
      await audio.resume();
      if(dead)return;
      if(!buffer){
        buffer=audio.createBuffer(1,raw.length,rate);
        const data=buffer.getChannelData(0);
        for(let i=0;i<data.length;i++)data[i]=(raw.charCodeAt(i)-128)/128;
      }
      node=audio.createBufferSource();
      node.buffer=buffer;node.connect(audio.destination);
      node.onended=()=>stop(true);
      ui.stop.disabled=false;ui.play.textContent='Playing';
      start=audio.currentTime;node.start();progress();
    }catch{
      if(dead)return;
      stop();ui.audioError.hidden=false;
      ui.audioError.textContent='Playback unavailable. The written message is still available.';
    }
  };
  ui.stop.onclick=()=>stop();
  paint(0);
  return ()=>{
    dead=true;stop();
    if(audio&&audio.state!=='closed')audio.close().catch(()=>{});
  };
}

const frame=`
<header class="bv-top">
  <svg width="59" height="54" viewBox="0 0 66 60" aria-hidden="true">
    <g fill="currentColor">
      <path d="M33 4 38 17 58 32 58 36 37 30 36 42 44 49 44 53 33 50 22 53 22 49 30 42 29 30 8 36 8 32 28 17Z"/>
      <path opacity=".46" d="M1 12H24L19 17H6ZM8 20H16L12 24ZM42 12H65L60 17H47ZM50 20H58L54 24Z"/>
    </g>
  </svg>
  <div class="bv-title"><div class="bv-mono" data-brief="kicker"></div>
    <h2 data-brief="title"></h2></div>
  <button type="button" data-brief="close" autofocus>Close</button>
</header>
<div class="bv-scroll">
  <section class="bv-message">
    <h3 data-brief="heading"></h3>
    <div class="bv-reason" data-brief="reason" hidden></div>
    <p data-brief="story"></p>
    <div class="bv-audio" data-brief="audio" role="group" aria-label="Voice recording" hidden>
      <button data-brief="play" type="button">Play voice</button>
      <button data-brief="stop" type="button" disabled>Stop</button>
      <canvas width="576" height="72" data-brief="wave" aria-hidden="true"></canvas>
      <span data-brief="time" class="bv-mono"></span>
    </div>
    <small data-brief="audioError" role="status" hidden></small>
  </section>
  <section class="bv-left">
    <div class="bv-mapbar">
      <h3 data-brief="chartTitle">Mission map</h3>
      <div class="bv-switch" role="group" aria-label="Chart view">
        <button data-brief="overview" type="button">Mission</button>
        <button data-brief="region" type="button">Region</button>
        <button data-brief="detail" type="button">Detail</button>
      </div>
    </div>
    <div class="bv-map">
      <canvas data-brief="map" aria-label="Planned positions. Choose a marker or an item in the mission list for details."></canvas>
      <span class="bv-compass" aria-hidden="true">▲<br>N</span>
      <span class="bv-rule"><i data-brief="scale"></i><span data-brief="metres"></span></span>
      <span data-brief="mapStatus">Reading terrain…</span>
    </div>
    <div class="bv-key">
      <span>▲ Player</span><span>▲ Friendly</span><span>▲ Enemy</span>
      <span>■ Building</span><span>◎ Zone</span><span data-brief="resKey">△ Reserve</span>
    </div>
    <div class="bv-info" aria-live="polite" data-brief="info"></div>
    <div class="bv-start" data-brief="start"></div>
    <div class="bv-stores"><span class="bv-mono">F-16 loadout</span> 2 AIM-9J · 4 AGM-65D · 4 Mk 82 · 20 mm gun</div>
  </section>
  <section class="bv-list">
    <div class="bv-subhead"><h3 data-brief="ordersTitle"></h3><small>From start</small></div>
    <div class="bv-rows" data-brief="orders"></div>
    <div class="bv-extra" data-brief="extra">
      <div class="bv-mono">Other units</div>
      <div class="bv-rows" data-brief="roster"></div>
    </div>
    <div class="bv-extra" data-brief="triggers">
      <div class="bv-mono">Reinforcements & radio</div>
      <div data-brief="events"></div>
    </div>
  </section>
</div>
<footer class="bv-actions">
  <span data-brief="note"></span>
  <button data-brief="save" type="button" hidden>Save campaign</button>
  <button data-brief="edit" type="button">Edit message</button>
  <button data-brief="launch" type="button" class="primary">Test flight</button>
</footer>`;


function chart(ui,items,select){
  const canvas=ui.map,ctx=canvas.getContext('2d');
  const tile=document.createElement('canvas');tile.width=tile.height=360;
  const painter=tile.getContext('2d');
  const modes=['overview','region','detail'];
  const player=items[0];
  let terrain,focus=player,view='overview',raf,dead=false,targets=[];
  function request(){
    if(!raf&&!dead)raf=requestAnimationFrame(draw);
  }
  function draw(){
    raf=null;
    const w=canvas.clientWidth,h=canvas.clientHeight;
    if(!w||!h||dead)return;
    const dpr=Math.min(2,devicePixelRatio||1);
    canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
    ctx.setTransform(dpr,0,0,dpr,0,0);
    const xs=[],ys=[];
    for(const {obj:a} of items){
      const r=a.radius||0;xs.push(a.x-r,a.x+r);ys.push(a.y-r,a.y+r);
    }
    const left=Math.min(...xs),right=Math.max(...xs),top=Math.max(...ys),bottom=Math.min(...ys);
    const full=Math.min(w,h)/360000;
    let centre={x:(left+right)/2,y:(bottom+top)/2};
    let s=Math.min((w-76)/Math.max(right-left,8000),(h-85)/Math.max(top-bottom,8000));
    if(view==='region'){s=full;centre={x:0,y:0};}
    if(view==='detail'){
      centre=focus.obj;s=Math.max(s*1.65,Math.min(w,h)/8000);
    }
    const px=x=>w/2+(x-centre.x)*s,py=y=>h/2-(y-centre.y)*s;
    if(terrain){
      ctx.imageSmoothingEnabled=true;
      ctx.drawImage(tile,px(-180500),py(180500),360000*s,360000*s);
      ctx.fillStyle='#051b2c39';ctx.fillRect(0,0,w,h);
      ctx.beginPath();
      for(const strip of terrain.runways)for(const [a,b,c] of strip.triangles){
        ctx.moveTo(px(a.x),py(a.y));ctx.lineTo(px(b.x),py(b.y));ctx.lineTo(px(c.x),py(c.y));ctx.closePath();
      }
      ctx.strokeStyle='#dffbff99';ctx.lineWidth=1.3;ctx.stroke();
    }
    const step=[100,50,20,10,5,2,1,.5,.25,.1].find(n=>1000*s*n<=Math.max(60,w*.16))||.1;
    ui.scale.style.width=1000*step*s+'px';ui.metres.textContent=length(1000*step);
    ctx.strokeStyle='#1026334f';ctx.lineWidth=1;ctx.beginPath();
    for(let x=Math.ceil((centre.x-w/2/s)/1000/step)*1000*step;x<centre.x+w/2/s;x+=1000*step){
      ctx.moveTo(px(x),0);ctx.lineTo(px(x),h);
    }
    for(let y=Math.ceil((centre.y-h/2/s)/1000/step)*1000*step;y<centre.y+h/2/s;y+=1000*step){
      ctx.moveTo(0,py(y));ctx.lineTo(w,py(y));
    }
    ctx.stroke();

    const marks=items.map(unit=>({unit,x:px(unit.obj.x),y:py(unit.obj.y)}));
    if(focus!==player){
      ctx.strokeStyle='#fff2bef0';ctx.setLineDash([5,5]);ctx.lineWidth=1.3;ctx.beginPath();
      ctx.moveTo(marks[0].x,marks[0].y);ctx.lineTo(px(focus.obj.x),py(focus.obj.y));ctx.stroke();
      ctx.setLineDash([]);
    }
    for(const {unit,x,y} of marks){
      if(unit.team!=='zone')continue;
      ctx.beginPath();ctx.arc(x,y,unit.obj.radius*s,0,Math.PI*2);
      ctx.fillStyle='#ffc9552d';ctx.strokeStyle='#ffd570';ctx.lineWidth=1.8;ctx.fill();ctx.stroke();
    }
    const visible=marks.filter(m=>m.x>-10&&m.y>-10&&m.x<w+10&&m.y<h+10);
    const sorted=visible.sort((a,b)=>Number(b.unit===focus)-Number(a.unit===focus));
    const taken=[{x:w-42,y:3,w:42,h:54},{x:w-1000*step*s-88,y:h-39,w:1000*step*s+88,h:40}];
    targets=[];
    ctx.font='600 13px Barlow, "Segoe UI", sans-serif';
    for(const {unit,x,y} of sorted){
      const label=(unit.number?unit.number+'  ':'')+unit.name;
      const col=tone[unit.team],key=unit===focus;
      const dw=Math.ceil(ctx.measureText(label).width)+12;
      const candidates=[[17,-10],[-dw-17,-10],[-dw/2,18],[-dw/2,-38],[17,16],[-dw-17,16],[17,-37],[-dw-17,-37]];
      for(const [dx,dy] of candidates){
        const a=Math.round(x+dx),b=Math.round(y+dy);
        if(a<1||b<1||a+dw>=w||b+20>=h)continue;
        if(taken.some(t=>a<t.x+t.w+2&&a+dw>t.x-2&&b<t.y+t.h+2&&b+20>t.y-2))continue;
        if(visible.some(m=>m.unit!==unit&&m.x>a-12&&m.x<a+dw+12&&m.y>b-11&&m.y<b+31))continue;
        ctx.fillStyle=key?'#eefbff':'#061624ef';ctx.fillRect(a,b,dw,20);
        ctx.fillStyle=key?'#081b2b':col;ctx.fillText(label,a+6,b+14);
        const r={x:a,y:b,w:dw,h:20,unit};taken.push(r);targets.push(r);
        break;
      }
    }
    for(const {unit,x,y} of sorted.reverse()){
      const col=tone[unit.team],active=unit===focus;
      ctx.save();ctx.translate(x,y);
      if(active){
        ctx.beginPath();ctx.arc(0,0,14,0,Math.PI*2);
        ctx.strokeStyle='#132739';ctx.lineWidth=4;ctx.stroke();
        ctx.strokeStyle='#fff7c7';ctx.lineWidth=2;ctx.stroke();
      }
      ctx.beginPath();
      if(unit.team==='zone')ctx.arc(0,0,5,0,Math.PI*2);
      else if(unit.fixed)ctx.rect(-6,-6,12,12);
      else{
        ctx.rotate(unit.obj.heading*Math.PI/180);
        ctx.moveTo(0,-11);ctx.lineTo(8,8);ctx.lineTo(0,5);ctx.lineTo(-8,8);ctx.closePath();
      }
      ctx.strokeStyle='#071623';ctx.lineJoin='round';ctx.lineWidth=unit.source?5:2.5;ctx.stroke();
      ctx.fillStyle=unit.source?'#091b27':col;ctx.fill();
      if(unit.source){ctx.strokeStyle=col;ctx.lineWidth=2;ctx.stroke();}
      ctx.restore();
      targets.unshift({x:x-12,y:y-12,w:24,h:24,unit});
    }
  }
  function target(e){
    const x=e.offsetX,y=e.offsetY;
    return targets.find(t=>x>=t.x&&x<t.x+t.w&&y>=t.y&&y<t.y+t.h)?.unit;
  }
  canvas.onclick=e=>{const unit=target(e);if(unit)select(unit);};
  canvas.onpointermove=e=>{canvas.style.cursor=target(e)?'pointer':'default';};
  function mode(next){
    view=next;
    for(const key of modes)ui[key].setAttribute('aria-pressed',String(key===view));
    request();
  }
  for(const key of modes)ui[key].onclick=()=>mode(key);
  mode(view);
  const size=new ResizeObserver(request);size.observe(canvas);
  return {
    focus(unit){focus=unit;request();},
    show(data){
      if(dead)return;
      terrain=data;
      if(data){
        const img=painter.createImageData(360,360);
        shadeChart(data,img);painter.putImageData(img,0,0);
        ui.mapStatus.hidden=true;
      }else ui.mapStatus.textContent='Terrain unavailable · plan only';
      request();
    },
    dispose(){dead=true;size.disconnect();cancelAnimationFrame(raf);}
  };
}


export async function showBriefing(host,api,design,stage,options={}){
  if(!Object.hasOwn(modes,stage))throw Error('Unknown mission stage.');
  const modal=document.createElement('dialog');
  modal.className='fd-brief';modal.dataset.stage=stage;modal.innerHTML=frame;
  const ui=Object.fromEntries(Array.from(modal.querySelectorAll('[data-brief]'),n=>[n.dataset.brief,n]));
  const side=make('div','','bv-right');
  modal.querySelector('.bv-scroll').append(side);
  side.append(modal.querySelector('.bv-message'),modal.querySelector('.bv-list'));
  const briefing=stage==='briefing',wording=modes[stage];
  const region=regions.find(r=>r.pack===design.pack)?.name||design.pack;
  const recorded=design.presentation?.[stage]||{};
  const items=manifest(design);
  ui.title.textContent=design.title||'Untitled mission';
  ui.kicker.textContent=wording.label+'   /   '+region;
  modal.setAttribute('aria-label',wording.label+' · '+ui.title.textContent);
  ui.heading.textContent=wording.title;
  ui.reason.hidden=!options.reason;
  ui.reason.textContent=options.reason||'';
  ui.story.textContent=recorded.text?.trim()||defaultText(design,stage);
  ui.ordersTitle.textContent=briefing?'Objectives':'Assigned objectives';
  ui.chartTitle.textContent=briefing?'Mission map':'Planned positions';
  ui.note.textContent=briefing?'Bearings and distances are measured from your starting position.'
    :'The map shows the mission plan. Individual kills and flight paths are not recorded here.';
  ui.launch.hidden=typeof options.onLaunch!=='function';
  if(options.note)ui.note.textContent=options.note;
  if(options.launchLabel)ui.launch.textContent=options.launchLabel;
  if(options.onSave){ui.save.hidden=false;ui.save.onclick=()=>options.onSave()}
  ui.edit.hidden=typeof options.onEdit!=='function';
  ui.resKey.hidden=!items.some(v=>v.source);
  host.append(modal);
  modal.showModal();
  const destroyAudio=narration(ui,recorded.pcm);
  const buttons=new Map();
  const map=chart(ui,items,focus);
  let closed=false;
  function focus(unit){
    map.focus(unit);
    for(const [key,btn] of buttons)btn.setAttribute('aria-pressed',String(key===unit));
    const a=unit.obj;
    const info=[];
    if(unit===items[0])info.push('Start','X '+group(a.x)+' m','Y '+group(a.y)+' m');
    else{
      info.push(unit.range);
      if(unit.team==='zone')info.push(length(a.radius)+' radius');
      else if(!unit.fixed)info.push(group(a.z)+' m ASL',compass(a.heading),a.speed+' m/s');
      else info.push('Ground installation');
      if(unit.source)info.push('Reserve');
    }
    ui.info.replaceChildren(make('strong',unit.name),make('span',info.join('  ·  ')));
  }
  function locate(unit){
    focus(unit);
    const frame=modal.querySelector('.bv-scroll'),panel=modal.querySelector('.bv-left');
    const rect=ui.map.getBoundingClientRect(),viewport=frame.getBoundingClientRect();
    if(rect.top<viewport.top||rect.bottom>viewport.bottom)
      frame.scrollTop+=panel.getBoundingClientRect().top-viewport.top-8;
  }
  for(const unit of items.slice(1)){
    const b=make('button','','bv-row');
    b.type='button';
    b.style.setProperty('--unit',tone[unit.team]);
    const n=make('span',unit.number,'bv-num');
    const text=make('span','','bv-entry');
    const flags=[];
    if(unit.team!=='zone')flags.push(unit.team==='enemy'?'Enemy':'Friendly');
    if(unit.source)flags.push(unit.source.team==='zone'?'Reserve on entering '+unit.source.name:'Reserve after '+unit.source.name+' falls');
    else if(unit.team==='zone')flags.push(length(unit.obj.radius)+' radius');
    else if(unit.action)flags.push('At start');
    text.append(make('strong',[unit.action,unit.name].filter(Boolean).join(' ')),make('small',flags.join(' · ')));
    b.append(n,text,make('span',unit.range,'bv-range'));
    b.onclick=()=>locate(unit);
    buttons.set(unit,b);
    (unit.action?ui.orders:ui.roster).append(b);
  }
  ui.extra.hidden=!ui.roster.children.length;
  if(!ui.orders.children.length)ui.orders.textContent='No objectives assigned.';
  for(const unit of items){
    if(!unit.reserves.length&&!unit.call)continue;
    const trigger=unit.team==='zone'?'Enter '+unit.name:'Destroy '+unit.name;
    const arrivals=items.filter(m=>m.source===unit).map(m=>m.name);
    const notes=[];
    if(arrivals.length)notes.push('Reserves · '+arrivals.join(', '));
    if(unit.call)notes.push('Radio call');
    const line=make('button','','bv-event');
    line.type='button';
    line.append(make('strong',trigger),make('span',notes.join('   /   ')));
    line.onclick=()=>locate(unit);
    ui.events.append(line);
  }
  ui.triggers.hidden=!ui.events.children.length;
  const p=design.player;
  function stats(land){
    const entries=[['Heading',compass(p.heading)],['Altitude',group(p.z)+' m'],['Speed',p.speed+' m/s']];
    if(land)entries.push(['Clearance',group(p.z-terrainHeight(land,p.x,p.y))+' m']);
    ui.start.replaceChildren(...entries.map(([key,val])=>{
      const col=make('div','');
      col.append(make('span',key),make('strong',val));
      return col;
    }));
  }
  stats();focus(items[0]);
  landscape(api,design.pack).then(data=>{
    if(closed)return;
    map.show(data);stats(data);
  }).catch(()=>map.show(null));
  function finish(action){
    if(closed)return;
    closed=true;
    destroyAudio();map.dispose();
    if(modal.open)modal.close();
    modal.remove();
    if(action==='edit')options.onEdit?.(stage);
    else if(action==='launch')options.onLaunch?.();
    else if(action==='close')options.onClose?.();
  }
  for(const key of ['edit','launch','close'])ui[key].onclick=()=>finish(key);
  modal.oncancel=e=>{e.preventDefault();finish('close');};
  modal.onclose=()=>finish('close');
  return ()=>finish();
}

