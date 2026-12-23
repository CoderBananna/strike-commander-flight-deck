import {advance,campaign,maxBytes,maxFlights,removeFlight,replay,routing,southwind,validateCampaign} from './campaign.js';
import {compileDesign,regions,validateDesign} from './compiler.js';
import {showBriefing} from './brief-view.js';
import {dispatch,hangar,inspect,assess,fresh as freshRun,cost,money,crew,weapons} from './squadron.js';

const layout=`<section class="ops">
  <div class="panel ops-head">
    <div><span class="eyebrow">Flight operations &nbsp; / &nbsp; Campaigns</span>
      <h2 data-c="heading"></h2></div>
    <div class="toolbar">
      <button data-c="new">New campaign</button><button data-c="sample">Load Southwind</button>
      <button data-c="open">Open campaign</button><input type="file" accept=".json,application/json" data-c="file" hidden>
      <button data-c="save">Save campaign</button>
    </div>
  </div>
  <p data-c="southwindNote" class="muted" hidden>Operation Southwind is our go at a custom campaign. We scripted the two MiGs to arrive when you knock out the radar and recorded the warning from Strike Base ourselves. Open Silent Relay II in the designer to see how it works.</p>
  <div class="ops-next panel">
    <div><div class="eyebrow" data-c="phase"></div><h3 data-c="next"></h3><p data-c="blurb"></p></div>
    <div class="toolbar"><button data-c="last">Last debrief</button><button class="primary" data-c="fly"></button></div>
  </div>
  <div class="ops-feedback" role="status" data-c="status"></div>
  <section class="panel sq" data-c="squadron">
    <div class="ops-line"><h3>Squadron</h3><strong data-c="balance"></strong></div>
    <div data-c="lineup" class="sq-grid"></div>
    <div class="sq-reading" data-c="reading" hidden></div>
    <div class="sq-switches">
      <label><input type="checkbox" data-c="record"> Automatic inspection</label>
      <label><input type="checkbox" data-c="autoRepair"> Pay for repairs on return</label>
    </div>
    <div class="toolbar" data-c="inspection">
      <label>Returning aircraft · manual inspection <select data-c="damage">
        <option value="ready">Airworthy</option><option value="light">Light damage · $60,000</option><option value="heavy">Heavy damage · $180,000</option>
      </select></label>
    </div>
    <details><summary>Contract, repairs and stores</summary>
      <p>Flight Deck checks 24 systems in flight using your chosen graphics. If it misses a reading, inspect the jet yourself. Turn off Automatic inspection to use manual checks and your usual DOSBox setup.</p>
      <p>Southwind charges $60,000 for 1–9 damage points or $180,000 for 10 or more, a disabled engine or failed flight controls. No damage means no charge. Unpaid repairs ground a jet. Lost aircraft cost $500,000 and cannot rejoin this operation. Changes to inspection and payment apply from the next flight.</p>
      <div class="toolbar"><label>Opening funds ($1,000)<input data-c="funds" type="number" min="0" max="99999"></label>
        <label>Per flight ($1,000)<input data-c="overhead" type="number" min="0" max="99999"></label>
        <label>Win fee ($1,000)<input data-c="fee" type="number" min="0" max="99999"></label></div>
      <p data-c="stock"></p>
    </details>
  </section>
  <div class="ops-grid">
    <div class="stage">
      <div class="panel">
        <div class="ops-line"><h3>Mission routes</h3><small data-c="count"></small></div>
        <p class="muted">Add your draft or import a mission JSON. Select a flight here, then set On success and On failure.</p>
        <div data-c="routes" class="ops-routes"></div>
        <div class="ops-alert" data-c="warning" hidden></div>
        <div class="toolbar ops-row">
          <button data-c="add">+ Add from designer</button><button data-c="import">+ Import mission</button>
          <input type="file" data-c="missionFile" accept=".json,application/json" hidden>
        </div>
      </div>
      <div class="panel">
        <div class="ops-line"><h3>Flight log</h3><button data-c="restart">Restart run</button></div>
        <div data-c="log"></div>
      </div>
    </div>
    <aside class="stage">
      <div class="panel ops-config">
        <div class="eyebrow" data-c="slot"></div>
        <h3 data-c="selected"></h3>
        <small data-c="summary"></small>
        <div class="toolbar ops-row"><button data-c="preview">Preview briefing</button><button data-c="edit">Edit in designer</button></div>
        <label class="ok">On success<select data-c="success"></select></label>
        <label class="bad">On failure<select data-c="failure"></select></label>
        <div class="toolbar ops-row"><button data-c="replace">Replace from designer</button><button data-c="remove">Remove</button></div>
        <p data-c="draft" class="muted"></p>
      </div>
      <div class="panel ops-config">
        <h3>Campaign setup</h3>
        <label>Campaign name<input type="text" data-c="title" maxlength="60" autocomplete="off"></label>
        <label>First mission<select data-c="start"></select></label>
        <p class="muted">Choose Save campaign before closing this tab. The JSON holds your missions, recordings and flight log. Open it to pick up where you left off. Your original pilot and saves stay separate.</p>
        <button data-c="share">Export fresh start</button>
      </div>
    </aside>
  </div>
  <details class="panel"><summary>How to link your own missions</summary>
    <p>Choose New campaign, then Add from designer to bring in your draft. You can also import a mission JSON. Pick a first mission and decide where a win or a loss sends the pilot. For a retry, point On failure back to the same mission.</p>
    <p>Only the highlighted flight counts towards your run. You can read any briefing. A loss can send you on a different mission. If you leave a flight unfinished, you’ll pick up at the same spot.</p>
    <p>On Windows, confirm each flight in Flight Deck and keep this tab open until you’re back. Save campaign keeps your progress. To give a mate the missions without your flight log, choose Export fresh start. Both files include your recordings.</p>
    <p>Save a checkpoint before you choose Restart run. It clears your log so you can edit again. The designer works on a copy. To keep your edits, select the mission here and choose Replace from designer.</p>
  </details>
</section>`;
const num=i=>String(i+1).padStart(2,'0');
function text(tag,content,cls){
  const node=document.createElement(tag);node.textContent=content;
  if(cls)node.className=cls;
  return node;
}
export async function mount(root,api){
  root.innerHTML=layout;
  const ui=Object.fromEntries([...root.querySelectorAll('[data-c]')].map(e=>[e.dataset.c,e]));
  const example=async()=>southwind(await api.relay());
  if(!api.operation)api.operation=await example();
  let c=api.operation,selected=api.editingSlot??api.operationSlot??replay(c).current??0;
  let disposed=false,dismiss,timer,polling=false;
  const canFly=!!api.info.canFly;
  const empty=()=>!c.flights.length;
  const name=i=>i===null?'End campaign':num(i)+' · '+c.flights[i].mission.title;
  const current=()=>empty()?null:replay(c).current;
  const status=(value,warn=false)=>{ui.status.textContent=value;ui.status.classList.toggle('ops-alert',warn)};
  const blocked=()=>!!api.operationPending;
  const locked=()=>blocked()||!!c.history.length;
  for(const key of ['record','autoRepair'])ui[key].onchange=()=>{
    if(c.squadron&&!blocked())c.squadron[key]=ui[key].checked;
    render();
  };
  for(const k of ['funds','fee','overhead'])ui[k].onchange=()=>{
    if(c.squadron&&!locked()&&ui[k].validity.valid&&ui[k].value!=='')c.squadron[k]=Number(ui[k].value);
    render();
  };
  function service(damage,repair){
    if(blocked())return;
    try{inspect(c,damage,repair);status('Choose Save campaign to keep your squadron changes.')}
    catch(e){status('Cannot complete this repair. Check the balance and aircraft status.',true)}
    render();
  }
  ui.damage.onchange=()=>service(ui.damage.value);
  function squadron(now){
    const h=hangar(c);
    ui.squadron.hidden=!h;if(!h)return;
    ui.record.checked=c.squadron.record!==false;
    ui.autoRepair.checked=c.squadron.autoRepair!==false;
    ui.record.disabled=blocked();
    ui.autoRepair.disabled=blocked()||!ui.record.checked;
    for(const k of ['funds','fee','overhead']){ui[k].disabled=locked();ui[k].value=c.squadron[k]}
    ui.balance.textContent=money(h.funds)+'   /   '+h.score+' points';
    ui.lineup.replaceChildren();
    const item=(title,detail,cls='')=>{
      const cell=text('div','','sq-cell');cell.append(text('small',title),text('b',detail,cls));ui.lineup.append(cell);return cell;
    };
    const last=h.log.at(-1),entry=c.squadron.entries.at(-1);
    item('Pilots',crew.filter(n=>!h.dead.includes(n.toUpperCase())).join(' · ')||'None available');
    if(h.dead.length)item('Killed in action',h.dead.join(', '),'bad');
    h.jets.forEach((state,j)=>{
      const cell=item('F-16 / '+(101+j),state==='ready'?'Ready':state==='lost'?'Lost':state+' damage',state==='ready'?'ok':'bad');
      if(state==='light'||state==='heavy'){
        const btn=text('button','Repair · '+money(cost[state]));btn.disabled=blocked()||h.funds<cost[state];
        btn.onclick=()=>service(null,j);cell.append(btn);
      }
    });
    item('Dispatch',now===null?'Run ended':h.hold||h.pilot+' / '+(101+h.tail),now!==null&&h.hold?'bad':'');
    if(last)item('Last sortie · '+last.pilot+' / '+(101+last.tail),money(last.delta),last.delta<0?'bad':'ok');
    ui.inspection.hidden=!last||!!last.lost||!!entry.inspection||entry.repairs.includes(last.tail);
    ui.reading.hidden=!last;
    if(last)ui.reading.textContent=receipt(entry,last,true);
    ui.damage.disabled=blocked();ui.damage.value=entry?.damage??'ready';
    ui.stock.textContent='Available stores   /   '+weapons.map((n,j)=>n+' × '+h.stock[j]).join(' · ');
    if(h.hold&&canFly)ui.fly.disabled=true;
    h.log.forEach((e,i)=>{
      const r=c.squadron.entries[i];
      const info=[e.pilot+' / '+(101+e.tail),'Pay '+money(e.paid),'Flight −'+money(c.squadron.overhead),
        e.lost?'Lost '+e.lost+' × F-16':r.damage==='ready'?'Returned':r.damage+' damage',r.inspection?assess(r.inspection).hits.join(', '):'',
        e.casualties.length?'KIA '+e.casualties.join(', '):'',e.service?'Repairs −'+money(e.service):'',
        r.air+' air / '+r.ground+' ground',money(e.funds)].filter(Boolean);
      ui.log.children[i*2].after(text('p',info.join(' · '),'muted sq-receipt'));
    });
  }
  function receipt(e,last,detail=false){
    if(last.lost)return 'Aircraft lost. No repair charge.';
    if(!e.inspection)return e.repairs.includes(last.tail)?'Manual repair complete.':'Manual inspection · Check the aircraft in Squadron.';
    const {points,grade,hits}=assess(e.inspection);
    if(!points)return '24 systems checked · No damage or repair cost.';
    const paid=e.repairs.includes(last.tail);
    return 'F-16 '+(101+last.tail)+' · '+points+' damage points · '+grade+' repairs '+money(cost[grade])+
      (paid?' paid':' outstanding · grounded')+(detail?'  /  '+hits.join(', '):'');
  }
  function choices(selector,which,ending=true){
    selector.replaceChildren(...c.flights.map((f,i)=>new Option(name(i)+(ending&&i===selected?' · Retry':''),i)));
    if(ending)selector.add(new Option('End campaign','end'));
    selector.value=which===null?'end':String(which);
  }
  function render(){
    if(disposed)return;
    const {current:now,path}=empty()?{current:null,path:[]}:replay(c);
    const slot=c.flights[selected],next=c.flights[now];
    api.operationSlot=selected;
    ui.heading.textContent=ui.title.value=c.title;
    ui.southwindNote.hidden=c.title!=='Operation Southwind';
    ui.count.textContent=c.flights.length+' / '+maxFlights+' missions';
    ui.phase.textContent=blocked()?'Awaiting flight result':empty()?'Campaign setup':next?'Next flight   /   '+num(now):'End of route';
    ui.next.textContent=empty()?'Add your opening mission':next?next.mission.title:path.at(-1).outcome==='success'?'Campaign complete':'Campaign ended in defeat';
    ui.blurb.textContent=empty()?'Bring in a saved mission or one from Mission designer.':
      !next?'Save this flight log, or restart to try another route.':
      !canFly?'Preview the route here. Use the Windows launcher to fly the campaign.':
      blocked()?'Keep Studio open. Return here after the game closes.':
      'Success → '+name(next.success)+'     /     Failure → '+name(next.failure);
    ui.fly.textContent=canFly?'Brief & fly ↗':'View briefing';ui.fly.hidden=!next;
    ui.last.hidden=!api.operationLast;
    ui.routes.replaceChildren();
    if(empty())ui.routes.append(text('p','Your mission list is empty.','muted'));
    for(const [i,f] of c.flights.entries()){
      const row=document.createElement('button');row.type='button';row.dataset.slot=i;
      row.setAttribute('aria-pressed',String(i===selected));
      const label=text('span',f.mission.title,'ops-label');
      if(i===now||i===c.start)label.append(text('small',i===now?'Up next':'Start'));
      const branches=text('span','','ops-branches');
      for(const outcome of ['success','failure']){
        const el=text('span',name(f[outcome]),outcome==='success'?'ok':'bad');
        el.prepend(text('small',outcome==='success'?'Win → ':'Loss → '));branches.append(el);
      }
      row.append(text('b',num(i)),label,branches);
      row.onclick=()=>{selected=i;render()};
      ui.routes.append(row);
    }
    const {unreachable,trapped}=empty()?{unreachable:[],trapped:[]}:routing(c);
    ui.warning.textContent=[unreachable.length?'No route from the start to '+unreachable.map(num).join(', ')+'.':'',
      trapped.length?'No ending is reachable from '+trapped.map(num).join(', ')+'.':''].filter(Boolean).join(' ');
    ui.warning.hidden=!ui.warning.textContent;
    ui.slot.textContent=slot?'Selected mission   /   '+num(selected):'Route editor';
    ui.selected.textContent=slot?slot.mission.title:'No mission selected';
    ui.summary.textContent=slot?regions.find(q=>q.pack===slot.mission.pack).name+' · '+slot.mission.actors.length+(slot.mission.actors.length===1?' unit':' units')+' · '+slot.mission.points.length+(slot.mission.points.length===1?' zone':' zones'):'';
    ui.draft.textContent=api.designerDraft?'Designer draft · '+api.designerDraft.title:'Open Mission designer to prepare a new mission.';
    choices(ui.start,c.start,false);
    for(const k of ['success','failure'])choices(ui[k],slot?.[k]??null);
    ui.log.replaceChildren();
    if(!path.length)ui.log.append(text('p','Confirmed results will appear here.','muted'));
    for(const [i,step] of path.entries()){
      const row=text('div','','ops-entry');
      row.append(text('small',num(i)),text('span',c.flights[step.from].mission.title),
        text('b',step.outcome,step.outcome==='success'?'ok':'bad'),text('span','→ '+name(step.next)));
      ui.log.append(row);
    }
    for(const k of ['fly','last','new','sample','open','save','share','restart','preview','edit'])ui[k].disabled=blocked();
    for(const k of ['start','success','failure','replace','remove','title','add','import'])ui[k].disabled=locked();
    if(!slot)for(const k of ['edit','preview','replace','save','share','success','failure','start'])ui[k].disabled=true;
    ui.restart.disabled=blocked()||!path.length;
    ui.remove.disabled=locked()||c.flights.length<2;
    if(!api.designerDraft)ui.add.disabled=ui.replace.disabled=true;
    if(c.flights.length>=maxFlights)ui.import.disabled=ui.add.disabled=true;
    squadron(now);
  }
  function save(fresh=false){
    try{
      const data=fresh?freshRun(c):c;
      validateCampaign(data);
      const a=document.createElement('a');
      a.download=(c.title.replace(/[^a-z0-9_-]+/gi,'-')||'Campaign')+(fresh?'-start':'-flight-'+c.history.length)+'.flight-deck-campaign.json';
      a.href=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:'application/json'}));
      a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
      status(fresh?'Exported the campaign without results.':'Once the download finishes, use Open campaign to resume from that JSON file.');
    }catch(e){status(e.message,true)}
  }
  function change(next){
    if(blocked()||disposed)return;
    if(!empty()&&!confirm('Replace the open campaign and its flight log? Save it first if you want to keep it.'))return;
    c=api.operation=next;selected=current()??c.start;
    delete api.operationLast;delete api.editingSlot;render();status('Choose Save campaign before you close this tab.');
  }
  function update(mission,replace=false){
    if(locked()||disposed)return;
    try{
      validateDesign(mission);
      const flights=c.flights.slice();
      const index=replace?selected:flights.length;
      flights[index]={...(replace?flights[selected]:{success:null,failure:null}),mission:structuredClone(mission)};
      validateCampaign({...c,flights});
      if(replace&&!confirm('Replace '+name(selected)+' with '+mission.title+' and keep its links?'))return;
      c.flights=flights;selected=index;delete api.editingSlot;render();
      status('Mission added to slot '+num(index)+'. Check both routes before flying.');
    }catch(e){status(e.message,true)}
  }
  ui.add.onclick=()=>update(api.designerDraft);
  ui.replace.onclick=()=>update(api.designerDraft,true);
  ui.remove.onclick=()=>{
    if(locked()||!confirm('Remove '+name(selected)+'? Routes leading here will end instead.'))return;
    removeFlight(c,selected);selected=c.start;delete api.editingSlot;render();status('Mission removed. Check the remaining routes.');
  };
  ui.title.onchange=()=>{if(!locked()&&ui.title.value.trim())c.title=ui.title.value.trim();render()};
  ui.start.onchange=()=>{if(!locked())c.start=Number(ui.start.value);render()};
  for(const key of ['success','failure'])ui[key].onchange=()=>{
    if(!locked())c.flights[selected][key]=ui[key].value==='end'?null:Number(ui[key].value);
    render();status('Route updated. Save campaign to keep this change.');
  };
  ui.new.onclick=()=>change(campaign('New campaign',[]));
  ui.sample.onclick=async()=>{try{change(await example())}catch(e){status(e.message,true)}};
  ui.open.onclick=()=>ui.file.click();ui.import.onclick=()=>ui.missionFile.click();
  for(const input of [ui.file,ui.missionFile])input.onchange=async()=>{
    const file=input.files[0];input.value='';if(!file)return;
    try{
      if(file.size>(input===ui.file?maxBytes:3355443))throw Error('Select a campaign up to 24 MB or a mission up to 3.2 MB.');
      const data=JSON.parse(await file.text());
      if(input===ui.file){validateCampaign(data);change(data)}
      else update(data);
    }catch(e){status('Import failed. '+e.message,true)}
  };
  ui.save.onclick=()=>save();ui.share.onclick=()=>save(true);
  ui.restart.onclick=()=>{
    if(!blocked()&&confirm('Start over and clear this flight log? The mission routes will stay intact.')){
      c=api.operation=freshRun(c);selected=c.start;delete api.operationLast;render();status('Back at the first mission. Editing is unlocked.');
    }
  };
  ui.edit.onclick=()=>{
    if(api.designerDraft&&!confirm('Open '+name(selected)+' in Mission designer? This replaces the current designer draft.'))return;
    api.editingSlot=selected;api.editFlight(c.flights[selected].mission);
  };
  async function view(i,fly=false,report=null){
    if(blocked()||disposed||root.querySelector('dialog[open]'))return;
    const mission=c.flights[i].mission,now=current();
    const label=now===null?'End campaign':name(now);
    const retry=report?.stage==='incomplete';
    const h=hangar(c),last=h?.log.at(-1);
    const launch=!h?.hold&&(report?now!==null:fly&&canFly&&now===i);
    let reason=report?report.reason:fly?'Campaign flight · '+name(i):'Preview only · This will not affect the flight log.';
    if(h&&report&&!retry&&last)reason+='  '+last.pilot+' / '+(101+last.tail)+'  ·  '+money(last.delta)+'  ·  '+money(h.funds)+' available.'+
      (last.casualties.length?' KIA '+last.casualties.join(', ')+'.':'')+' '+receipt(c.squadron.entries.at(-1),last);
    if(h&&fly)reason+='  ·  '+(h.hold||h.pilot+' / F-16 '+(101+h.tail)+'  ·  Flight cost '+money(c.squadron.overhead));
    const note=report?(now===null?'End of campaign · Save your flight log.':(retry?'No change · ':'Next flight · ')+label)
      :'Success → '+name(c.flights[i].success)+'   /   Failure → '+name(c.flights[i].failure);
    try{
      dismiss=await showBriefing(root,api,mission,report?.stage||'briefing',{
        reason,note,onSave:report?()=>save():undefined,
        launchLabel:report?(retry?'Retry briefing':'Next briefing'):'Fly campaign mission',
        onLaunch:!launch?undefined:report?()=>view(now,true):()=>flyMission(i)
      });
      if(disposed)dismiss();
    }catch(e){status(e.message,true)}
  }
  ui.preview.onclick=()=>view(selected);
  ui.fly.onclick=()=>view(current(),true);
  ui.last.onclick=()=>view(api.operationLast.i,false,api.operationLast);

  async function flyMission(i){
    if(!canFly||disposed||blocked()||i!==current())return;
    if(api.pendingTest){status('Return to Mission designer to finish your test first.',true);return}
    if(c.history.length>=4096){status('Flight log full. Save your campaign before restarting.',true);return}
    const pending=api.operationPending={campaign:c,i,step:c.history.length,errors:0,id:null};
    render();status('Preparing the campaign flight…');
    try{
      const {request}=await compileDesign(api,c.flights[i].mission);
      if(disposed){delete api.operationPending;api.resumeOperation?.();return}
      const {id}=await api.fly({...request,...dispatch(c)});
      if(!id)throw Error('Open Studio from the updated launcher to play this campaign.');
      pending.id=id;status('Confirm the flight in Flight Deck. Your campaign will wait here.');
    }catch(e){delete api.operationPending;status(e.message,true)}
    api.resumeOperation?.();
  }
  async function poll(){
    const run=api.operationPending;
    if(disposed||polling)return;
    if(!run){render();return}
    if(!run.id)return;
    clearTimeout(timer);polling=true;
    let report;
    try{report=await api.flight(run.id);run.errors=0}
    catch(e){
      if(++run.errors<4){if(!disposed)timer=setTimeout(poll,2000);return}
      report={stage:'cancelled',reason:'We couldn’t read the result. You’re still on the same mission.'};
    }finally{polling=false}
    if(disposed||api.operationPending!==run)return;
    if(['running','confirming'].includes(report.stage)){timer=setTimeout(poll,1500);return}
    delete api.operationPending;
    try{
      if(run.campaign!==c)throw Error('The campaign changed. Result ignored.');
      const now=advance(c,run.i,run.step,report.stage,report.report);
      if(report.stage==='cancelled'){render();status(report.reason);return}
      selected=now??run.i;delete api.editingSlot;
      api.operationLast={...report,i:run.i};
      render();status('Choose Save campaign before closing Studio to keep this result.');
      await view(run.i,false,report);
    }catch(e){render();status(e.message,true)}
  }
  const resume=()=>{if(!document.hidden&&api.operationPending)poll()};
  api.resumeOperation=poll;
  window.addEventListener('focus',resume);document.addEventListener('visibilitychange',resume);
  render();
  if(api.operationPending)poll();
  if(api.editingSlot!=null)status(locked()?'Restart your run to change its missions.':'Choose Replace from designer to bring your edits back into the selected mission.');
  else status(canFly?'Keep this tab open during flight. Save campaign before closing Studio.':'Desktop Mode supports editing, route planning and briefing previews.');
  return ()=>{
    disposed=true;clearTimeout(timer);dismiss?.();
    if(api.resumeOperation===poll)delete api.resumeOperation;
    window.removeEventListener('focus',resume);document.removeEventListener('visibilitychange',resume);
  };
}
