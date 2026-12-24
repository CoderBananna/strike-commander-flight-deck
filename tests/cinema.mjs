// node tests/cinema.mjs [local film.fd]   No sound device or game data required.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {decode} from '../studio/theatre.js';

const ctx={putImageData(){}};
function frame(player,seconds,img){
 player.paint(seconds,ctx,img);
 return img.data.slice();
}
const surface=()=>({data:new Uint8ClampedArray(64000*4)});
const image=surface();
const video=[];
for(let i=0;i<=104;i++){
 if(i%100===0){
  video.push(i*400,64001,64000<<16);
  for(let p=0;p<64000;p++) video.push(i===0?0x123456:0xff8149);
 }else video.push(i*400,2,65536+i,0x45a000+i);
}
const file=new Uint32Array(4+video.length+44100);
file.set([0x38434446,video.length*4,44100,44100]);
file.set(video,4);
const movie=decode(file.buffer);
assert.equal(movie.frames,105);
assert.equal(movie.duration,1);
assert.equal(movie.audio.size,44+44100*4);
const wav=new DataView(await movie.audio.arrayBuffer());
assert.equal(wav.getUint32(24,true),44100);
assert.equal(wav.getUint16(22,true),2);
assert.deepEqual([...frame(movie,399/44100,image).slice(4,8)],[18,52,86,255]);
const first=frame(movie,401/44100,image);
assert.deepEqual([...first.slice(4,8)],[69,160,1,255]);
const last=frame(movie,1,image);
assert.deepEqual([...last.slice(0,4)],[255,129,73,255]);
assert.deepEqual([...last.slice(416,420)],[69,160,104,255]);
assert.deepEqual(frame(movie,401/44100,image),first);
assert.deepEqual(frame(movie,1,image),last);
for(const [index,bad] of [[0,0],[1,7],[2,0],[3,1],[4,44101],[5,video.length],[6,(64000<<16)|1]]){
 const copy=file.slice();
 copy[index]=bad;
 assert.throws(()=>decode(copy.buffer));
}
if(process.argv[2]){
 const bytes=readFileSync(process.argv[2]);
 const real=decode(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength));
 assert.ok(real.duration>0 && real.frames>1);
 const here=real.duration*.35,goal=frame(real,here,image);
 frame(real,real.duration*.9,image);
 assert.deepEqual(frame(real,here,image),goal);
 console.log(real.frames,'pictures,',real.duration.toFixed(3),'seconds');
}
console.log('Cinema colour, sample clock, seek, checks and WAV header passed.');
