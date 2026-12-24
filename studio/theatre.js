import {clock,devices,post,download,romPanel,info,encoder} from './media.js';
import {inspect,poster} from './cinema.js';
const films=[
 [1,'Opening dogfight'],[2,'Behind bars'],[3,'Airfield under fire'],[5,'Night patrol'],
 [12,'Istanbul airport'],[14,'Runway and hangar'],[15,'Air intercept'],[16,'By candlelight'],
 [17,'Scramble'],[20,'Bailout'],[33,'The memorial'],[34,'Under the stars'],[36,'Sunset at the base'],
 [101,'Flight at sunset'],[102,'Valley flight'],[103,'Six months later']
];
function key(n){return n>100?'TO1MID'+(n-100):n===33||n===34?'MIDGAMES':'MID'+n}

// 32-bit little-endian words. Every hundredth change is a full picture.
// Frames are indexed by the emulated stereo sample count, never by wall time.
export function decode(bytes){
 const data=new Uint32Array(bytes),end=4+data[1]/4,rate=data[2],count=data[3],index=[];
 if(data[0]!==0x38434446||!Number.isInteger(end)||rate!==44100||!count||count+end!==data.length)throw Error('Incomplete film.');
 for(let i=4;i<end;){
  const t=data[i],next=i+2+data[i+1];i+=2;
  if(t>count||t<(index.at(-1)?.t||0)||next>end||next===i)throw Error('Invalid film clock.');
  index.push({t,i,next});
  while(i<next){
   const run=data[i++],len=run>>>16;
   if(!len||len+(run&65535)>64000||i+len>next)throw Error('Invalid picture.');
   i+=len;
  }
 }
 if(!index.length)throw Error('No pictures in this film.');
 const header=new DataView(new ArrayBuffer(44));
 for(const [offset,s] of [[0,'RIFF'],[8,'WAVEfmt '],[36,'data']])for(let i=0;i<s.length;i++)header.setUint8(offset+i,s.charCodeAt(i));
 for(const [offset,n] of [[4,36+count*4],[16,16],[20,131073],[24,rate],[28,rate*4],[32,1048580],[40,count*4]])header.setUint32(offset,n,true);
 const audio=new Blob([header,data.subarray(end)],{type:'audio/wav'});
 const pixels=new Uint32Array(64000);let current=-2;
 function paint(time,ctx,img){
  let lo=0,hi=index.length;
  while(lo<hi){const m=(lo+hi)>>1;if(index[m].t<=time*rate)lo=m+1;else hi=m}
  const target=lo-1;if(target===current)return;
  if(target<0){pixels.fill(0xff000000);current=-1}
  else{
   if(target<current||current<0||target-current>100)current=Math.floor(target/100)*100-1;
   while(current<target){
    let {i,next}=index[++current];
    while(i<next){
     const run=data[i++],x=run&65535,len=run>>>16;
     pixels.set(data.subarray(i,i+len),x);i+=len;
    }
   }
  }
  const dst=img.data;
  for(let i=0,j=0;i<64000;i++){
   const c=pixels[i];dst[j++]=(c>>>16)&255;dst[j++]=(c>>>8)&255;dst[j++]=c&255;dst[j++]=255;
  }
  ctx.putImageData(img,0,0);
 }
 return {paint,audio,duration:count/rate,frames:index.length};
}
export async function mount(root,api){
 root.innerHTML=`<div class="workspace films">
  <aside class="rail"><div class="eyebrow">Cinema &nbsp; / &nbsp; 16 films</div>
   <div class="film-list" aria-label="Choose a film"></div>
   <small>Includes campaign spoilers and flashing scenes.</small>
  </aside>
  <section class="panel projection" data-sound>
   <header><div><div class="eyebrow" data-reel></div><h2></h2></div>
   <button class="btn" data-export disabled title="Save a personal copy with the selected soundtrack">Save MP4</button></header>
   <div class="projection-room">
    <div class="glass"><canvas width="320" height="200" tabindex="0" title="Click or press Space to play. Arrow keys skip five seconds."></canvas>
     <button class="film-go">▶ &nbsp; Play film</button></div>
    <div class="toolbar film-controls">
     <button class="primary" data-toggle>Play</button><button data-stop title="Return to the beginning">Stop</button>
     <input data-seek type="range" min="0" max="1" value="0" step="0.01" aria-label="Seek in film" disabled>
     <output>0:00</output><input data-volume type="range" min="0" max="100" value="70" aria-label="Film volume" title="Volume">
     <button data-full title="Full screen" aria-label="Full screen">⛶</button>
    </div>
   </div>
   <div data-status role="status"></div>
   <div class="toolbar film-cards"><span class="eyebrow">Music</span></div>
   <small class="export-help"></small><div data-roms></div>
  </section>
 </div>
 <details class="panel inspection"><summary>Inspect the artwork, recordings and script cards</summary>
  <p class="muted">These are the individual layers the game uses to build each scene. The backdrops, colours and silent montages here are previews. Use the film player above for the original sequence.</p>
  <div data-inside></div>
 </details>`;
 const $=q=>root.querySelector(q),ctx=$('canvas').getContext('2d'),img=ctx.createImageData(320,200);
 const status=$('[data-status]'),go=$('.film-go'),toggle=$('[data-toggle]'),seek=$('[data-seek]'),save=$('[data-export]');
 const audio=new Audio(),box=$('.inspection'),inner=$('[data-inside]');
 const hw=await info();let model=hw[hw.selected]?hw.selected:'adlib',scene=1,title,film,url,ended=false,raf,progress;
 let canSave=false,exporting=false,cleanup,serial=0,generation=0,loading=false;
 const roms=romPanel($('[data-roms]'),hw,choose);
 function cards(){
  const row=$('.film-cards');row.replaceChildren(row.firstElementChild);
  for(const [k,name] of Object.entries(devices)){
   const b=document.createElement('button');b.dataset.key=k;
   const missing=k!=='adlib'&&!hw[k];
   b.textContent=name+(missing?'  +':hw[k]?'  v'+hw[k]:'');b.setAttribute('aria-pressed',String(model===k));
   b.title=missing?'Add a control and PCM pair':'Use '+name+' for this film. The game setting stays as it was.';
   b.onclick=()=>missing?roms.missing(k):choose(k);row.append(b);
  }
 }
 function choose(k){
  cards();if(ended||k===model)return;
  model=k;cards();select(scene);
  status.textContent='Press Play to start the film with '+devices[k]+'.';
 }
 function controls(){
  go.hidden=!!film||loading;toggle.textContent=loading?'Preparing…':audio.paused?'Play':'Pause';
  toggle.disabled=loading;save.disabled=loading||exporting||!canSave;
  $('[data-stop]').disabled=!film;seek.disabled=!film;
  for(const b of root.querySelectorAll('.film-list button,.film-cards button'))b.disabled=loading||exporting;
 }
 function draw(){
  cancelAnimationFrame(raf);
  if(!film||ended)return;
  film.paint(audio.currentTime,ctx,img);
  seek.value=audio.currentTime;$('output').textContent=clock(audio.currentTime)+' / '+clock(film.duration);
  if(!audio.paused)raf=requestAnimationFrame(draw);
 }
 function clear(){
  serial++;clearInterval(progress);cancelAnimationFrame(raf);
  audio.pause();audio.removeAttribute('src');audio.load();
  if(url)URL.revokeObjectURL(url);url=film=null;loading=false;
  seek.value=0;$('output').textContent='0:00';
 }
 async function select(n){
  clear();box.open=false;scene=n;title=films.find(f=>f[0]===n)[1];
  const id=serial;
  for(const row of root.querySelectorAll('[data-id]'))row.setAttribute('aria-pressed',String(+row.dataset.id===scene));
  $('h2').textContent=title;$('[data-reel]').textContent=scene>100?'Tactical Operations':'Strike Commander';
  status.textContent='Press Play to prepare the film from your CD. Allow about 5 to 40 seconds on the first run.';
  controls();ctx.clearRect(0,0,320,200);
  try{const still=await poster(api,key(n),n);if(id===serial&&!film&&!ended){img.data.set(still);ctx.putImageData(img,0,0)}}catch{}
 }
 const route=()=>scene+'/'+model;
 async function play(){
  if(loading||ended||exporting)return;
  if(!audio.paused){audio.pause();return}
  box.open=false;
  const id=serial;
  if(!film){
   loading=true;controls();
   room.scrollIntoView({block:'nearest'});
   const started=Date.now();
   const note=()=>{status.textContent='Preparing '+title+' with '+devices[model]+'…  '+clock((Date.now()-started)/1000)};
   note();progress=setInterval(note,500);
   try{
    const bytes=await (await post('movie/'+route())).arrayBuffer();
    if(id!==serial||ended)return;
    film=decode(bytes);url=URL.createObjectURL(film.audio);
    seek.max=film.duration;audio.src=url;
   }catch(e){if(id===serial)status.textContent=e.message;return}
   finally{if(id===serial){loading=false;clearInterval(progress);controls()}}
  }
  try{await audio.play()}catch{if(!ended&&id===serial)status.textContent='Ready. Press Play to watch.'}
 }
 audio.volume=.7;audio.onplay=()=>{controls();draw();status.textContent=scene===102?'Valley flight · Both Rolands gave the same mono mix in this scene.':devices[model]+'  ·  Original CD soundtrack'};
 audio.onpause=()=>{controls();draw()};audio.onseeked=draw;
 audio.onended=()=>{controls();draw();status.textContent='End of film. Press Play to watch again.'};
 seek.oninput=()=>{audio.currentTime=+seek.value;draw()};
 $('[data-volume]').oninput=e=>audio.volume=+e.target.value/100;
 toggle.onclick=go.onclick=$('canvas').onclick=play;
 $('[data-stop]').onclick=()=>{audio.pause();audio.currentTime=0;draw()};
 const room=$('.projection-room');
 room.onkeydown=e=>{
  if(e.target.tagName==='INPUT'||e.target.tagName==='BUTTON')return;
  if(e.code==='Space'){e.preventDefault();play()}
  if(film&&['ArrowLeft','ArrowRight'].includes(e.code)){e.preventDefault();audio.currentTime+=e.code==='ArrowRight'?5:-5}
 };
 $('[data-full]').hidden=!document.fullscreenEnabled;
 $('[data-full]').onclick=()=>document.fullscreenElement?document.exitFullscreen():room.requestFullscreen();
 const list=$('.film-list');
 for(const [n,name] of films){
  if(n===1||n===101){
   const head=document.createElement('strong');head.textContent=n===1?'Strike Commander':'Tactical Operations';list.append(head);
  }
  const row=document.createElement('button');row.dataset.id=n;
  row.innerHTML='<span>'+String(n%100).padStart(2,'0')+'</span>'+name;
  row.onclick=()=>select(n);list.append(row);
 }
 box.ontoggle=async()=>{
  const id=++generation;cleanup?.();cleanup=null;inner.replaceChildren();
  if(!box.open||ended)return;
  audio.pause();inner.textContent='Reading the artwork…';
  try{
   const dispose=await inspect(inner,api,key(scene),scene);
   if(ended||id!==generation)dispose();else cleanup=dispose;
  }catch(e){if(id===generation)inner.textContent=e.message}
 };
 save.onclick=async()=>{
  if(exporting||loading)return;
  exporting=true;controls();audio.pause();status.textContent='Preparing your MP4 with '+devices[model]+'…';
  const name=title+' - '+devices[model]+'.mp4';
  try{
   const result=await (await post('mp4/'+route())).blob();
   if(!ended){download(result,name);status.textContent='Saved '+name+' for personal use.'}
  }catch(e){status.textContent=e.message}finally{exporting=false;controls()}
 };
 cards();select(1);
 encoder(save,$('.export-help')).then(ok=>{canSave=ok;controls()});
 return ()=>{ended=true;clear();generation++;cleanup?.()};
}
