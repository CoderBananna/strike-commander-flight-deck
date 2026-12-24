using System;
using System.IO;
using System.Linq;
using System.Diagnostics;
using System.Text;
using System.Threading;
using System.Collections.Generic;
using System.Web.Script.Serialization;

// Requests are restricted to the random, origin-checked Studio session. No
// client-supplied paths or command lines. Studio never streams to the internet.
internal sealed partial class StudioServer {
 readonly object mediaLock=new object();
 byte[] film;
 string filmId;
 void ClearFilm(){film=null;filmId=null;}
 static byte[] MediaStatus(bool install){
  var state=install?ExportTools.Install(ExportTools.Root,n=>{}):ExportTools.Find(ExportTools.Root);
  return Encoding.UTF8.GetBytes(new JavaScriptSerializer().Serialize(state.Status()));
 }
 static string ImportDrop(string folder,byte[] body){
  var files=new List<string>();
  using(var b=new BinaryReader(new MemoryStream(body))){
   if(b.ReadInt32()!=0x31524446)throw new InvalidDataException();
   int count=b.ReadByte();
   if(count<1||count>32)throw new InvalidDataException();
   for(int i=0;i<count;i++){
    int kind=b.ReadByte(),len=b.ReadInt32();
    if(kind>1||len<1||kind==1&&count!=1||len>(kind==1?33554432:1048576)||b.BaseStream.Length-b.BaseStream.Position<len)throw new InvalidDataException();
    var path=Path.Combine(folder,i+(kind==1?".zip":".rom"));
    File.WriteAllBytes(path,b.ReadBytes(len));files.Add(path);
   }
   if(b.BaseStream.Position!=body.Length)throw new InvalidDataException();
  }
  lock(typeof(Roland)){return Roland.Import(files.ToArray());}
 }
 static readonly Dictionary<string,string> inputs=new Dictionary<string,string>{
  {"SCCD.EXE","5dbfe18c528f51b9b1b0c989c1578cb297ba56c64038be7ca9d903dd88e93d01"},
  {"OPTTEST.EXE","e8c47cfea7cd280b24d9bdb5c5be66e92447da5a3f7082cf8e6dbb4524eaa1f1"},
  {"TOPTTST1.EXE","98ec6747a80837e0efb8084cabb86f97076816caebb1903d9da14e15cb308034"},
  {"LILTRE.TRE","ac1ae00c3873c50d69d1cc1871b9ff24b187df87967c2da51214cdf7971578de"},
  {"JEMM.OVL","fcdcd5f2aa0134e98063d9c888f9ad16937709dedb10c6c0b5a273301e2be10e"}
 };
 static ProcessStartInfo Hidden(string exe,string dir,string args){
  var start=new ProcessStartInfo(exe,args){UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=dir};
  start.EnvironmentVariables["FD_CINEMA_DIR"]=dir;
  return start;
 }
 void Finish(Process p,int timeout){
  var timer=Stopwatch.StartNew();
  while(!p.WaitForExit(150)){
   if(!closed&&timer.ElapsedMilliseconds<timeout)continue;
   try{p.Kill();p.WaitForExit(3000);}catch{}
   throw new IOException("The local media job stopped.");
  }
  if(p.ExitCode!=0)throw new IOException("Media job failed ("+p.ExitCode+").");
 }
 static string Cinema {get{return Path.Combine(Scenery.Folder,"Cinema.exe");}}
 byte[] Movie(string work,string id,string card){
  var key=id+"/"+card;
  if(film!=null&&filmId==key)return film;
  ClearFilm();
  Scenery.Check();
  var source=Path.GetDirectoryName(tree);
  foreach(var entry in inputs){
   string path=Path.Combine(work,entry.Key);
   File.Copy(Path.Combine(source,entry.Key),path);
   if(Engine.Hash(path)!=entry.Value)throw new IOException("Unsupported CD data.");
  }
  string defaults=Path.Combine(source,"OPTDFLT.CFG");
  if(File.Exists(defaults)&&new FileInfo(defaults).Length==50){
   File.Copy(defaults,Path.Combine(work,"OPTDFLT.CFG"));File.Copy(defaults,Path.Combine(work,"OPTIONS.CFG"));
  }
  Engine.Disc(source,work,false);
  Directory.CreateDirectory(Path.Combine(work,"soundfonts"));
  if(card!="adlib"){
   var roms=Path.Combine(work,"Roland");Directory.CreateDirectory(Path.Combine(roms,"soundfonts"));
   foreach(var variant in new[]{"control","pcm"}){
    var data=Roland.ReadPart("synth/"+card+"/"+variant);
    if(data==null)throw new IOException("Add the Roland ROMs first.");
    File.WriteAllBytes(Path.Combine(roms,card.ToUpperInvariant()+"_"+variant.ToUpperInvariant()+".ROM"),data);
   }
  }
  File.WriteAllText(Path.Combine(work,"film.job"),"");
  using(var proc=Process.Start(Hidden(Cinema,work,id+" "+card)))Finish(proc,210000);
  var result=File.ReadAllBytes(Path.Combine(work,"film.fd"));
  if(result.Length<16||BitConverter.ToInt32(result,0)!=0x38434446||
     result.Length!=16+BitConverter.ToInt32(result,4)+4*BitConverter.ToInt32(result,12))throw new IOException("Incomplete film.");
  if(!closed){film=result;filmId=key;}
  return result;
 }
 const string Quiet="-hide_banner -nostdin -loglevel error ";
 byte[] Encode(string work,byte[] data,bool video){
  var tools=ExportTools.Find(ExportTools.Root);var encoder=video?tools.Video:tools.Audio;if(encoder==null)throw new IOException("FFmpeg missing");
  if(video){
   var input=Path.Combine(work,"film.fd");if(!File.Exists(input))File.WriteAllBytes(input,data);
   int offset=16+BitConverter.ToInt32(data,4);
   var settings=Hidden(encoder,work,Quiet+"-f rawvideo -pixel_format bgra -video_size 320x200 -framerate 35 -i pipe:0 "+
    "-f s16le -ar 44100 -ac 2 -skip_initial_bytes "+offset+" -i film.fd -vf scale=960:720:flags=neighbor,setsar=1 "+
    "-c:v libx264 -threads 3 -preset veryfast -crf 15 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart film.mp4");
   settings.RedirectStandardInput=true;
   var read=Hidden(Cinema,work,"--frames");read.RedirectStandardOutput=true;
   using(var enc=Process.Start(settings))using(var src=Process.Start(read)){
    try{
     var copy=src.StandardOutput.BaseStream.CopyToAsync(enc.StandardInput.BaseStream);
     Finish(src,210000);if(!copy.Wait(10000))throw new IOException();
     enc.StandardInput.Close();Finish(enc,60000);
    }finally{
     foreach(var proc in new[]{src,enc})try{if(!proc.HasExited)proc.Kill();}catch{}
    }
   }
   return File.ReadAllBytes(Path.Combine(work,"film.mp4"));
  }
  // Only accept the fixed PCM format emitted by player.js. FFmpeg receives
  // raw samples, never a browser-provided container, path or playlist.
  if(data.Length<=44||data.Length%4!=0||Encoding.ASCII.GetString(data,0,4)!="RIFF"||
     Encoding.ASCII.GetString(data,8,8)!="WAVEfmt "||BitConverter.ToInt32(data,20)!=131073||
     BitConverter.ToInt32(data,24)!=32000||BitConverter.ToUInt16(data,34)!=16||
     BitConverter.ToInt32(data,40)!=data.Length-44)throw new InvalidDataException();
  using(var s=File.Create(Path.Combine(work,"track.pcm")))s.Write(data,44,data.Length-44);
  using(var enc=Process.Start(Hidden(encoder,work,Quiet+"-f s16le -ar 32000 -ac 2 -i track.pcm -c:a libmp3lame -q:a 2 track.mp3")))Finish(enc,90000);
  return File.ReadAllBytes(Path.Combine(work,"track.mp3"));
 }
 void ServeMedia(Stream s,string route,int length){
  if(!Monitor.TryEnter(mediaLock)){Send(s,409);return;}
  string work=Path.Combine(Path.GetTempPath(),"FD-media-"+Guid.NewGuid().ToString("N"));
  try{
   if(closed)return;
   Directory.CreateDirectory(work);
   byte[] data;string type;
   if(route=="enable-exports"&&length==0){
    data=MediaStatus(true);type="application/json";
   }else if(route=="roms"){
    var first=ImportDrop(work,Read(s,length));
    data=Encoding.UTF8.GetBytes(new JavaScriptSerializer().Serialize(new{imported=first}));
    type="application/json";
   }else if(route=="mp3"){
    type="audio/mpeg";data=Encode(work,Read(s,length),false);
   }else{
    var bits=route.Split('/');
    if(bits.Length!=3||(bits[0]!="movie"&&bits[0]!="mp4")||
       !"1 2 3 5 12 14 15 16 17 20 33 34 36 101 102 103".Split(' ').Contains(bits[1])||
       !new[]{"adlib","mt32","cm32l"}.Contains(bits[2])){Send(s,404);return;}
    data=Movie(work,bits[1],bits[2]);type="application/octet-stream";
    if(bits[0]=="mp4"){data=Encode(work,data,true);type="video/mp4";}
   }
   if(!closed)Send(s,200,type,data);
  }catch(Exception){if(!closed)Send(s,400);}
  finally{try{Directory.Delete(work,true);}catch{}Monitor.Exit(mediaLock);}
 }
}
