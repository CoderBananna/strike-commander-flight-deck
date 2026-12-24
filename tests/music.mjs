// Run with Node 22+ and a verified Flight Deck profile. Optional second argument
// names a private directory with the canonical ROM filenames. Never writes audio.
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {catalogue,parse,instruments} from '../studio/score.js';
import {engine,render} from '../studio/player.js';
const folder=process.argv[2],roms=process.argv[3];
if(!folder)throw Error('Specify the folder containing CD.ISO and LILTRE.TRE.');
function reader(file){
 const fd=fs.openSync(path.join(folder,file),'r');
 return async (offset,size)=>{
  const block=new Uint8Array(size);
  assert.equal(fs.readSync(fd,block,0,size,offset),size);return block;
 };
}
const api={read:reader('CD.ISO'),tre:reader('LILTRE.TRE')};
for(const fm of [false,true]){
 const {tracks,patch}=await catalogue(api,fm);
 assert.deepEqual([0,1,2].map(group=>tracks.filter(t=>t.group===group).length),[29,120,48]);
 assert.equal(instruments(patch).size,fm?282:155);
 assert.equal(tracks[23].title,'Main menu');
 assert.equal(tracks[129].title,'Selim’s Bar');
 const empty=tracks.filter(t=>!parse(t.bytes).events.some(e=>e[1]>>4===9&&e[3]));
 assert.deepEqual(empty.map(t=>t.id),['1-97','1-98']);
 const modules=fm?['adlib']:roms?['MT32','CM32L']:[];
 for(const model of modules){
  const mod=await WebAssembly.compile(fs.readFileSync(new URL(fm?'../studio/opl.wasm':'../studio/munt.wasm',import.meta.url)));
  const rom=name=>fs.readFileSync(path.join(roms,model+'_'+name+'.ROM'));
  if(!fm&&!fs.existsSync(path.join(roms,model+'_CONTROL.ROM')))continue;
  const config=fm?{patch}:{patch,ctrl:rom('CONTROL'),pcm:rom('PCM')};
  const chosen=tracks.filter(t=>process.env.FD_ALL_MUSIC==='1'||['0-23','1-97','1-101','2-1'].includes(t.id)||
   (!fm&&['0-11','0-21','0-24','1-103','1-108','1-112','2-28','2-30'].includes(t.id)));
  for(const t of chosen){
   const w=await engine(mod);
   const wav=render(w,{bytes:t.bytes,...config});
   if(!fm){
    assert.equal(w.ignored(),0,model+' rejected a note on '+t.id);
    assert.equal(w.cuts(),0,model+' cut off a voice on '+t.id);
    // The credits send one event on an unassigned channel. Transfer to
    // strike base also uses one percussion key silent on our MT-32 1.07.
    const notes=parse(t.bytes).events.filter(e=>e[1]>>4===9&&e[3]>0);
    const played=notes.filter(([,status,key])=>
     !(t.id==='0-24'&&(status&15)===0)&&
     !(t.id==='1-112'&&model==='MT32'&&(status&15)===9&&key>87));
    assert.equal(w.starts(),played.length,model+' starts on '+t.id);
   }
   if(!fm&&t.id==='0-23'){
    // FILE23 used to sound plausible but only 434 of 716 notes started.
    const notes=parse(t.bytes).events.filter(e=>e[1]>>4===9&&e[3]>0);
    assert.equal(notes.length,716);
    assert.equal(w.starts(),notes.length,model+' main menu repeats');
    const intro=await engine(mod);
    render(intro,{bytes:t.bytes,...config},undefined,3);
    assert.equal(intro.starts(),notes.filter(e=>e[0]<360).length,model+' first three seconds');
    for(const method of ['msg','sysex']){
     const full=await engine(mod);
     assert.throws(()=>render({...full,[method]:()=>0},{bytes:t.bytes,...config}),/queue filled/);
    }
   }
   const header=new DataView(wav);
   assert.equal(header.getUint32(24,true),32000);
   assert.equal(header.getUint32(40,true)+44,wav.byteLength);
   assert.equal(new Int16Array(wav,44).some(x=>x!==0),!empty.includes(t),t.file);
  }
  console.log(model,chosen.length,'checked');
 }
}
