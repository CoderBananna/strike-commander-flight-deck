import {catalogue,groups,parse} from './score.js';
import {devices,clock,post,download,encoder,romPanel} from './media.js';
const icon={
 play:'M7 4L21 12 7 20Z',pause:'M6 4H10V20H6ZM14 4H18V20H14Z',stop:'M5 5H19V19H5Z',
 prev:'M5 5H8V19H5ZM19 5L9 12 19 19Z',next:'M16 5H19V19H16ZM5 5L15 12 5 19Z'
};
const svg=id=>'<svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor" aria-hidden="true"><path d="'+icon[id]+'"/></svg>';
export async function mount(root,api){
 root.className='music-room';
 root.innerHTML=`
 <aside class="panel music-library">
  <div class="shelf-header"><h2>Soundtrack</h2><span class="eyebrow" id="tally"></span></div>
  <input type="search" aria-label="Find music" placeholder="Search by title or filename…">
  <div class="bank-tabs" aria-label="Music library"></div>
  <div class="cue-list" aria-label="Tracks"></div>
 </aside>
 <div class="stage">
  <section class="panel receiver">
   <div class="shelf-header"><div class="eyebrow">Strike Commander &nbsp; / &nbsp; Music player</div><small>Local CD</small></div>
   <div class="display">
    <small id="cue-id"></small><h2 id="cue-title">Reading music banks…</h2>
    <canvas aria-label="Waveform of the selected track" width="1000" height="82"></canvas>
    <div class="shelf-header"><span id="source"></span><span id="elapsed">0:00</span></div>
   </div>
   <div class="transport">
    <button id="prev" aria-label="Previous track">${svg('prev')}</button>
    <button id="play" class="play-key" aria-label="Play">${svg('play')} <b>Play</b></button>
    <button id="stop" aria-label="Stop">${svg('stop')}</button>
    <button id="next" aria-label="Next track">${svg('next')}</button>
    <label><input type="checkbox" id="repeat"> Repeat</label>
    <label>Volume <input type="range" min="0" max="100" value="70" id="volume"></label>
   </div>
   <p role="status" id="listen"></p>
   <div class="eyebrow">Compare sound cards</div>
   <div class="device-tabs"></div>
   <small id="audio-help"></small>
   <div id="roms"></div>
   <div class="media-actions"><button class="btn" id="mp3" disabled>Save MP3</button><button class="btn" id="wav" disabled>Save WAV</button><small id="export-tip">Play a track first to prepare your copy.</small></div>
   <small class="export-help"></small>
  </section>
  <details class="panel liners"><summary>Track notes &amp; credits</summary>
   <p>We've used <a href="https://www.youtube.com/watch?v=1Rn_uXZdNOA" target="_blank" rel="noreferrer">Pekka Leppaluoto’s track list</a> to put names to the files. We've kept his question marks and the S and F labels. Loop parts and numbered combat cues have descriptive labels where no title was given.</p>
   <p>The CD contains an extra combat entry. Gameflow 97 and 98 contain no notes. In flight, the game picks and repeats sections as things happen. Here you can listen to one section at a time. The timing, mix and instrument settings may differ from the game.</p>
   <p>Flight music by Nenad Vugrinec and Dana Glover. Cinematics by Dana Glover, Marc Schaefgen and Randy Buck. Options by Nenad Vugrinec. Additional music by Martin Galway. NIM Dynamic Audio System by Nenad Vugrinec and Martin Galway.</p>
   <p>Playback runs locally using Munt and Nuked OPL3. The AdLib preview uses the game's FM patches with simplified voice allocation. See the included synth source archive for credits and licences.</p>
  </details>
 </div>`;
 const $=s=>root.querySelector(s),list=$('.cue-list'),filter=$('input[type=search]'),status=$('#listen');
 const audio=new Audio(),scrub=document.createElement('input');
 scrub.type='range';scrub.min=0;scrub.max=1;scrub.step=.01;scrub.value=0;scrub.disabled=true;
 scrub.setAttribute('aria-label','Seek in track');$('canvas').after(scrub);
 let info=await (await fetch('synth.json',{cache:'no-store'})).json();
 let model=info[info.selected]?info.selected:'adlib',bank=-1,track,tracks=[],matches=[],blob,worker,dead=false,serial=0,pending=0,loading=false;
 let readyAudio,canEncode=false,exporting=false;
 const banks=new Map();
 $('#roms').parentElement.dataset.sound='';
 const roms=romPanel($('#roms'),info,async key=>{if(!dead){soundTitles();await change(key)}});
 function exportState(){
  $('#mp3').disabled=!blob||!canEncode||exporting;$('#wav').disabled=!blob;
  $('#export-tip').textContent=exporting?'Saving MP3…':blob?'For personal use · '+devices[model]:'Play a track first to prepare your copy.';
 }
 encoder($('#mp3'),$('.export-help')).then(ok=>{canEncode=ok;exportState()});
 async function save(mp3){
  if(!blob)return;
  const file='Strike Commander - '+track.title+' - '+devices[model]+' - '+track.file;
  try{
   const source=readyAudio;
   if(!mp3)return download(source,file+'.wav');
   exporting=true;exportState();
   download(await (await post('mp3',source)).blob(),file+'.mp3');
  }catch(e){status.textContent=e.message}
  finally{exporting=false;exportState()}
 }
 $('#mp3').onclick=()=>save(true);$('#wav').onclick=()=>save(false);
 function available(key){return key==='adlib'||!!info[key]}
 function button(parent,label,click){
  const b=document.createElement('button');b.textContent=label;b.onclick=click;parent.append(b);return b;
 }
 function controls(){
  exportState();
  const label=loading?'Cancel':audio.paused?'Play':'Pause';
  $('#play').setAttribute('aria-label',label);$('#play').title=label;
  $('#play').innerHTML=svg(loading?'stop':audio.paused?'play':'pause')+' <b>'+label+'</b>';
  $('#play').disabled=!track||track.empty;
  $('#prev').disabled=$('#next').disabled=!matches.some(t=>!t.empty);
 }
 function timeline(){
  const t=audio.currentTime||0;
  const end=Number.isFinite(audio.duration)?audio.duration:track?.length||0;
  scrub.max=end||1;scrub.value=t;scrub.disabled=!blob;
  $('#elapsed').textContent=clock(t)+' / '+clock(end);
 }
 function draw(wav){
  const canvas=$('canvas'),c=canvas.getContext('2d'),a=wav&&new Int16Array(wav,44);
  c.clearRect(0,0,1000,82);c.fillStyle='#23515a';c.fillRect(0,40,1000,2);
  if(!a)return;
  c.fillStyle='#84e9ce';
  for(let x=0;x<250;x++){
   let peak=0;
   for(let i=Math.floor(x*a.length/250);i<(x+1)*a.length/250;i+=11)peak=Math.max(peak,Math.abs(a[i]));
   let h=39*Math.sqrt(peak/32768);c.fillRect(x*4,41-h,3,2*h);
  }
 }
 function stop(){
  serial++;worker?.terminate();worker=null;loading=false;pending=0;
  audio.pause();audio.removeAttribute('src');audio.load();
  if(blob)URL.revokeObjectURL(blob);blob=null;readyAudio=null;draw();timeline();controls();
  status.textContent='Choose a track or press Play.';
 }
 function fail(e){stop();status.textContent=e.message||'Could not play this track.'}
 function resume(){audio.play().catch(e=>{if(!dead&&e.name!=='AbortError')status.textContent='Ready. Press Play to listen.'})}
 function play(t,at=0,auto=true){
  stop();track=t;pending=at;heading();highlight();
  if(t.empty){status.textContent='This entry contains no notes.';return}
  const id=serial;
  loading=true;controls();status.textContent='Preparing '+t.file+'…';
  worker=new Worker(new URL('./player.js',import.meta.url),{type:'module'});
  worker.onerror=()=>{if(id===serial)fail(Error('The music worker could not start. Try a current browser.'))};
  worker.onmessage=({data})=>{
   if(id!==serial||dead)return;
   if(data.error){fail(Error(data.error));return}
   if(!data.wav){status.textContent='Preparing '+t.file+'  ·  '+Math.round(data.progress*100)+'%';return}
   worker.terminate();worker=null;loading=false;
   draw(data.wav);readyAudio=new Blob([data.wav],{type:'audio/wav'});blob=URL.createObjectURL(readyAudio);audio.src=blob;
   audio.onloadedmetadata=()=>{if(id===serial){
    audio.currentTime=Math.min(Math.max(0,at),Math.max(0,audio.duration-.1));timeline();
    status.textContent=auto?'Playing '+t.file:'Ready. Press Play to listen.';
    if(auto)resume();
   }};
   controls();
  };
  worker.postMessage({model,bytes:t.bytes.slice(),patch:banks.get(model==='adlib').patch});
 }
 function heading(){
  $('#cue-id').textContent=groups[track.group]+'   /   '+track.bank+'   /   '+track.file;
  $('#cue-title').textContent=track.title;$('#source').textContent=devices[model]+(info[model]?'  ·  v'+info[model]:'');
  timeline();controls();
 }
 function highlight(){
  for(const b of list.children)b.setAttribute('aria-pressed',String(b.dataset.id===track.id));
 }
 function show(){
  const normal=s=>s.toLowerCase().replace(/[’']/g,'');
  const q=normal(filter.value.trim());
  matches=tracks.filter(t=>(bank<0||bank===t.group)&&normal([t.title,t.file,t.bank,groups[t.group]].join(' ')).includes(q));
  const pos=list.scrollTop;list.replaceChildren();
  for(const t of matches){
   const b=button(list,'',()=>play(t));b.dataset.id=t.id;b.title=t.bank+' / '+t.file+' · '+t.title;
   for(const name of [t.title,t.file,t.empty?'Silent':clock(t.length)]){
    const span=document.createElement('span');span.textContent=name;b.append(span);
   }
  }
  if(!matches.length)list.textContent='No tracks match that search.';
  $('#tally').textContent=matches.length+' entries';highlight();list.scrollTop=pos;controls();
 }
 function step(delta){
  const rows=matches.filter(t=>!t.empty);if(!rows.length)return;
  const i=rows.indexOf(track);
  play(rows[i<0?(delta===1?0:rows.length-1):(i+delta+rows.length)%rows.length]);
  list.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest'});
 }
 async function change(key){
  const was=!!blob||loading,go=loading||!audio.paused,pos=loading?pending:audio.currentTime||0;
  const current=track?.id||'0-23';
  stop();const id=serial,fm=key==='adlib';
  if(!banks.has(fm)){
   const data=await catalogue(api,fm);
   for(const t of data.tracks){
    const {ticks,events}=parse(t.bytes);
    t.length=ticks/120+1.5;t.empty=!events.some(e=>e[1]>>4===9&&e[3]);
   }
   banks.set(fm,data);
  }
  if(dead||id!==serial)return;
  model=key;tracks=banks.get(fm).tracks;
  track=tracks.find(t=>t.id===current)||tracks[0];heading();show();
  for(const el of $('.device-tabs').children)el.setAttribute('aria-pressed',String(el.dataset.key===key));
  if(was)play(track,pos,go);
 }
 function soundTitles(){
  $('.device-tabs').replaceChildren();
  for(const [key,name] of Object.entries(devices)){
   const b=button($('.device-tabs'),name,()=>available(key)?change(key).catch(fail):roms.missing(key));b.dataset.key=key;
   b.title=available(key)?'Hear this track on '+name:'Add your '+name+' ROMs';
   if(!available(key))b.textContent+='  +';
  }
  $('#audio-help').textContent=info.mt32&&info.cm32l?'Switch sound cards to hear the same passage. Your game setting stays as it was.':'AdLib is ready. Add your own ROMs to hear a missing Roland.';
 }
 soundTitles();
 ['All',...groups].forEach((label,i)=>{
  const b=button($('.bank-tabs'),label,()=>{bank=i-1;for(const el of b.parentElement.children)el.setAttribute('aria-pressed',String(b===el));show();list.scrollTop=0});
  b.setAttribute('aria-pressed',String(!i));
 });
 filter.oninput=()=>{show();list.scrollTop=0};
 $('#prev').onclick=()=>step(-1);$('#next').onclick=()=>step(1);
 $('#stop').onclick=stop;
 $('#play').onclick=()=>{if(loading)stop();else if(!blob)play(track);else if(audio.paused)resume();else audio.pause()};
 scrub.oninput=()=>{if(blob)audio.currentTime=Number(scrub.value)};
 audio.volume=.7;$('#volume').oninput=e=>audio.volume=Number(e.target.value)/100;
 $('#repeat').onchange=e=>audio.loop=e.target.checked;
 audio.ontimeupdate=timeline;audio.onplay=()=>{status.textContent='Playing '+track.file;controls()};
 audio.onpause=()=>{if(blob)status.textContent=audio.ended?'Finished.':'Paused.';controls()};
 audio.onerror=()=>{if(blob&&audio.error)fail(Error('Your browser could not open the local audio.'))};
 await change(model);
 const now=list.querySelector('[aria-pressed=true]');
 if(now)list.scrollTop=now.offsetTop-list.firstElementChild.offsetTop-Math.floor(list.clientHeight/now.offsetHeight/2)*now.offsetHeight;
 return ()=>{dead=true;stop()};
}
