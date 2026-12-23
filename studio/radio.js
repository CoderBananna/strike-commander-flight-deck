// Studio radio. Microphone data stays in this tab until the author chooses
// to save the project or requests a flight from the local launcher.
const RATE=11111;
const key=t=>t.event+':'+t.index;
function waveform(bytes){
  const length=bytes.length,b=new Uint8Array(44+length+(length&1)),v=new DataView(b.buffer);
  const str=(i,s)=>b.set(new TextEncoder().encode(s),i);
  const word=(i,n)=>v.setUint16(i,n,true),long=(i,n)=>v.setUint32(i,n,true);
  str(0,'RIFF');long(4,b.length-8);str(8,'WAVEfmt ');long(16,16);word(20,1);word(22,1);
  long(24,RATE);long(28,RATE);word(32,1);word(34,8);str(36,'data');long(40,length);
  b.set(bytes,44);return b;
}
async function convert(blob,recorded,narrating=false){
  const maxMB=narrating?24:6,maximum=RATE*(narrating?60:5);
  if(!blob.size||blob.size>maxMB*1024*1024)throw Error('Choose an audio file up to '+maxMB+' MB.');
  const reader=new OfflineAudioContext(1,1,RATE);
  let clip;
  try{clip=await reader.decodeAudioData(await blob.arrayBuffer())}
  catch{throw Error('Could not decode this take. Try a WAV file or record it again.')}
  if(!recorded&&clip.length>maximum+(narrating?0:166))
    throw Error(narrating?'That recording exceeds 60 seconds. Trim it before importing.':'That clip exceeds five seconds. Trim it before importing.');
  if(clip.length<Math.round(RATE*.2))throw Error('Record at least 0.2 seconds of speech.');
  const size=Math.min(clip.length,maximum),mix=new OfflineAudioContext(1,size,RATE);
  const source=mix.createBufferSource();source.buffer=clip;
  const high=mix.createBiquadFilter(),low=mix.createBiquadFilter();
  high.type='highpass';high.frequency.value=narrating?90:235;low.type='lowpass';low.frequency.value=narrating?4900:3700;
  source.connect(high).connect(low).connect(mix.destination);source.start();
  const data=(await mix.startRendering()).getChannelData(0),out=new Uint8Array(size);
  let peak=0,power=0;
  for(const x of data){peak=Math.max(peak,Math.abs(x));power+=x*x}
  if(!Number.isFinite(peak)||peak<.002)throw Error('No voice detected. Check your input device and try again.');
  const gain=Math.min(20,2/peak,.24/Math.sqrt(power/size));
  for(let i=0;i<size;i++){
    const fade=Math.min(i/80,(size-1-i)/80,1);
    out[i]=Math.round(128+121*fade*Math.tanh(data[i]*gain));
  }
  return out;
}
const stages=['briefing','success','failure'];
const narrationForm=`
    <div class="design-heading">
      <span class="eyebrow">Strike Base &nbsp; / &nbsp; Narration</span>
      <button type="button" data-n="close">Close</button>
    </div>
    <h2 id="narrationHeading">Briefing &amp; debriefing</h2>
    <p class="muted">Type the message, add a recording or do both. You can edit all three tabs before you apply your changes.</p>
    <div class="radio-tabs" data-n="tabs" role="group" aria-label="Mission message">
      <button type="button" data-n="briefing">Briefing</button>
      <button type="button" data-n="success">Success</button>
      <button type="button" data-n="failure">Failure</button>
    </div>
    <div class="narration-body">
      <div class="design-heading">
        <label for="narrationText" data-n="label"></label>
        <span data-n="count"></span>
      </div>
      <textarea id="narrationText" rows="5" maxlength="4800" data-n="text" autocomplete="off"></textarea>
      <div class="radio-monitor">
        <div><span data-n="light">STANDBY</span><span data-n="time">0.0 / 60.0 s</span></div>
        <canvas width="1040" height="142" data-n="scope" aria-label="Narration waveform"></canvas>
        <div><span>11 kHz · MONO</span><span>STRIKE BASE &nbsp; ▸ &nbsp; F-16</span></div>
      </div>
      <div class="toolbar">
        <button type="button" data-n="record">● Record</button>
        <button type="button" data-n="play">▶ Play</button>
        <button type="button" data-n="import">Import audio</button>
        <button type="button" data-n="wav">Save WAV</button>
        <input type="file" accept="audio/*,.wav,.mp3,.ogg" data-n="file" hidden>
      </div>
      <div class="radio-notice" role="status" data-n="note"></div>
      <small>Record up to 60 seconds per message with your microphone or import a clip up to 24 MB. Audio stays on this device until you share the mission JSON, which includes your recordings.</small>
      <div class="toolbar narration-clear">
        <button type="button" data-n="clear">Clear script</button>
        <button type="button" data-n="remove">Remove audio</button>
      </div>
    </div>
    <div class="radio-footer">
      <button type="button" data-n="preview">Apply &amp; preview</button>
      <button type="button" data-n="save" class="primary">Apply</button>
    </div>`;

