// A blank, local mission designer. The project contains design choices only.
// The compiler creates native files from the user's copy at export time.
import {landscape,shadeChart,terrainHeight} from './maps.js';
import {radioPanel} from './radio.js';
import {showBriefing} from './brief-view.js';
import {regions,catalogue,validateDesign,compileDesign,exampleDesign,blankDesign,triggerSource,dependsOn} from './compiler.js';

const limit=175000;
const bounded=(v,low,high)=>Math.max(low,Math.min(high,v));
const field=v=>bounded(Math.round(v),-limit,limit);
const allowed=p=>Math.abs(p.x)<=limit&&Math.abs(p.y)<=limit;
const models=new Map(catalogue.map(m=>[m.model,m]));
const building=a=>models.get(a?.model)?.kind==='building';
const bearing=(a,b)=>(Math.round(Math.atan2(b.x-a.x,b.y-a.y)*180/Math.PI)+360)%360;
const pad=n=>String(n).padStart(3,'0')+'°';
const range=(a,b)=>(Math.hypot(a.x-b.x,a.y-b.y)/1000).toFixed(1)+' km';
const colours={enemy:'#ff957e',friendly:'#a3dcff',player:'#72f5d5',point:'#ffd15f'};
const actions=[
  ['select','Select & move'],['enemy','+ Enemy aircraft'],['friendly','+ Friendly aircraft'],
  ['building','+ Building'],['point','+ Fly-through']
];
function download(filename,bytes){
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([bytes],{type:filename.endsWith('.json')?'application/json':'application/octet-stream'}));
  a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}

const layout=`<section class="fd-design">
  <div class="panel design-top">
    <label class="design-title"><span class="eyebrow">Mission title</span>
      <input data-key="title" maxlength="40" aria-label="Mission title" spellcheck="false"></label>
    <label class="design-region"><span class="eyebrow">Region</span>
      <select data-key="theatre" aria-label="Region"></select></label>
    <div class="toolbar">
      <button data-key="new">New blank</button>
      <span class="design-samples"><button data-key="example" title="Load the original example">Silent Relay</button><button data-key="wave" title="Load the example with two MiG-29 reinforcements">Silent Relay II</button></span>
      <button data-key="import">Import JSON</button><input data-key="file" type="file" accept=".json,application/json" hidden>
      <button data-key="radio" class="radio-open" title="Record, import or preview Strike Base radio calls">Radio calls</button>
      <button data-key="narrate" title="Write and record the briefing and both debriefs">Briefing room</button>
      <button data-key="save">Save JSON</button>
      <button data-key="campaign" title="Combine missions and choose a different flight for each outcome">Campaigns →</button>
      <button data-key="report" hidden>Last debrief</button>
      <button data-key="fly" class="primary" title="Review the mission map and orders before flying">Brief &amp; fly ↗</button>
    </div>
    <div role="status" data-key="status"></div>
    <details class="design-tutor"><summary>First mission? Start here</summary>
      <ol><li>Pick a <b>region</b> first. Drag your F-16 to its starting position.</li>
      <li>Choose <b>+ Building</b>, pick a model and click the map. Set Side to Enemy and Objective to <b>Destroy</b>.</li>
      <li>Add an enemy aircraft. Set <b>Arrival</b> to the building’s destruction if you want a second wave.</li>
      <li>Check the orders, open <b>Briefing room</b> and write the brief. <b>Save JSON</b> keeps the mission and your recordings.</li></ol>
      <p>Try Silent Relay II for a working example. Use Campaigns to link your missions. Save before leaving this tab.</p>
    </details>
  </div>
  <div class="design-layout">
    <div class="stage">
      <div class="panel design-board">
        <div class="toolbar design-tools" role="group" aria-label="Placement tools">
          ${actions.map(([key,name])=>'<button data-mode="'+key+'">'+name+'</button>').join('')}
        </div>
        <div class="design-instruction">
          <label data-key="modelWrap" hidden>Place <select data-key="placeModel"></select></label>
          <span data-key="hint"></span>
        </div>
        <div class="design-chart">
          <canvas tabindex="0" aria-label="Mission map. Click to place or drag markers. Arrow keys pan. Plus and minus zoom. Escape cancels placement."></canvas>
          <div class="design-legend"><span class="design-mint">▲ You</span>
            <span class="design-blue">▲ Friendly</span><span class="design-red">▲ Enemy</span>
            <span class="design-gold">◎ Objective</span><span data-key="reserveLegend" hidden>△ Reinforcement</span></div>
          <span class="design-north">▲<br>N</span>
          <div class="design-scale"><span data-key="bar"></span><span data-key="distance"></span></div>
        </div>
        <div class="design-strip">
          <div><span class="eyebrow" data-key="region">Mauritania</span>
            <span class="design-position" data-key="position"></span></div>
          <div class="toolbar">
            <button aria-label="Zoom out" data-key="minus">−</button>
            <button data-key="fit" title="Show the whole region">Map</button>
            <button data-key="all" title="Zoom to this mission">Mission</button>
            <button aria-label="Zoom in" data-key="plus">+</button>
            <button data-key="undo">Undo</button><button data-key="redo">Redo</button>
          </div>
        </div>
      </div>
      <div class="panel design-objectives">
        <div class="design-heading"><h3>Flight orders</h3><small data-key="goalCount"></small></div>
        <div class="design-orders" data-key="orders"></div>
        <div class="design-waves" data-key="waves" hidden></div>
        <div class="radio-list" data-key="calls" hidden></div>
        <p>Fly through every marked zone in any order and destroy every marked target. The mission ends five seconds after you complete the objectives or lose a protected unit.</p>
        <details class="design-rules"><summary>Who engages whom?</summary>
          <p>The first enemy fighter on the map attacks the first protected aircraft present at the start. If all fighters arrive later, the first enemy fighter in the list gets that assignment. Other hostile fighters engage you. Friendly fighters target the first enemy aircraft present at the start. C-130 transports are unarmed.</p>
          <p>Select an aircraft and set Arrival to a marked target or a zone. Aircraft with the same trigger arrive together. Mark an incoming enemy for destruction if the mission should wait for its defeat. Leaving all arrivals optional can end the flight five seconds after they appear.</p>
        </details>
        <div class="design-load"><span class="eyebrow">F-16 loadout</span> 2 AIM-9J Sidewinders · 4 AGM-65D Mavericks · 4 Mk 82 bombs · Gun</div>
      </div>
    </div>
    <aside class="stage">
      <div class="panel design-editor">
        <div class="design-heading"><div class="eyebrow" data-key="slot"></div>
          <button data-key="centre" title="Centre the map on this item">Locate</button></div>
        <h2 data-key="name"></h2>
        <label data-key="typeRow">Model<select data-key="model"></select></label>
        <div class="design-row" data-key="roleRow">
          <label>Side<select data-key="team"><option value="enemy">Enemy</option><option value="friendly">Friendly</option></select></label>
          <label>Objective<select data-key="goal"></select></label>
        </div>
        <label data-key="arrivalRow" class="design-arrival">Arrival<select data-key="arrival"></select><small data-key="arrivalNote"></small></label>
        <label data-key="pointRow">Zone name<input maxlength="24" data-key="pointName"></label>
        <label data-key="radiusRow">Radius (m)<input data-key="radius" type="number" min="250" max="30000"></label>
        <div class="design-row">
          <label>East · X (m)<input type="number" data-key="x" min="-175000" max="175000"></label>
          <label>North · Y (m)<input type="number" data-key="y" min="-175000" max="175000"></label>
        </div>
        <div class="design-row" data-key="courseRow">
          <label>Heading (°)<input type="number" data-key="heading" min="0" max="359"></label>
          <label data-key="speedRow">Speed (m/s)<input type="number" data-key="speed" min="100" max="450"></label>
        </div>
        <label data-key="zRow">Altitude above sea level (m)<input data-key="z" type="number" min="0" max="12000"></label>
        <small data-key="height"></small>
        <div class="toolbar">
          <button data-key="aim" title="Point the aircraft or turn the building towards a spot on the map">Set heading on map</button>
          <button data-key="view">View model ↗</button><button data-key="remove">Remove</button>
        </div>
      </div>
      <div class="panel design-list">
        <div class="design-heading"><h3>On the map</h3><small data-key="counts"></small></div>
        <div class="listing" data-key="roster"></div>
        <div class="design-row" data-key="sortRow">
          <button data-key="earlier" title="Move the selected unit earlier in the engagement order">↑ Move up</button>
          <button data-key="later" title="Move the selected unit later in the engagement order">↓ Move down</button>
        </div>
      </div>
    </aside>
  </div>
  <div class="panel design-footer">
    <details><summary>How to fly and export</summary>
      <p>Choose a placement tool, then click the map. Select a marker to move it or change its objective. Place at least one target or fly-through zone. Aircraft must start at least 200 m above the ground.</p>
      <p>To place a unit with a keyboard, choose a tool and focus the map. Pan with the arrows, zoom with + or − and press Enter to place it at the centre. Esc cancels.</p>
      <p data-key="launchHelp"></p>
      <p>For linked missions, choose Campaigns. Use Add from designer or select a mission and choose Replace from designer. Flying from this tab only tests a single mission.</p>
      <p>Open Briefing room to write or record a briefing and two debriefs. Apply &amp; preview shows the planned positions on your terrain map. Select a unit for its bearing and distance. Save JSON keeps all your voice recordings with the project. Anyone you share it with can hear them.</p>
      <p>The IFF exports contain game data and script references only. Flight Deck builds the radio speech bank and captions for Windows test flights. The longer narration plays in Studio.</p>
      <div class="toolbar"><button data-key="mission">Export mission IFF</button><button data-key="inventory">Export inventory IFF</button></div>
    </details>
  </div>
</section>`;

