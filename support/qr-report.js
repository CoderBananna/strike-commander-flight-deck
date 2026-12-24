// The viewer runs locally, including on file://. A report that already fits
// on one square stays readable in a phone's ordinary camera app.
const FlightQR=(()=>{
 const alphabet='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:';
 const plainLimit=530;
 // 876 Base45 characters plus framing fits QR version 19 at level M.
 // Split the compressed stream evenly, so even the densest photo is usable.
 const packedLimit=876;
 function base45(bytes){
  let result='';
  for(let i=0;i<bytes.length;i+=2){
   const pair=i+1<bytes.length;
   const value=pair?bytes[i]*256+bytes[i+1]:bytes[i];
   result+=alphabet[value%45]+alphabet[Math.floor(value/45)%45];
   if(pair)result+=alphabet[Math.floor(value/2025)];
  }
  return result;
 }
 function plain(s){
  // Reports are ASCII. Preserve every character, including blank lines.
  const pieces=[];
  for(let offset=0;offset<s.length;){
   let end=Math.min(s.length,offset+plainLimit);
   if(end<s.length){
    const newline=s.lastIndexOf('\n',end-1);
    if(newline>offset+plainLimit/2)end=newline+1;
   }
   pieces.push(s.slice(offset,end));offset=end;
  }
  if(pieces.length<=1)return [s];
  return pieces.map((part,i)=>'FD text '+(i+1)+'/'+pieces.length+'\n'+part);
 }
 async function pack(s,raw){
  if(raw.length===1||typeof CompressionStream!=='function')return null;
  try{
   const stream=new Blob([s]).stream().pipeThrough(new CompressionStream('deflate'));
   const bytes=new Uint8Array(await new Response(stream).arrayBuffer());
   // A zlib stream ends with the big-endian Adler-32 of the entire message.
   // Repeat it as a batch identifier to catch mixed-up photos.
   const id=Array.from(bytes.slice(-4),b=>b.toString(16).padStart(2,'0')).join('').toUpperCase();
   const data=base45(bytes),count=Math.ceil(data.length/packedLimit);
   if(count>=raw.length||count>64)return null;
   const width=Math.ceil(data.length/count);
   // Framing keeps spaces inside the payload, even if a scanner trims text.
   return Array.from({length:count},(_,i)=>
    'FDZ1:'+id+':'+(i+1)+'/'+count+':'+data.slice(i*width,(i+1)*width)+':');
  }catch(_){
   // Older browsers or a disabled stream API still get ordinary QR codes.
   return null;
  }
 }
 return {plain,pack};
})();