// The two editors share microphone and audio handling. They keep their
// markup and staging separate so radio calls stay tied to mission triggers.
function panel(host,download,apply,narrating){
  const modal=document.createElement('dialog'),seconds=narrating?60:5;
  modal.className=narrating?'narration-panel':'radio-panel';
  modal.setAttribute('aria-labelledby',narrating?'narrationHeading':'radioHeading');
  modal.innerHTML=narrating?narrationForm:`
    <div class="design-heading"><span class="eyebrow">Strike Base &nbsp; / &nbsp; Communications</span><button data-r="close" aria-label="Close radio editor">Close</button></div>
    <h2 id="radioHeading">Radio calls</h2>
    <p class="muted">Play a radio call when the pilot destroys a target or enters a zone.</p>
    <div class="radio-tabs" data-r="tabs"></div>
    <div data-r="body" class="radio-body">
      <label>Trigger<select data-r="trigger"></select></label>
      <label>Call text<input data-r="text" type="text" maxlength="40" placeholder="Enter the line you want to record" autocomplete="off"></label>
      <div class="radio-monitor">
        <div><span data-r="light">STANDBY</span><span data-r="time">0.0 / 5.0 s</span></div>
        <canvas width="1040" height="142" data-r="scope" aria-label="Recording waveform"></canvas>
        <div><span>11 kHz · MONO</span><span>STRIKE BASE &nbsp; ▸ &nbsp; F-16</span></div>
      </div>
      <div class="toolbar">
        <button data-r="record">● Record</button>
        <button data-r="play">▶ Preview</button>
        <button data-r="import">Import audio</button>
        <button data-r="wav">Save WAV</button>
        <input type="file" accept="audio/*,.wav,.mp3,.ogg" data-r="file" hidden>
      </div>
    </div>
    <div class="radio-notice" role="status" data-r="note"></div>
    <small>Your microphone records up to five seconds per call. Audio stays on this device. Anyone you give the mission JSON to can hear the calls.</small>
    <div class="radio-footer">
      <button data-r="remove">Remove call</button>
      <button data-r="save" class="primary">Apply call</button>
    </div>`;
  host.append(modal);
  const attr=narrating?'n':'r';
  const ui=Object.fromEntries([...modal.querySelectorAll('[data-'+attr+']')].map(e=>[e.dataset[attr],e]));
  const ctx=ui.scope.getContext('2d'),audio=new Audio();
  let calls,events,index,bytes,url,dirty,mode='idle',sequence=0,stream,recorder,device,timer,raf;
  let messages,stage,onApply,onPreview,disposed=false;
  function encode(data){
    let raw='';
    for(let i=0;i<data.length;i+=16384)raw+=String.fromCharCode(...data.subarray(i,i+16384));
    return btoa(raw);
  }
  function decode(pcm){
    if(!pcm)return null;
    const raw=atob(pcm),data=new Uint8Array(raw.length);
    for(let i=0;i<data.length;i++)data[i]=raw.charCodeAt(i);
    return data;
  }
  function note(s,warn=false){ui.note.textContent=s;ui.note.classList.toggle('design-warning',warn)}
  function graph(arr,fraction=0,live=false){
    const w=ui.scope.width,h=ui.scope.height;
    ctx.clearRect(0,0,w,h);ctx.fillStyle='#1e394b';ctx.fillRect(0,h/2,w,2);
    for(let i=1;i<20;i++)ctx.fillRect(i*w/20,0,1,h);
    if(!arr)return;
    for(let x=0;x<w;x+=5){
      let level=0;
      for(let k=Math.floor(x*arr.length/w);k<(x+5)*arr.length/w;k++)level=Math.max(level,Math.abs(arr[k]-128));
      const height=Math.max(1,level*h/255);
      ctx.fillStyle=live?'#ff987e':x<w*fraction?'#ffbd47':'#81e3d1';ctx.fillRect(x,h/2-height,3,height*2);
    }
  }
  function controls(){
    const busy=mode!=='idle',active=mode==='recording',waiting=mode==='waiting',play=mode==='play';
    for(const e of [ui.import,...ui.tabs.children])e.disabled=busy;
    if(narrating){
      // Long scripts should remain legible and scrollable during a take.
      ui.text.readOnly=busy;
      ui.clear.disabled=busy||!ui.text.value;
      ui.remove.disabled=busy||!bytes;
      ui.save.disabled=ui.preview.disabled=busy;
      updateCount();
    }else{
      ui.text.disabled=ui.trigger.disabled=busy;
      ui.remove.hidden=index>=calls.length;ui.remove.disabled=busy;
      ui.save.disabled=busy||!bytes||!ui.trigger.value||!ui.text.value.trim();
    }
    ui.record.disabled=busy&&!active&&!waiting;
    ui.record.textContent=active?'■ Stop':waiting?'Cancel':bytes?'● Record again':'● Record';
    ui.play.disabled=!bytes||(busy&&!play);ui.wav.disabled=busy||!bytes;
    ui.play.textContent=play?'■ Stop':narrating?'▶ Play':'▶ Preview';
    ui.light.textContent=active?'● ON AIR':waiting?'MIC PERMISSION':play?'PREVIEW':mode==='decode'?'PROCESSING':bytes?'TAKE READY':'STANDBY';
    modal.dataset.mode=mode;
    ui.time.textContent=((bytes?.length||0)/RATE).toFixed(1)+' / '+seconds+'.0 s';
    graph(bytes);
  }
  function release(){
    clearTimeout(timer);cancelAnimationFrame(raf);
    if(stream)stream.getTracks().forEach(track=>{track.onended=null;track.stop()});
    stream=null;recorder=null;
    if(device)device.close().catch(()=>{});device=null;
  }
  function clearClip(){
    audio.pause();audio.removeAttribute('src');
    if(url)URL.revokeObjectURL(url);url=null;
  }
  function cancel(){
    ++sequence;
    if(recorder&&recorder.state!=='inactive'){
      try{recorder.stop()}catch{/* Its input may already have disappeared. */}
    }
    release();clearClip();mode='idle';
  }
  function close(){
    if((dirty||mode==='recording'||mode==='decode')&&!confirm(narrating?'Discard unapplied changes to all three messages?':'Discard this unapplied take or edit?'))return;
    cancel();modal.close();
  }
  function select(which){
    cancel();index=which;dirty=false;
    const c=calls[which];
    const available=events.filter(e=>!calls.some((a,i)=>i!==index&&key(a)===key(e)));
    ui.body.hidden=ui.save.hidden=!available.length;
    ui.tabs.replaceChildren();
    for(let i=0;i<=calls.length;i++){
      if(i===calls.length&&(i>=4||i>=events.length))break;
      const btn=document.createElement('button');
      btn.textContent=i<calls.length?'Call 0'+(i+1):'+ New call';
      btn.setAttribute('aria-pressed',String(which===i));
      btn.onclick=()=>{if(i!==index&&(!dirty||confirm('Discard this unapplied take or edit?')))select(i)};
      ui.tabs.append(btn);
    }
    ui.trigger.replaceChildren(...available.map(e=>new Option(e.label,key(e))));
    if(c)ui.trigger.value=key(c);
    ui.text.value=c?.text||'';
    bytes=decode(c?.pcm);
    note(!available.length?'Mark an enemy for destruction or add a fly-through zone first.':
      c?'Preview the call or replace it with your own voice.':'One call per trigger, up to four per mission. Use up to 40 characters.');
    controls();
  }
  function updateCount(){
    const value=ui.text.value,chars=Array.from(value).length;
    const error=chars>2400||/[\uD800-\uDFFF]/u.test(value);
    ui.count.textContent=chars.toLocaleString('en-US')+' / 2,400';
    ui.count.classList.toggle('design-warning',error);
    ui.text.setCustomValidity(error?'Use up to 2,400 Unicode characters.':'');
    ui.clear.disabled=mode!=='idle'||!value;
    ui.save.disabled=ui.preview.disabled=mode!=='idle'||error;
    ui[stage].dataset.filled=String(!!(value.trim()||bytes));
  }
  function stow(){
    if(!ui.text.reportValidity())return false;
    const text=ui.text.value.trim()?ui.text.value:'';
    if(!text&&!bytes)delete messages[stage];
    else messages[stage]=bytes?{text,pcm:encode(bytes)}:{text};
    return true;
  }
  function selectStage(next){
    cancel();stage=next;modal.dataset.stage=stage;
    const c=messages[stage];
    ui.text.value=c?.text||'';bytes=decode(c?.pcm);
    const names={briefing:'Before take-off',success:'After a successful mission',failure:'After a failed mission'};
    ui.label.textContent=names[stage];
    ui.text.placeholder=stage==='briefing'?'Introduce the mission, threats and objectives…':'Write what Strike Base says after this outcome…';
    for(const name of stages){
      ui[name].setAttribute('aria-pressed',String(name===stage));
      ui[name].dataset.filled=String(!!messages[name]);
    }
    controls();
    note(bytes?'Editing the text won’t change the audio. Play it back or record a new take.':'Leave both fields empty to use the standard message.');
  }
  async function commit(preview){
    if(mode!=='idle'||!stow())return;
    const send=onApply,view=onPreview,selected=stage,result=structuredClone(messages);
    cancel();modal.close();
    const token=sequence;
    try{
      const applied=await send(result);
      if(disposed||token!==sequence)return;
      if(applied===false)throw Error('Changes not applied. Review your messages.');
      dirty=false;
    }catch(e){
      if(!disposed&&token===sequence){
        modal.showModal();note(e.message||'Could not apply the edits.',true);
      }
      return;
    }
    if(preview&&view)await view(selected);
  }
  function idle(){mode='idle';controls()}
  async function process(blob,token,recorded){
    mode='decode';controls();
    try{
      const clip=await convert(blob,recorded,narrating);
      if(token!==sequence)return;
      bytes=clip;dirty=true;note(narrating?'Recording ready. Play it to check the sound, then apply your changes.':'Play it back, apply the take and choose Save JSON to keep it with the mission.');
    }catch(e){if(token===sequence)note(e.message,true)}
    finally{if(token===sequence)idle()}
  }
  function stop(){
    if(mode!=='recording')return;
    mode='decode';clearTimeout(timer);cancelAnimationFrame(raf);
    if(recorder.state!=='inactive')recorder.stop();
    stream.getTracks().forEach(t=>{t.onended=null;t.stop()});controls();
  }
  ui.record.onclick=async()=>{
    if(mode==='recording'){stop();return}
    if(mode==='waiting'){cancel();idle();note('Microphone request cancelled.');return}
    if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder){note('Microphone recording is unavailable in this browser. Use Import audio.',true);return}
    const token=++sequence;
    mode='waiting';controls();note('Allow the microphone in this browser to record.');
    try{
      const source=await navigator.mediaDevices.getUserMedia({video:false,audio:{channelCount:1,echoCancellation:true,noiseSuppression:true}});
      if(token!==sequence){source.getTracks().forEach(t=>t.stop());return}
      stream=source;
      const tracks=stream.getAudioTracks();
      if(!tracks.length||tracks.some(t=>t.readyState==='ended'))throw Error('Missing microphone');
      for(const track of tracks)track.onended=()=>{
        if(token!==sequence||mode!=='recording')return;
        cancel();idle();note('Microphone disconnected. Reconnect it and record again. The previous take is unchanged.',true);
      };
      device=new AudioContext();
      const meter=device.createAnalyser();meter.fftSize=2048;
      device.createMediaStreamSource(stream).connect(meter);
      const buffer=new Uint8Array(meter.fftSize),parts=[];
      recorder=new MediaRecorder(stream);
      recorder.ondataavailable=e=>{if(token===sequence&&e.data.size)parts.push(e.data)};
      recorder.onerror=()=>{if(token===sequence){cancel();idle();note('Recording stopped unexpectedly. Try again or import a clip.',true)}};
      recorder.onstop=()=>{
        if(token!==sequence)return;
        if(mode==='recording'){
          cancel();idle();note('The microphone stopped unexpectedly. Your previous take is unchanged.',true);
          return;
        }
        release();process(new Blob(parts,{type:parts[0]?.type}),token,true);
      };
      recorder.start();mode='recording';controls();note('Recording locally. Press Stop when you finish speaking.');
      const at=performance.now();
      timer=setTimeout(stop,seconds*1000);
      function draw(){
        if(token!==sequence||mode!=='recording')return;
        meter.getByteTimeDomainData(buffer);graph(buffer,0,true);
        ui.time.textContent=Math.min(seconds,(performance.now()-at)/1000).toFixed(1)+' / '+seconds+'.0 s';
        raf=requestAnimationFrame(draw);
      }
      draw();
    }catch(e){
      if(token!==sequence)return;
      cancel();idle();
      const reason=e.name==='NotAllowedError'?'Microphone access was denied. Allow it in your browser or import audio.':
        e.name==='NotReadableError'?'The microphone is busy or unavailable. Check the USB connection or import audio.':
        'Could not open a microphone. Check your device or import a clip.';
      note(reason,true);
    }
  };
  ui.import.onclick=()=>ui.file.click();
  ui.file.onchange=()=>{
    const file=ui.file.files[0];ui.file.value='';
    if(file&&modal.open&&mode==='idle')process(file,++sequence,false);
  };
  audio.ontimeupdate=()=>{if(mode==='play'&&audio.duration){
    graph(bytes,audio.currentTime/audio.duration);
    ui.time.textContent=audio.currentTime.toFixed(1)+' / '+(bytes.length/RATE).toFixed(1)+' s';
  }};
  audio.onended=()=>{if(mode==='play'){clearClip();idle()}};
  ui.play.onclick=async()=>{
    if(mode==='play'){clearClip();idle();return}
    if(!bytes)return;
    mode='play';controls();
    const token=++sequence;
    url=URL.createObjectURL(new Blob([waveform(bytes)],{type:'audio/wav'}));audio.src=url;
    try{await audio.play()}catch{if(token===sequence&&mode==='play'){clearClip();idle();note('Playback failed. Save WAV to listen outside the editor.',true)}}
  };
  ui.wav.onclick=()=>download('Strike-Base-'+(narrating?stage:index+1)+'.wav',waveform(bytes));
  if(narrating){
    for(const s of stages)ui[s].onclick=()=>{
      if(s!==stage&&mode==='idle'&&stow())selectStage(s);
    };
    ui.text.oninput=()=>{dirty=true;updateCount()};
    ui.clear.onclick=()=>{
      ui.text.value='';dirty=true;updateCount();ui.text.focus();
      note(bytes?'Script cleared. The recording is unchanged.':'Apply to restore the standard message.');
    };
    ui.remove.onclick=()=>{
      bytes=null;dirty=true;controls();
      note(ui.text.value.trim()?'Recording removed. Your script is unchanged.':'Apply to restore the standard message.');
    };
    ui.save.onclick=()=>commit(false);
    ui.preview.onclick=()=>commit(true);
  }else{
  ui.text.oninput=ui.trigger.onchange=()=>{dirty=true;controls()};
  ui.save.onclick=()=>{
    const text=ui.text.value.trim(),source=events.find(e=>key(e)===ui.trigger.value);
    if(!/^[ -~]{1,40}$/.test(text)){note('Use 1 to 40 printable English characters for the call text.',true);return}
    if(!source||!bytes||mode!=='idle')return;
    calls[index]={event:source.event,index:source.index,text,pcm:encode(bytes)};
    cancel();modal.close();apply(calls);
  };
  ui.remove.onclick=()=>{
    if(!confirm('Remove this radio call and recording from the design?'))return;
    calls.splice(index,1);cancel();modal.close();apply(calls);
  };
  }
  ui.close.onclick=close;modal.oncancel=e=>{e.preventDefault();close()};
  modal.onclose=()=>{if(!modal.open&&mode!=='idle')cancel()};
  function hidden(){
    if(document.hidden&&mode==='play'){cancel();idle()}
    if(document.hidden&&['waiting','recording'].includes(mode)){cancel();idle();note('Recording cancelled when the tab was hidden. Your previous take is unchanged.')}
  }
  document.addEventListener('visibilitychange',hidden);
  function pending(e){
    if(modal.open&&(dirty||['recording','decode'].includes(mode))){e.preventDefault();e.returnValue=true}
  }
  window.addEventListener('pagehide',cancel);
  window.addEventListener('beforeunload',pending);
  return {
    open(list,choices,which){calls=structuredClone(list);events=choices;select(which);modal.showModal()},
    narrate(presentation,which,save,preview){
      if(modal.open)return;
      messages=structuredClone(presentation||{});
      onApply=save;onPreview=preview;dirty=false;
      ui.preview.hidden=typeof preview!=='function';
      selectStage(stages.includes(which)?which:'briefing');
      modal.showModal();
    },
    dispose(){
      disposed=true;cancel();modal.close();modal.remove();
      document.removeEventListener('visibilitychange',hidden);
      window.removeEventListener('pagehide',cancel);
      window.removeEventListener('beforeunload',pending);
    }
  };
}

export function radioPanel(host,download,apply){
  const calls=panel(host,download,apply,false);
  const narration=panel(host,download,null,true);
  return {open:calls.open,narrate:narration.narrate,dispose(){calls.dispose();narration.dispose()}};
}