export async function mount(root,api){
  root.innerHTML=layout;
  const ui=Object.fromEntries(Array.from(root.querySelectorAll('[data-key]'),el=>[el.dataset.key,el]));
  const canvas=root.querySelector('canvas'),ctx=canvas.getContext('2d');
  const tools=[...root.querySelectorAll('[data-mode]')];
  let draft=api.designerDraft||blankDesign();
  let selected=draft.player,tool='select',busy=false,disposed=false;
  const box=root.querySelector('.fd-design');
  box.inert=true;
  const cache=new Map();
  let land=await landscape(api,draft.pack);
  cache.set(draft.pack,land);
  const tile=document.createElement('canvas');tile.width=tile.height=360;
  const map=tile.getContext('2d'),pixels=map.createImageData(360,360);
  function chooseTerrain(pack){
    land=cache.get(pack);
    shadeChart(land,pixels);map.putImageData(pixels,0,0);
    ui.region.textContent=regions.find(r=>r.pack===pack)?.name||pack;
    ui.theatre.value=pack;
  }
  ui.theatre.replaceChildren(...regions.map(r=>new Option(r.name,r.pack)));
  chooseTerrain(draft.pack);
  box.inert=false;
  const memory={enemy:'MIG21',friendly:'MIG21',building:'HANGAR3'};
  const canFly=!!api.info?.canFly;
  if(!canFly)ui.fly.textContent='View briefing';
  ui.launchHelp.textContent=canFly
    ?'Choose Brief & fly, review the map, then select Test flight and confirm in Flight Deck. Leave this tab open. When your test ends, return here for the debrief.'
    :'This copy supports design and export. Save a JSON file, then open it in the Windows preview for a test flight.';
  let centre={x:0,y:0},zoom=1,scale=1,width=0,height=0,cursor,drag,frame;
  const undo=[],redo=[];
  const entities=()=>[draft.player,...draft.actors,...draft.points];
  const isPoint=a=>draft.points.includes(a);
  const role=a=>a===draft.player?'player':isPoint(a)?'point':a.team;
  function title(a){
    if(a===draft.player)return 'Your F-16';
    if(isPoint(a))return a.name;
    const name=models.get(a.model)?.name||a.model;
    const group=draft.actors.filter(b=>b.model===a.model);
    return group.length>1?name+' '+(group.indexOf(a)+1):name;
  }
  const directive=a=>isPoint(a)?'Fly through':a.goal==='destroy'?'Destroy':a.goal==='protect'?'Protect':'';
  const triggerText=a=>isPoint(a)?'Enter '+title(a):'Destroy '+title(a);
  const arrivalsFor=source=>draft.actors.filter(a=>triggerSource(draft,a)===source);
  const callSource=call=>triggerSource(draft,{arrival:call});
  function detach(source){
    const affected=arrivalsFor(source);
    const call=draft.radio?.find(c=>callSource(c)===source);
    if(!affected.length&&!call)return true;
    if(!confirm('Changing this trigger will '+[affected.length?'move '+affected.map(title).join(', ')+' to mission start':'',call?'remove its radio call':''].filter(Boolean).join(' and ')+'. Continue?'))return false;
    for(const a of affected)delete a.arrival;
    if(call)draft.radio.splice(draft.radio.indexOf(call),1);
    return true;
  }
  function changeRoster(fn){
    const links=draft.actors.filter(a=>a.arrival).map(a=>[a,triggerSource(draft,a)]);
    const calls=(draft.radio||[]).map(c=>[c,callSource(c)]);
    fn();
    for(const [c,s] of calls)c.index=(c.event==='enter'?draft.points:draft.actors).indexOf(s);
    for(const [a,source] of links)
      a.arrival.index=(a.arrival.event==='enter'?draft.points:draft.actors).indexOf(source);
  }
  const elevation=p=>terrainHeight(land,p.x,p.y);
  const position=a=>({x:a.x,y:a.y});
  const watch=(message,error=false)=>{
    ui.status.textContent=message;
    ui.status.classList.toggle('design-warning',error);
  };
  const snapshot=()=>({design:structuredClone(draft),index:entities().indexOf(selected)});
  function push(before){
    if(JSON.stringify(before.design)===JSON.stringify(draft))return;
    undo.push(before);redo.length=0;if(undo.length>40)undo.shift();
  }
  function revise(fn){
    if(busy)return;
    const before=snapshot();fn();
    if(!draft.radio?.length)delete draft.radio;
    if(!Object.keys(draft.presentation||{}).length)delete draft.presentation;
    draft.version=draft.presentation?4:draft.radio?3:draft.actors.some(a=>a.arrival)?2:1;
    push(before);sync();
  }
  function restore(from,to){
    if(!from.length||drag||busy)return;
    to.push(snapshot());
    const state=from.pop();draft=state.design;
    selected=entities()[state.index]||draft.player;
    if(draft.pack!==land.pack){chooseTerrain(draft.pack);fit();}
    else if(!visible(selected))locate(selected);
    arm('select');sync();
  }
  function valid(){
    try{
      validateDesign(draft);
      for(const a of [draft.player,...draft.actors]){
        if(!building(a)&&a.z<elevation(a)+200)throw Error(title(a)+' needs 200 m of clearance. Raise its altitude or move it to lower ground.');
      }
      watch(api.pendingTest?'Test flight pending. Leave this tab open for the debrief.':canFly?'Review the briefing and confirm your test flight in Flight Deck.':'Ready to preview and export this mission.');
      return true;
    }catch(e){
      const blank=!draft.points.length&&!draft.actors.length&&draft.title===blankDesign().title;
      watch(blank?'Drag your F-16 to move the start. Place a target or fly-through zone to unlock Save and the briefing.':e.message,!blank);
      return false;
    }
  }
  function buttons(){
    const ok=valid();
    for(const b of [ui.fly,ui.mission,ui.inventory,ui.save])b.disabled=busy||!ok;
    if(api.pendingTest)ui.fly.disabled=true;
    for(const b of [ui.fly,ui.save]){
      if(!b.dataset.help)b.dataset.help=b.title||'Download this mission as JSON, including all voice recordings.';
      b.title=b.disabled?ui.status.textContent:b.dataset.help;
      b.setAttribute('aria-description',b.title);
    }
    ui.undo.disabled=busy||!undo.length;ui.redo.disabled=busy||!redo.length;
  }
  function options(select,choices,value){
    select.replaceChildren(...choices.map(([key,label])=>new Option(label,key)));
    if(choices.some(([key])=>key===value))select.value=value;
  }
  const choices=kind=>catalogue.filter(o=>o.kind===kind).map(o=>[o.model,o.name]);
  function arm(next){
    tool=next;cursor=null;
    const add=tool!=='select',model=add&&tool!=='point'&&tool!=='heading';
    for(const b of tools)b.setAttribute('aria-pressed',String(tool===b.dataset.mode));
    ui.modelWrap.hidden=!model;
    if(model)options(ui.placeModel,choices(tool==='building'?'building':'aircraft'),memory[tool]);
    ui.aim.setAttribute('aria-pressed',String(tool==='heading'));
    ui.hint.textContent=tool==='heading'?'Click a location to face that way. Esc cancels.':add?(model?'Click the map to place it.':'Click the map to add a required fly-through zone.')+' Esc cancels.'
      :'Drag a marker to move it. Drag empty ground to pan. Scroll to zoom.';
    canvas.style.cursor=add?'crosshair':'grab';draw();
  }


  function selection(){
    const a=selected,player=a===draft.player,point=isPoint(a),fixed=building(a),actor=!player&&!point;
    const idx=point?draft.points.indexOf(a):draft.actors.indexOf(a);
    ui.slot.textContent=player?'Player start':point?'Zone '+(idx+1):'Unit '+(idx+1)+' · '+a.team;
    ui.name.textContent=title(a);
    ui.roleRow.hidden=ui.typeRow.hidden=!actor;
    ui.arrivalRow.hidden=!actor||fixed;
    ui.pointRow.hidden=ui.radiusRow.hidden=!point;
    ui.courseRow.hidden=point;
    ui.speedRow.hidden=ui.zRow.hidden=point||fixed;
    ui.remove.hidden=player;
    ui.sortRow.hidden=!actor||draft.actors.length<2;
    ui.earlier.disabled=idx<=0;
    ui.later.disabled=idx>=draft.actors.length-1;
    ui.view.hidden=point||!api.toObject;
    ui.aim.hidden=point;
    if(actor){
      options(ui.model,choices(fixed?'building':'aircraft'),a.model);
      ui.team.value=a.team;
      const goals=a.team==='enemy'?[['destroy','Destroy']]:[['protect','Protect']];
      if(a.goal!=='none'&&a.goal!==goals[0][0])goals.push([a.goal,directive(a)]);
      options(ui.goal,[...goals,['none','None']],a.goal);
      if(!fixed){
        const list=[['start','Mission start']];
        draft.actors.forEach((s,i)=>{
          if(s.team==='enemy'&&s.goal==='destroy'&&!dependsOn(draft,s,a))
            list.push(['destroy:'+i,title(s)+' destroyed']);
        });
        draft.points.forEach((s,i)=>list.push(['enter:'+i,'Enter '+title(s)+(draft.points.some(p=>p!==s&&p.name===s.name)?' · '+(i+1):'')]));
        options(ui.arrival,list,a.arrival?a.arrival.event+':'+a.arrival.index:'start');
        ui.arrival.disabled=list.length===1;
        ui.arrivalNote.textContent=list.length===1?'Add a zone or mark another enemy for destruction to set a trigger.':
          a.arrival?'Appears here once, when triggered.':'Choose a trigger to bring this aircraft in later.';
      }
    }
    if(point){ui.pointName.value=a.name;ui.radius.value=a.radius;}
    for(const k of ['x','y','z','heading','speed'])if(k in a)ui[k].value=a[k];
    const ground=elevation(a);
    ui.height.textContent=point?'Cross the marked circle to complete this objective.':
      fixed?'On the ground at '+ground+' m. Elevation follows the terrain.':
      'Ground '+ground+' m · Clearance '+(a.z-ground)+' m';
    ui.height.classList.toggle('design-warning',!fixed&&!point&&a.z-ground<200);
  }
  function choose(a,focus=false){
    selected=a;arm('select');
    if(focus)locate(a);
    sync();
  }
  const radio=radioPanel(box,download,calls=>revise(()=>{draft.radio=calls;}));
  function openRadio(index){
    const choices=[];
    draft.actors.forEach((a,i)=>{
      if(a.team==='enemy'&&a.goal==='destroy')choices.push({event:'destroy',index:i,label:triggerText(a)});
    });
    draft.points.forEach((a,i)=>choices.push({event:'enter',index:i,label:triggerText(a)+' · Zone '+(i+1)}));
    radio.open(draft.radio||[],choices,index);
  }
  ui.radio.onclick=()=>openRadio(0);
  let dismiss,pollTimer,readingReport=false;
  function editScript(stage='briefing'){
    radio.narrate(draft.presentation||{},stage,
      presentation=>revise(()=>{draft.presentation=presentation}),
      stage=>present(stage));
  }
  async function present(stage,report){
    if(disposed||busy||box.querySelector('dialog[open]'))return;
    dismiss?.();
    const launch=!report&&stage==='briefing'&&canFly&&!api.pendingTest&&valid();
    try{
      dismiss=await showBriefing(box,api,report?.design||draft,stage,{
        reason:report?.reason||(!report&&stage!=='briefing'?'Script preview · No flight result':''),
        onEdit:report?undefined:editScript,
        onLaunch:launch?()=>compile('fly'):undefined
      });
      if(disposed)dismiss();
    }catch(e){watch(e.message,true)}
  }
  ui.narrate.onclick=()=>editScript();
  ui.campaign.onclick=()=>api.campaigns();
  if(api.editingSlot!=null)ui.campaign.textContent='Return to campaign →';
  ui.report.hidden=!api.lastDebrief;
  ui.report.onclick=()=>present(api.lastDebrief.stage,api.lastDebrief);
  // The author may keep editing or leave this tab while the DOS flight is running.
  // Match the returned outcome only to the exact project that launched it.
  async function checkReport(){
    const pending=api.pendingTest;
    if(!pending||disposed||readingReport)return;
    clearTimeout(pollTimer);
    readingReport=true;
    let result;
    try{result=await api.flight(pending.id);pending.errors=0}
    catch(e){
      if(disposed||pending!==api.pendingTest)return;
      if(++pending.errors<4){pollTimer=setTimeout(checkReport,2200);return}
      result={stage:'cancelled',reason:'Could not retrieve the flight result. Check Flight Deck for the summary.'};
    }finally{readingReport=false}
    if(disposed||pending!==api.pendingTest)return;
    const {stage,reason}=result;
    if(['confirming','running'].includes(stage)){pollTimer=setTimeout(checkReport,1500);return}
    delete api.pendingTest;
    buttons();
    if(!['success','failure','incomplete'].includes(stage)){watch(reason||'Test cancelled.');return}
    api.lastDebrief={design:pending.design,stage,reason};
    ui.report.hidden=false;
    watch('Debrief ready for '+pending.design.title+'. Select Last debrief to review it.');
    if(!drag&&!busy&&!box.querySelector('dialog[open]'))ui.report.click();
  }
  function sync(){
    api.designerDraft=draft;
    ui.title.value=draft.title;
    if(tool==='point'&&draft.points.length>=4||['friendly','enemy','building'].includes(tool)&&draft.actors.length>=10)arm('select');
    for(const button of tools){
      const key=button.dataset.mode;
      button.disabled=key==='point'?draft.points.length>=4:key!=='select'&&draft.actors.length>=10;
    }
    selection();
    ui.counts.textContent=draft.actors.length+'/10 units · '+draft.points.length+'/4 zones';
    const y=ui.roster.scrollTop;
    ui.roster.replaceChildren(...entities().map((a,i)=>{
      const b=document.createElement('button'),icon=document.createElement('span'),name=document.createElement('span');
      icon.textContent=isPoint(a)?'◎':building(a)?'■':a.arrival?'△':'▲';
      icon.style.color=colours[role(a)];
      name.textContent=title(a);
      b.append(icon,name);
      if(i){
        const note=document.createElement('small');
        note.textContent=directive(a)||a.team;b.append(note);
      }
      b.title=a.arrival?'Arrival trigger · '+triggerText(triggerSource(draft,a)):'Select and locate '+title(a);
      b.setAttribute('aria-pressed',String(selected===a));
      b.onclick=()=>choose(a,true);return b;
    }));
    ui.roster.scrollTop=y;
    const chosen=ui.roster.querySelector('[aria-pressed=true]');
    if(chosen){
      const list=ui.roster.getBoundingClientRect(),btn=chosen.getBoundingClientRect();
      if(btn.bottom>list.bottom)ui.roster.scrollTop+=btn.bottom-list.bottom;
      else if(btn.top<list.top)ui.roster.scrollTop-=list.top-btn.top;
    }
    const goals=entities().filter(directive);
    ui.goalCount.textContent=goals.length+' objective'+(goals.length===1?'':'s');
    ui.orders.replaceChildren(...goals.filter(a=>!a.arrival).map(a=>{
      const b=document.createElement('button'),leg=document.createElement('small');
      b.textContent=directive(a)+' '+title(a);
      leg.textContent=pad(bearing(draft.player,a))+' · '+range(draft.player,a);
      b.append(leg);b.onclick=()=>choose(a,true);b.title='Initial bearing and distance from your start';
      return b;
    }));
    if(!goals.length)ui.orders.textContent='Add an enemy target or a fly-through zone to begin.';
    ui.radio.textContent='Radio calls'+(draft.radio?.length?' · '+draft.radio.length:'');
    ui.calls.hidden=!draft.radio?.length;
    ui.calls.replaceChildren(...(draft.radio||[]).map((c,i)=>{
      const b=document.createElement('button'),k=document.createElement('span');
      k.textContent='Strike Base  /  '+triggerText(callSource(c));
      b.append(k,document.createTextNode('“'+c.text+'”'));b.onclick=()=>openRadio(i);return b;
    }));
    const triggers=[...draft.points,...draft.actors].filter(a=>arrivalsFor(a).length);
    ui.waves.hidden=ui.reserveLegend.hidden=!triggers.length;
    ui.waves.replaceChildren();
    for(const source of triggers){
      const line=document.createElement('div'),start=document.createElement('button');
      start.textContent=triggerText(source);start.onclick=()=>choose(source,true);
      line.append(start,' → ');
      for(const a of arrivalsFor(source)){
        const b=document.createElement('button');
        b.textContent='△ '+(directive(a)||a.team)+' '+title(a);
        b.className=a.team==='enemy'?'design-red':'design-blue';
        b.onclick=()=>choose(a,true);b.title='Locate arrival position';
        line.append(b);
      }
      ui.waves.append(line);
    }
    buttons();draw();
  }
  // On the map a move never brings an aircraft inside the clearance limit.
  // Explicit altitude entries stay as typed and are checked before export.
  function move(a,pos){
    a.x=field(pos.x);a.y=field(pos.y);
    if(!isPoint(a))a.z=building(a)?elevation(a):Math.max(a.z,elevation(a)+200);
  }
  function createAt(pos){
    if(!allowed(pos))return;
    revise(()=>{
      if(tool==='heading'){
        if(pos.x!==selected.x||pos.y!==selected.y)selected.heading=bearing(selected,pos);
      }else if(tool==='point'){
        let i=1;while(draft.points.some(p=>p.name==='Zone '+i))i++;
        selected={...pos,name:'Zone '+i,radius:3000};
        draft.points.push(selected);
      }else{
        const fixed=tool==='building',ally=tool==='friendly',team=ally?'friendly':'enemy';
        selected={...pos,team,model:ui.placeModel.value,
          z:fixed?elevation(pos):Math.max(draft.player.z,elevation(pos)+1200),
          speed:fixed?0:220,heading:fixed?0:ally?draft.player.heading:bearing(pos,draft.player),
          goal:ally?'none':'destroy'};
        draft.actors.push(selected);
      }
      arm('select');
    });
  }
  for(const b of tools)b.onclick=()=>arm(tool===b.dataset.mode?'select':b.dataset.mode);
  ui.placeModel.onchange=()=>{memory[tool]=ui.placeModel.value;draw();};
  ui.undo.onclick=()=>restore(undo,redo);ui.redo.onclick=()=>restore(redo,undo);
  ui.centre.onclick=()=>locate(selected);
  ui.aim.onclick=()=>{
    if(!visible(selected))locate(selected);
    arm(tool==='heading'?'select':'heading');
  };
  ui.view.onclick=()=>api.toObject(selected===draft.player?'F-16DES':selected.model);
  function reorder(by){
    const index=draft.actors.indexOf(selected),next=index+by;
    if(index<0||next<0||next>=draft.actors.length)return;
    revise(()=>{
      changeRoster(()=>{
        draft.actors.splice(index,1);
        draft.actors.splice(next,0,selected);
      });
    });
  }
  ui.earlier.onclick=()=>reorder(-1);
  ui.later.onclick=()=>reorder(1);
  ui.remove.onclick=()=>revise(()=>{
    if(selected===draft.player)return;
    const list=isPoint(selected)?draft.points:draft.actors;
    if(!detach(selected))return;
    changeRoster(()=>list.splice(list.indexOf(selected),1));
    selected=draft.player;arm('select');
  });
  ui.title.onchange=()=>revise(()=>{draft.title=ui.title.value.trim();});
  ui.pointName.onchange=()=>revise(()=>{selected.name=ui.pointName.value.trim();});
  ui.team.onchange=()=>revise(()=>{
    if(selected.team!==ui.team.value&&!detach(selected))return;
    selected.team=ui.team.value;
    if(selected.goal!=='none')selected.goal=selected.team==='enemy'?'destroy':'protect';
  });
  ui.model.onchange=()=>revise(()=>{selected.model=ui.model.value;});
  ui.goal.onchange=()=>revise(()=>{if(selected.goal===ui.goal.value||detach(selected))selected.goal=ui.goal.value;});
  ui.arrival.onchange=()=>revise(()=>{
    const [event,index]=ui.arrival.value.split(':');
    if(event==='start')delete selected.arrival;
    else selected.arrival={event,index:Number(index)};
  });
  for(const key of ['x','y','speed','z','heading','radius']){
    const input=ui[key];
    input.onchange=()=>{
      if(!input.value||!input.validity.valid){
        input.value=selected[key];watch('Enter a whole value between '+input.min+' and '+input.max+'.',true);return;
      }
      revise(()=>{
        selected[key]=input.valueAsNumber;
        if(key==='x'||key==='y'){
          move(selected,selected);
          if(!visible(selected))locate(selected);
        }
      });
    };
    input.onkeydown=e=>{if(e.key==='Enter')input.blur();};
  }

  async function replace(next){
    ui.theatre.value=draft.pack;
    if(busy||disposed)return;
    const safe=JSON.stringify(draft)===JSON.stringify(blankDesign(draft.pack));
    const region=regions.find(r=>r.pack===next.pack);
    const prompt=next.pack===draft.pack?'Replace this design?':'Replace this design and switch to '+region.name+'?';
    if(!safe&&!confirm(prompt+' You can undo this change.'))return;
    if(!cache.has(next.pack)){
      busy=true;box.inert=true;watch('Reading '+region.name+' terrain…');
      try{
        cache.set(next.pack,await landscape(api,next.pack));
      }catch(e){watch(e.message,true);return;}
      finally{busy=false;box.inert=false;}
    }
    if(disposed)return;
    revise(()=>{
      draft=next;chooseTerrain(next.pack);
      for(const a of draft.actors)if(building(a))a.z=elevation(a);
      selected=draft.player;arm('select');fit();
    });
  }
  ui.theatre.onchange=()=>replace(blankDesign(ui.theatre.value));
  ui.new.onclick=()=>replace(blankDesign(draft.pack));
  ui.example.onclick=()=>replace(exampleDesign());
  ui.wave.onclick=async()=>{
    ui.wave.disabled=true;
    try{const sample=await api.relay();validateDesign(sample);await replace(sample)}
    catch(e){watch(e.message,true)}
    finally{ui.wave.disabled=false}
  };
  ui.import.onclick=()=>ui.file.click();
  ui.file.onchange=async()=>{
    const f=ui.file.files[0];ui.file.value='';
    if(!f)return;
    try{
      if(f.size>3355443)throw Error('Select a mission design JSON file up to 3.2 MB.');
      const project=JSON.parse(await f.text());
      validateDesign(project);
      if(!regions.some(r=>r.pack===project.pack))throw Error('Choose a supported campaign region.');
      await replace(project);
    }catch(e){watch('Import failed. '+e.message,true);}
  };
  ui.save.onclick=()=>{
    if(!valid())return;
    download((draft.title.replace(/[^a-z0-9_-]+/gi,'-')||'Mission')+'.flight-deck-mission.json',JSON.stringify(draft,null,2)+'\n');
    watch('Mission design saved. Share this JSON with players who own the game.');
  };
  async function compile(which){
    if(which==='fly'&&api.operationPending){watch('Return to Campaigns to finish the current flight first.',true);return;}
    if(busy||!valid())return;
    busy=true;buttons();watch('Preparing your mission…');
    box.inert=true;
    try{
      const design=structuredClone(draft);
      const output=await compileDesign(api,design);
      if(disposed)return;
      if(which==='fly'){
        const {id}=await api.fly(output.request);
        if(!id)throw Error('Reopen Studio from the updated launcher to receive a flight result.');
        api.pendingTest={id,design,errors:0};
        api.trackReport?.();
        watch('Ready to launch. Switch to Flight Deck and confirm your test flight.');
      }else{
        const name=which==='mission'?'MISN-1A.IFF':'OP2MISN.IFF';
        download(name,output[which]);
        watch(name+' prepared for a separate test copy.');
      }
    }catch(e){watch(e.message,true);}
    finally{
      busy=false;box.inert=false;
      for(const b of [ui.fly,ui.save,ui.mission,ui.inventory])b.disabled=b===ui.fly&&!!api.pendingTest;
      ui.undo.disabled=!undo.length;ui.redo.disabled=!redo.length;
    }
  }
  for(const key of ['mission','inventory'])ui[key].onclick=()=>compile(key);
  ui.fly.onclick=()=>present('briefing');


  const px=x=>width/2+(x-centre.x)*scale;
  const py=y=>height/2-(y-centre.y)*scale;
  const visible=a=>px(a.x)>=20&&px(a.x)<=width-20&&py(a.y)>=20&&py(a.y)<=height-20;
  function fromEvent(e){
    const rect=canvas.getBoundingClientRect();
    return {x:Math.round(centre.x+(e.clientX-rect.left-width/2)/scale),
      y:Math.round(centre.y-(e.clientY-rect.top-height/2)/scale)};
  }
  function locate(a){
    centre=position(a);zoom=Math.max(zoom,building(a)?32:8);draw();
  }
  function fit(){
    const items=entities(),xs=items.map(a=>a.x),ys=items.map(a=>a.y);
    const minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys);
    const w=canvas.clientWidth||800,h=canvas.clientHeight||500;
    const s=Math.min(w/(maxX-minX+14000),h/(maxY-minY+9000));
    centre={x:(maxX+minX)/2,y:(maxY+minY)/2};
    zoom=bounded(s*360000/Math.min(w,h),1,26);
    if(items.length===1){
      zoom=2.6;
      const half=Math.min(110000,Math.round(180000/zoom));
      centre={x:bounded(draft.player.x,-limit+half,limit-half),y:bounded(draft.player.y,-limit+half,limit-half)};
    }
    draw();
  }
  function magnify(step,anchor=centre){
    const next=bounded(zoom*step,1,96),k=zoom/next;
    centre=next===1?{x:0,y:0}:{x:field(anchor.x+(centre.x-anchor.x)*k),y:field(anchor.y+(centre.y-anchor.y)*k)};
    zoom=next;draw();
  }
  const labels=[];
  function hit(p){
    let best=null,min=16;
    for(const a of [selected,...entities()]){
      const d=Math.hypot(p.x-a.x,p.y-a.y)*scale;
      if(d<min){min=d;best=a;}
    }
    if(best)return best;
    const x=px(p.x),y=py(p.y);
    return labels.find(r=>x>=r.x&&x<=r.right&&y>=r.y&&y<=r.y+20)?.a;
  }
  function symbol(a,x,y){
    const col=colours[role(a)],goal=directive(a);
    ctx.save();ctx.translate(x,y);
    if(selected===a){
      ctx.beginPath();ctx.arc(0,0,17,0,2*Math.PI);
      ctx.strokeStyle='#f6ffff';ctx.lineWidth=1.6;ctx.stroke();
    }
    if(goal){
      ctx.beginPath();
      for(let q=0;q<4;q++){
        ctx.moveTo(-13,-6);ctx.lineTo(-13,-13);ctx.lineTo(-6,-13);ctx.rotate(Math.PI/2);
      }
      ctx.strokeStyle='#fdd277';ctx.lineWidth=2.3;ctx.stroke();
    }
    ctx.beginPath();
    if(isPoint(a)){
      ctx.arc(0,0,6,0,2*Math.PI);
    }else if(building(a)){
      ctx.rotate(a.heading*Math.PI/180);ctx.rect(-7,-7,14,14);
    }else{
      ctx.rotate(a.heading*Math.PI/180);
      ctx.moveTo(0,-13);ctx.lineTo(9,9);ctx.lineTo(0,5);ctx.lineTo(-9,9);ctx.closePath();
    }
    ctx.strokeStyle='#081826';ctx.lineWidth=2.2;ctx.lineJoin='round';ctx.stroke();ctx.fillStyle=col;ctx.fill();
    if(a.arrival){ctx.fillStyle='#081826';ctx.fill();ctx.strokeStyle=col;ctx.stroke();}
    if(building(a)){
      ctx.fillStyle='#153048';ctx.fillRect(-3,-3,6,6);
      if(a===selected){ctx.fillStyle='#fff';ctx.fillRect(-1,-16,2,7);}
    }
    ctx.restore();
  }
  function label(a){
    const x=px(a.x),y=py(a.y),s=title(a);
    const widthText=Math.ceil(ctx.measureText(s).width)+14;
    const right=x+widthText+20<width;
    for(const [dx,dy] of [[right?20:-widthText-20,-10],[right?-widthText-20:20,-10],
      [-widthText/2,20],[-widthText/2,-40]]){
      const left=x+dx,top=y+dy;
      if(left<0||left+widthText>width||top<0||top+20>height)continue;
      if(labels.some(r=>left<r.right+3&&left+widthText>r.x-3&&Math.abs(r.y-top)<23))continue;
      if(entities().some(b=>b!==a&&px(b.x)>left-15&&px(b.x)<left+widthText+15&&Math.abs(py(b.y)-top-10)<25))continue;
      ctx.fillStyle='#061521e8';ctx.fillRect(left,top,widthText,20);
      ctx.fillStyle=colours[role(a)];ctx.fillText(s,left+7,top+14);
      labels.push({x:left,y:top,right:left+widthText,a});
      break;
    }
  }
  function draw(){
    if(!frame&&!disposed)frame=requestAnimationFrame(render);
  }
  function render(){
    frame=null;
    if(disposed)return;
    const dpr=bounded(devicePixelRatio||1,1,2);
    width=canvas.clientWidth;height=canvas.clientHeight;
    if(!width||!height)return;
    scale=Math.min(width,height)*zoom/360000;
    const w=Math.round(width*dpr),h=Math.round(height*dpr);
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,width,height);
    ctx.imageSmoothingEnabled=true;
    ctx.drawImage(tile,px(-180500),py(180500),360000*scale,360000*scale);
    ctx.fillStyle='#04122227';ctx.fillRect(0,0,width,height);

    const step=zoom<3?20000:zoom<12?5000:1000;
    ctx.beginPath();
    for(let p=-180000;p<=180000;p+=step){
      ctx.moveTo(px(p),py(180000));ctx.lineTo(px(p),py(-180000));
      ctx.moveTo(px(-180000),py(p));ctx.lineTo(px(180000),py(p));
    }
    ctx.strokeStyle='#0a20374a';ctx.lineWidth=.8;ctx.stroke();
    ctx.strokeStyle='#ddecfa78';ctx.lineWidth=1;ctx.setLineDash([6,6]);
    ctx.strokeRect(px(-limit),py(limit),2*limit*scale,2*limit*scale);ctx.setLineDash([]);
    for(const strip of land.runways){
      ctx.beginPath();
      for(const [a,b,c] of strip.triangles){
        ctx.moveTo(px(a.x),py(a.y));ctx.lineTo(px(b.x),py(b.y));ctx.lineTo(px(c.x),py(c.y));ctx.closePath();
      }
      ctx.strokeStyle='#f7ffffaf';ctx.lineWidth=1.3;ctx.stroke();
    }
    ctx.fillStyle='#e0ecf6cf';
    for(const a of land.objects)ctx.fillRect(px(a.x)-1.5,py(a.y)-1.5,3,3);

    for(const a of draft.points){
      ctx.beginPath();ctx.arc(px(a.x),py(a.y),a.radius*scale,0,Math.PI*2);
      ctx.fillStyle='#ffce4930';ctx.fill();ctx.strokeStyle=colours.point;ctx.lineWidth=1.8;ctx.stroke();
    }
    for(const a of draft.actors)if(a.arrival){
      const s=triggerSource(draft,a),active=selected===s||selected===a;
      ctx.beginPath();ctx.moveTo(px(s.x),py(s.y));ctx.lineTo(px(a.x),py(a.y));
      ctx.strokeStyle=active?'#fff1a9':'#ffdf85a6';ctx.lineWidth=active?2:1.4;
      ctx.setLineDash([4,5]);ctx.stroke();ctx.setLineDash([]);
    }
    if(selected!==draft.player&&!selected.arrival){
      ctx.beginPath();ctx.moveTo(px(draft.player.x),py(draft.player.y));ctx.lineTo(px(selected.x),py(selected.y));
      ctx.strokeStyle='#fff2beaa';ctx.lineWidth=1.5;ctx.setLineDash([5,6]);ctx.stroke();ctx.setLineDash([]);
    }
    const items=entities(),order=[selected,...items.filter(a=>a!==selected)];
    for(const a of [...order].reverse())symbol(a,px(a.x),py(a.y));
    labels.length=0;
    ctx.font='600 13px Barlow, "Segoe UI", sans-serif';
    for(const a of order)label(a);

    if(tool!=='select'){
      const target=cursor||centre;
      const x=px(target.x),y=py(target.y);
      if(tool==='heading'){
        ctx.beginPath();ctx.moveTo(px(selected.x),py(selected.y));ctx.lineTo(x,y);
        ctx.strokeStyle='#f5ffffb0';ctx.lineWidth=2;ctx.setLineDash([6,5]);ctx.stroke();ctx.setLineDash([]);
        ctx.fillStyle='#051723ef';ctx.fillRect(x+11,y-28,54,20);
        ctx.fillStyle='#9bf6e5';ctx.fillText(pad(bearing(selected,target)),x+23,y-14);
      }
      ctx.beginPath();ctx.arc(x,y,10,0,Math.PI*2);ctx.moveTo(x-18,y);ctx.lineTo(x+18,y);ctx.moveTo(x,y-18);ctx.lineTo(x,y+18);
      ctx.strokeStyle=allowed(target)?'#f8ffff':'#ff805b';ctx.lineWidth=1.6;ctx.stroke();
    }
    const p=cursor||(tool==='select'?selected:centre);
    ui.position.textContent=allowed(p)?'X '+p.x+'   Y '+p.y+'   Ground '+elevation(p)+' m':'Outside placement area';
    const km=[100,50,20,10,5,2,1,.5].find(n=>n*1000*scale<width*.22)||.5;
    ui.bar.style.width=(km*1000*scale)+'px';ui.distance.textContent=km+' km';
  }
  ui.fit.onclick=()=>{centre={x:0,y:0};zoom=1;draw();};
  ui.all.onclick=fit;ui.minus.onclick=()=>magnify(.72);ui.plus.onclick=()=>magnify(1/.72);
  canvas.onpointerdown=e=>{
    if(drag||busy||e.button>1)return;
    e.preventDefault();canvas.focus({preventScroll:true});
    canvas.setPointerCapture(e.pointerId);cursor=fromEvent(e);
    const pan=e.button===1||e.shiftKey;
    const marker=!pan&&tool==='select'?hit(cursor):null;
    drag={id:e.pointerId,start:cursor,x:e.clientX,y:e.clientY,kind:marker?'move':!pan&&tool!=='select'?'place':'pan'};
    if(marker){
      selected=marker;drag.original={...marker};drag.before=snapshot();
      sync();
    }
    canvas.style.cursor='grabbing';
  };
  canvas.onpointermove=e=>{
    if(drag&&drag.id!==e.pointerId)return;
    cursor=fromEvent(e);
    if(!drag){
      canvas.style.cursor=tool!=='select'?'crosshair':hit(cursor)?'pointer':'grab';
      draw();return;
    }
    if(!drag.moved&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<3)return;
    drag.moved=true;
    if(drag.kind==='pan'){
      centre={x:field(centre.x+drag.start.x-cursor.x),y:field(centre.y+drag.start.y-cursor.y)};
      cursor=fromEvent(e);
    }else if(drag.kind==='move'){
      const x=cursor.x-drag.start.x+drag.original.x,y=cursor.y-drag.start.y+drag.original.y;
      if(!isPoint(selected))selected.z=drag.original.z;
      move(selected,{x,y});selection();
    }
    draw();
  };
  function end(cancel){
    if(!drag)return;
    const d=drag;drag=null;
    if(d.kind==='move'&&d.moved){
      if(cancel){
        draft=d.before.design;selected=entities()[d.before.index];
      }else push(d.before);
      sync();
    }else if(d.kind==='place'&&!cancel&&cursor){
      if(!allowed(cursor))watch('Click inside the dashed map boundary.',true);
      else createAt(position(cursor));
    }
    canvas.style.cursor=tool==='select'?'grab':'crosshair';draw();
  }
  canvas.onpointerup=e=>{if(drag?.id===e.pointerId)end(false);};
  canvas.onlostpointercapture=e=>{if(drag?.id===e.pointerId)end(true);};
  canvas.onpointerleave=()=>{if(!drag){cursor=null;draw();}};
  canvas.onwheel=e=>{e.preventDefault();if(!drag)magnify(e.deltaY<0?1.25:.8,fromEvent(e));};
  canvas.onkeydown=e=>{
    if(drag)return;
    cursor=null;
    const size=Math.round(50000/zoom);
    switch(e.key){
      case 'ArrowLeft':centre.x=field(centre.x-size);break;
      case 'ArrowRight':centre.x=field(centre.x+size);break;
      case 'ArrowDown':centre.y=field(centre.y-size);break;
      case 'ArrowUp':centre.y=field(centre.y+size);break;
      case 'Delete':if(selected!==draft.player)ui.remove.click();break;
      case 'z':if(e.ctrlKey||e.metaKey)(e.shiftKey?ui.redo:ui.undo).click();else return;break;
      case 'Enter':
        if(tool!=='select')createAt({x:field(centre.x),y:field(centre.y)});
        break;
      case '0':ui.fit.click();break;
      case '+':case '=':magnify(1.25);break;
      case '-':magnify(.8);break;
      default:return;
    }
    e.preventDefault();draw();
  };
  const escape=e=>{if(e.key==='Escape'){end(true);arm('select');}};
  window.addEventListener('keydown',escape);
  const observer=new ResizeObserver(draw);
  observer.observe(canvas);arm('select');sync();fit();
  // Browsers throttle timers during long flights. Check promptly on return.
  const resume=()=>{if(!document.hidden)checkReport()};
  document.addEventListener('visibilitychange',resume);
  window.addEventListener('focus',resume);
  api.trackReport=checkReport;checkReport();
  return ()=>{
    document.removeEventListener('visibilitychange',resume);
    window.removeEventListener('focus',resume);
    if(api.trackReport===checkReport)delete api.trackReport;
    clearTimeout(pollTimer);dismiss?.();
    disposed=true;radio.dispose();observer.disconnect();cancelAnimationFrame(frame);
    window.removeEventListener('keydown',escape);
  };
}

