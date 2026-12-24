// One short-lived local session per launcher. Cache blocks, never hand out views into the cache.
const desk=document.querySelector('#desk'), signal=document.querySelector('#signal');
const block=1024*1024,cache=new Map();
async function get(url,format='json',options={}) {
  const r=await fetch(url,{cache:'no-store',...options});
  if(!r.ok) throw new Error(r.status===400?'The launcher rejected these changes. Check the mission and loadout.':'Cannot read this file. Open Asset Studio again from Flight Deck.');
  return r[format]();
}
function reader(kind,total){
  return async (offset,length)=>{
    if(!Number.isSafeInteger(offset)||!Number.isSafeInteger(length)||offset<0||length<0||offset+length>total)
      throw new Error('Read outside the '+kind+' archive.');
    const result=new Uint8Array(length);
    for(let at=0;at<length;){
      const i=Math.floor((offset+at)/block),key=kind+'/'+i,pos=(offset+at)%block;
      if(!cache.has(key)){
        if(cache.size>=40)cache.delete(cache.keys().next().value);
        cache.set(key,get(key,'arrayBuffer').then(buf=>new Uint8Array(buf)).catch(e=>{cache.delete(key);throw e}));
      }
      const b=await cache.get(key),n=Math.min(b.length-pos,length-at);
      if(n<=0)throw new Error('Incomplete disc sector.');
      result.set(b.subarray(pos,pos+n),at);at+=n;
    }
    return result;
  };
}
let cleanup,epoch=0;
function go(tab){if(location.hash==='#'+tab)render();else location.hash=tab}
const api={
  read:reader('iso',171974656),tre:reader('tre',8034056),
  toWorkshop(project){api.openProject=structuredClone(project);go('workshop')},
  toMap(project){api.openMap=structuredClone(project);go('maps')},
  toObject(model){api.selectedModel=model;go('objects')},
  campaigns(){go('campaigns')},
  editFlight(mission){api.designerDraft=structuredClone(mission);go('designer')},
  relay(){return get('relay.json')},
  flight(id){return get('flight/'+id)},
  async fly(data){return get('sortie','json',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})}
};
const modules={music:()=>import('./music.js'),objects:()=>import('./objects.js'),cinema:()=>import('./theatre.js'),maps:()=>import('./maps.js'),workshop:()=>import('./workshop.js'),designer:()=>import('./designer.js'),campaigns:()=>import('./campaigns.js')};
function error(e){
  const box=document.createElement('div');box.className='panel';box.setAttribute('role','alert');
  box.textContent=e.message+'  •  Check that Flight Deck is still open.';desk.replaceChildren(box);
}
async function render(){
  const seq=++epoch,key=location.hash.slice(1),tab=Object.hasOwn(modules,key)?key:'objects';
  if(typeof cleanup==='function')cleanup();cleanup=null;
  for(const a of document.querySelectorAll('#modes a'))a.setAttribute('aria-current',a.hash==='#'+tab?'page':'false');
  const root=document.createElement('div');desk.replaceChildren(root);window.scrollTo(0,0);
  try{
    const mod=await modules[tab]();
    if(epoch!==seq)return;
    const dispose=await mod.mount(root,api);
    if(epoch===seq)cleanup=dispose;
    else if(typeof dispose==='function')dispose();
  }catch(e){if(seq===epoch)error(e);console.error(e)}
}
try{
  [api.missions,api.stats,api.info]=await Promise.all(['missions.json','stats.json','info.json'].map(u=>get(u)));
  if(!api.info.canFly)document.querySelector('.session small').textContent='Desktop Mode · Save before closing';
  signal.textContent='Local disc  /  '+api.missions.length+' missions';
  window.addEventListener('hashchange',render);
  await render();
}catch(e){signal.textContent='Archive unavailable';error(e)}

