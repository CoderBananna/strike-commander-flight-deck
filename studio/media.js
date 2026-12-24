// Local media helpers shared by Music and Cinema. Files never leave the
// loopback session. The launcher checks the actual ROM contents and pairing.
export const devices={adlib:'AdLib',mt32:'MT-32',cm32l:'CM-32L'};
export const clock=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
export async function post(route,body=new Uint8Array(0)){
 const r=await fetch(route,{method:'POST',headers:{'Content-Type':'application/octet-stream'},body});
 if(r.status===409)throw Error('Studio is still preparing another file. Give it a moment, then try again.');
 if(!r.ok)throw Error(route==='roms'?'Couldn’t verify that pair. Choose both ROMs together or one ZIP. Check the filenames below.':
  route.startsWith('movie/')?'Couldn’t prepare the film. Check the complete Flight Deck folder, original CD files and free space. On Linux, check Proton is installed.':
  'Export failed. Check FFmpeg is installed with the required encoder, and try again.');
 return r;
}
export function download(blob,name){
 const link=document.createElement('a');link.href=URL.createObjectURL(blob);
 link.download=name.replace(/[^a-zA-Z0-9 ._-]/g,'_');link.click();
 setTimeout(()=>URL.revokeObjectURL(link.href),30000);
}
export const info=()=>fetch('synth.json',{cache:'no-store'}).then(r=>r.json());
// Music and Cinema can both be open in one Studio. Share the request
// and refresh both buttons without reloading a prepared film or track.
let installing;
export async function encoder(kind,help,changed){
 let state;
 try{
  const r=await fetch('media.json',{cache:'no-store'});
  if(!r.ok)throw Error();
  state=await r.json();
 }catch{
  help.textContent='Couldn’t check media exports. Reopen Asset Studio from Flight Deck.';
  return;
 }
 if(!help.isConnected)return;
 const update=(status,success=false)=>{
  const ready=!!(status[kind]??status.encoder);
  changed(ready);
  if(ready)help.textContent=success?'MP3 and MP4 exports are ready.':'';
  return ready;
 };
 if(update(state))return;
 if(!state.available){
  help.textContent='For '+kind.toUpperCase()+' export, install FFmpeg for your system and reopen Flight Deck. Playback works without it.';
  return;
 }
 const add=document.createElement('button'),note=document.createElement('span');
 add.type='button';add.className='btn';add.textContent='Enable media exports';
 note.textContent='Download FFmpeg ('+state.mb+' MB) into Flight Deck for MP3 and MP4. Playback works without it.';
 add.title=state.provider+'. No changes to your system settings.';
 help.setAttribute('role','status');help.replaceChildren(add,note);
 async function follow(){
  add.disabled=true;note.textContent='Downloading and checking FFmpeg ('+state.mb+' MB)…';
  try{
   const result=await installing;
   if(help.isConnected&&!update(result,true))throw Error();
  }catch{
   add.disabled=false;add.textContent='Try again';
   note.textContent='Couldn’t set up FFmpeg. Check your connection, free space and write access to the Flight Deck folder. Playback still works.';
  }
 }
 add.onclick=()=>{
  if(!installing){
   installing=post('enable-exports').then(r=>r.json()).finally(()=>{installing=null});
   document.querySelectorAll('.export-help').forEach(el=>el.dispatchEvent(new Event('flight-deck-exports')));
  }else follow();
 };
 help.addEventListener('flight-deck-exports',()=>{if(help.isConnected)follow()});
 if(installing)follow();
}
export function romPanel(host,source,onChange){
 host.classList.add('rom-panel');
 host.innerHTML=`<div class="rom-line"><button type="button" class="btn" data-add>Add ROMs…</button>
  <span class="rom-tip">Drop a ZIP or both .ROM files here</span><button type="button" class="rom-guide">Which files?</button>
  <input hidden type="file" multiple accept=".zip,.rom"></div>
  <div class="rom-notice" role="status"></div>
  <details><summary>Roland setup &amp; filenames</summary>
   <p><strong>AdLib works straight away.</strong> To hear a Roland, use your own matching control and PCM files. The control ROM runs the synth. The PCM ROM holds its sounds.</p>
   <table><thead><tr><th>Module</th><th>Control</th><th>PCM</th></tr></thead><tbody>
   <tr><th>MT-32</th><td>MT32_CONTROL.ROM</td><td>MT32_PCM.ROM</td></tr>
   <tr><th>CM-32L</th><td>CM32L_CONTROL.ROM</td><td>CM32L_PCM.ROM</td></tr></tbody></table>
   <p>Drop the pair together, or one ZIP containing either or both pairs (up to 32 MB). Versioned .ROM filenames are fine. Flight Deck checks the contents and saves local copies with the names above. A working pair stays in place.</p>
   <p>On Windows they go in the launcher's Roland folder. The test profile keeps its own copy. On SteamOS they're in SC-Deck/profile/Roland. Choose your card here to listen, or on the launch screen for the game.</p>
  </details>`;
 const input=host.querySelector('input'),notice=host.querySelector('.rom-notice'),guide=host.querySelector('details');
 let busy=false,wanted=null;
 function tell(text,bad=false){notice.textContent=text;notice.classList.toggle('warn',bad)}
 function missing(key){
  wanted=key;tell('Add your '+devices[key]+' control and PCM ROMs first. You can keep using AdLib.',true);
  guide.open=true;host.scrollIntoView({block:'nearest'});
 }
 async function add(files){
  if(!files.length||busy)return;
  busy=true;tell('Checking your files…');
  try{
   const chunks=[new Uint8Array([70,68,82,49,files.length])];
   if(files.length>32)throw Error('Choose up to 32 files or one ZIP.');
   for(const file of files){
    const zip=/\.zip$/i.test(file.name);
    if(!file.size||file.size>(zip?33554432:1048576)||!(zip?files.length===1:/\.rom$/i.test(file.name)))throw Error('Choose a single ZIP up to 32 MB or select both .ROM files together.');
    const head=new Uint8Array(5);head[0]=+zip;new DataView(head.buffer).setUint32(1,file.size,true);
    chunks.push(head,file);
   }
   const {imported}=await (await post('roms',new Blob(chunks))).json();
   Object.assign(source,await info());guide.open=false;
   tell('Ready here and in Flight Deck · '+['mt32','cm32l'].filter(k=>source[k]).map(k=>devices[k]+' v'+source[k]).join('  /  '));
   const next=wanted&&source[wanted]?wanted:imported;
   wanted=null;await onChange(next);
  }catch(e){tell(e.message,true);guide.open=true}
  finally{input.value='';busy=false}
 }
 host.querySelector('[data-add]').onclick=()=>input.click();
 host.querySelector('.rom-guide').onclick=()=>{guide.open=!guide.open;if(guide.open)guide.scrollIntoView({block:'nearest'})};
 input.onchange=()=>add([...input.files]);
 const scope=host.closest('[data-sound]')||host;
 scope.ondragover=e=>{if(e.dataTransfer.types.includes('Files')){e.preventDefault();host.classList.add('drag')}};
 scope.ondragleave=e=>{if(!scope.contains(e.relatedTarget))host.classList.remove('drag')};
 scope.ondrop=e=>{e.preventDefault();host.classList.remove('drag');add([...e.dataTransfer.files])};
 return {missing,add};
}