// Keep instructions available to mouse and keyboard users as panels are rebuilt.
const tips={
 key:{title:'Name your flight. The CD game shows the first 14 characters.',theatre:'Pick the region first. Changing it clears the map.',new:'Start again in this region. Undo brings your previous draft back.',import:'Load a saved mission JSON, including its recordings.',save:'Download this mission and its recordings as an editable JSON file.',report:'Read the result of the last test flight.',placeModel:'Pick a model, then click the map to place it.',minus:'Zoom out. You can also press − on the map.',plus:'Zoom in. You can also press + on the map.',undo:'Reverse your last edit (Ctrl+Z).',redo:'Reapply an edit (Ctrl+Shift+Z).',model:'Change this unit without moving its marker.',team:'Set allegiance here, then check the objective.',goal:'Choose Destroy if the pilot must destroy this target, Protect if it must survive or None if it’s optional.',arrival:'Start in the air or wait for a target to be destroyed or a zone to be crossed.',pointName:'Give this zone a name you’ll recognise in orders and radio triggers.',radius:'Distance from the centre that counts as entering the zone, in metres.',x:'Metres east of the map origin. Use a negative value for west.',y:'Metres north of the map origin. Use a negative value for south.',heading:'0° faces north, 90° east, 180° south and 270° west.',speed:'Initial airspeed in metres per second.',z:'Height above sea level. Leave at least 200 m above terrain.',view:'Inspect this model in the object viewer. Your draft stays in this tab.',remove:'Remove the selected marker. Check any linked waves or radio calls.',mission:'Export the compiled mission for engine research. Save JSON to keep editing.',inventory:'Export the inventory linked to this mission.'},
 c:{new:'Start an empty campaign. Save the current one first.',sample:'Load Operation Southwind to see branching routes and the squadron ledger.',open:'Resume a campaign JSON with its flight log and stores.',save:'Download a checkpoint with every mission, recording and result.',last:'Read the previous flight report and check the next objective.',fly:'Review the next mission in the active campaign.',record:'Check 24 systems in flight. Inspect the jet yourself if a reading is missing.',autoRepair:'Charge for repairs after each flight. Unpaid jets stay grounded.',damage:'Choose the condition of the returning aircraft when no reading is available.',funds:'Starting cash in thousands of dollars. Enter 500 for $500,000.',fee:'Payment for a win in thousands of dollars.',overhead:'Cost of launching each sortie in thousands of dollars.',add:'Copy the current designer draft into a new campaign slot.',import:'Add one mission JSON saved from Mission designer.',restart:'Return to the first flight and clear this run’s log. Save a checkpoint first.',preview:'Check this mission’s map and orders without starting the flight.',edit:'Edit a copy, then choose Replace from designer to update the campaign.',success:'Choose the next flight if the pilot wins.',failure:'Choose the next flight on a loss. Pick this mission to allow a retry.',replace:'Overwrite only the selected slot with your current designer draft.',remove:'Delete this slot and review any routes that led to it.',title:'Give the entire operation a name.',start:'Select the flight that starts a fresh run.',share:'Give another pilot the missions and recordings with an empty flight log.'},
 mode:{select:'Click a marker to change its orders. Drag it to move it.',enemy:'Pick a hostile aircraft and click the map. Check its objective and arrival.',friendly:'Place an ally and select Protect if it must survive.',building:'Pick a structure and click the map. Choose Destroy to make it a target.',point:'Click to place a required fly-through zone. Adjust the radius on the right.'},
 audio:{close:'Return to the mission.',record:'Start or stop recording from your microphone. Apply the take to keep it.',play:'Listen to the current take.',import:'Choose an audio file from this device.',wav:'Download a WAV copy of this take.',clear:'Clear this take.',remove:'Remove this radio call from the mission.',preview:'Apply your edits and preview the message.',save:'Apply this to the draft. Save JSON to keep it after closing the tab.',trigger:'Choose which mission event plays the call.',text:'Write what the pilot should hear. You can also record the line.',success:'Write the report for a successful sortie.',failure:'Write the report for an unsuccessful sortie.',briefing:'Set out the orders before take-off.'},
 brief:{close:'Return to the editor.',play:'Listen to the attached voice-over.',stop:'Stop playback.',overview:'Fit the mission to the map.',region:'Show the full region.',detail:'Zoom in on the selected marker.',launch:'Send this mission to Flight Deck. Confirm the flight in the launcher.',save:'Download your progress before closing the tab.',edit:'Return to the mission draft.'},
 nav:{objects:'Compare the CD models at two resolutions.',cinema:'Browse scenes from the local game files.',maps:'Inspect or edit terrain and locations.',workshop:'Adapt an existing game mission or map.',designer:'Build your own mission from scratch.',music:'Play the original soundtrack and compare sound cards.',campaigns:'Link missions together and manage a squadron.'}
};
const interactive='button,a[href],input:not([type=hidden]),textarea,select,summary,canvas[tabindex],[role=button],[role=tab]';
function explain(el){
 if(el.hasAttribute('title'))return;
 const d=el.dataset,key=d.key||d.c||d.n||d.r||d.brief||d.mode;
 const entries=d.c?tips.c:d.key?tips.key:d.brief?tips.brief:d.r||d.n?tips.audio:el.closest('.design-tools')?tips.mode:{};
 const label=el.getAttribute('aria-label')||el.labels?.[0]?.firstChild?.textContent.trim()||el.textContent.trim().split('\n')[0].slice(0,78)||d.field||d.tool||el.placeholder||'this setting';
 const tip=entries[key]||tips.nav[el.hash?.slice(1)]||(d.slot!=null?'Select this flight to edit its success and failure routes.':el.matches('summary')?'Expand or collapse '+label:el.matches('select')?'Choose '+label:el.matches('input,textarea')?'Set '+label:el.matches('canvas')?label:el.closest('.listing')?'Select and locate '+label:label);
 if(tip){el.title=tip;el.setAttribute('aria-description',tip)}
}
function annotate(root){
 if(root.nodeType!==1)return;
 if(root.matches(interactive))explain(root);
 root.querySelectorAll(interactive).forEach(explain);
}
annotate(document.body);
new MutationObserver(list=>{for(const m of list)m.addedNodes.forEach(annotate)}).observe(document.body,{childList:true,subtree:true});

// A ROM dropped over a map or mission must not navigate away from unsaved work.
window.addEventListener('dragover',e=>{if(e.dataTransfer.types.includes('Files'))e.preventDefault()});
window.addEventListener('drop',async e=>{
 if(e.defaultPrevented)return;
 e.preventDefault();
 const files=[...e.dataTransfer.files];
 if(!files.length||!files.every(f=>/\.(rom|zip)$/i.test(f.name)))return;
 const media=desk.querySelector('[data-sound]');
 if(media){media.ondrop?.(e);return}
 const {romPanel,info}=await import('./media.js');
 const popup=document.createElement('dialog');
 popup.className='panel rom-drop';
 popup.innerHTML='<form method="dialog"><button>Close</button></form><h2>Roland music</h2><div></div>';
 document.body.append(popup);
 popup.onclose=()=>popup.remove();popup.showModal();
 await romPanel(popup.querySelector('div'),await info(),()=>{}).add(files);
});
