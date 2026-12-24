using System;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Linq;
using System.Text.RegularExpressions;

// Shared by Setup and portable Studio. Only the two fixed archive entries
// below are copied. There is no PATH change, elevation or general downloader.
internal static class ExportTools {
 internal const string Folder="Media tools";
 internal const string Url="https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip";
 const string Archive="b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd";
 const string Binary="ed8f66cb877087a96f5bbb40a2944f0e764f2ad8870d5cb647360d912e62bc07";
 const string Licence="8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903";
 const int Bytes=119467219;
 internal static string Root {get{return AppDomain.CurrentDomain.BaseDirectory;}}
 internal sealed class State {
  public string Audio,Video;
  public bool Ready {get{return Audio!=null&&Video!=null;}}
  public object Status(){return new{encoder=Ready,mp3=Audio!=null,mp4=Video!=null,available=Environment.Is64BitOperatingSystem,mb=120,provider="Gyan’s Windows build"};}
 }
 static bool Safe(string p){return (File.GetAttributes(p)&FileAttributes.ReparsePoint)==0;}
 static bool Same(string file,string sum){
  if(!File.Exists(file)||!Safe(file))return false;
  using(var stream=File.OpenRead(file))using(var hash=SHA256.Create())
   return BitConverter.ToString(hash.ComputeHash(stream)).Replace("-","").ToLowerInvariant()==sum;
 }
 static bool Own(string dir){
  return Directory.Exists(dir)&&Safe(dir)&&Same(Path.Combine(dir,"ffmpeg.exe"),Binary)&&Same(Path.Combine(dir,"LICENSE.txt"),Licence);
 }
 internal static void Preserve(string root,string staged){
  string dir=Path.Combine(root,Folder);
  if(!Own(dir))return;
  string dest=Directory.CreateDirectory(Path.Combine(staged,Folder)).FullName;
  foreach(string part in new[]{"ffmpeg.exe","LICENSE.txt"})File.Copy(Path.Combine(dir,part),Path.Combine(dest,part));
 }
 internal static void Remove(string root){
  string dir=Path.Combine(root,Folder);
  if(!Own(dir))return;
  File.Delete(Path.Combine(dir,"ffmpeg.exe"));File.Delete(Path.Combine(dir,"LICENSE.txt"));
  if(!Directory.EnumerateFileSystemEntries(dir).Any())Directory.Delete(dir);
 }
 static void Inspect(State state,string exe){
  // Several stripped builds have MP3 but lack H.264. Keep any usable
  // feature available even when the player skips the extra download.
  try{
   var si=new ProcessStartInfo(exe,"-hide_banner -nostdin -encoders"){
    WorkingDirectory=Environment.SystemDirectory,UseShellExecute=false,CreateNoWindow=true,
    RedirectStandardOutput=true,RedirectStandardError=true};
   using(var p=Process.Start(si)){
    var output=p.StandardOutput.ReadToEndAsync();p.BeginErrorReadLine();
    if(!p.WaitForExit(5000)){p.Kill();return;}
    if(p.ExitCode!=0||!output.Wait(1000))return;
    string list=output.Result;
    if(state.Audio==null&&Regex.IsMatch(list,@"(?m)^\s*A\S{5}\s+libmp3lame\s"))state.Audio=exe;
    if(state.Video==null&&Regex.IsMatch(list,@"(?m)^\s*V\S{5}\s+libx264\s")&&Regex.IsMatch(list,@"(?m)^\s*A\S{5}\s+aac\s"))state.Video=exe;
   }
  }catch(Exception){}
 }
 internal static State Find(string root){
  var state=new State();
  string dir=Path.Combine(root,Folder);
  try{if(Own(dir))Inspect(state,Path.Combine(dir,"ffmpeg.exe"));}catch(IOException){}catch(UnauthorizedAccessException){}
  foreach(var item in (Environment.GetEnvironmentVariable("PATH")??"").Split(';')){
   if(state.Ready)break;
   var path=item.Trim().Trim('"');
   if(path.Length<3||path[1]!=':'||path[2]!='\\')continue;
   try{
    string file=Path.Combine(path,"ffmpeg.exe");
    if(File.Exists(file))Inspect(state,file);
   }catch(ArgumentException){}
  }
  return state;
 }
 static void Fetch(string file,Action<int> progress){
  var request=(HttpWebRequest)WebRequest.Create(Url);
  request.UserAgent="Flight-Deck-Exports";request.Timeout=25000;request.ReadWriteTimeout=30000;
  using(var r=(HttpWebResponse)request.GetResponse()){
   if(r.ResponseUri.Scheme!="https"||r.StatusCode!=HttpStatusCode.OK||(r.ContentLength>=0&&r.ContentLength!=Bytes))throw new IOException();
   using(var input=r.GetResponseStream())using(var output=File.Open(file,FileMode.CreateNew,FileAccess.Write)){
    byte[] buf=new byte[131072];int got=0,n,last=-1;
    while((n=input.Read(buf,0,buf.Length))>0){
     got+=n;if(got>Bytes)throw new IOException();
     output.Write(buf,0,n);
     int pct=(int)(100L*got/Bytes);
     if(pct!=last){progress(pct);last=pct;}
    }
    if(got!=Bytes)throw new IOException();
   }
  }
 }
 internal static State Install(string root,Action<int> progress){
  var current=Find(root);
  if(current.Ready)return current;
  if(!Environment.Is64BitOperatingSystem)throw new IOException("64-bit Windows is required.");
  return Stage(root,progress,Fetch);
 }
 internal static State Stage(string root,Action<int> progress,Action<string,Action<int>> fetch){
  string target=Path.Combine(root,Folder);
  if(Directory.Exists(target)||File.Exists(target))throw new IOException("Check the existing Media tools folder.");
  string scratch=Path.Combine(root,".exports-"+Guid.NewGuid().ToString("N"));
  Directory.CreateDirectory(scratch);
  try{
   string file=Path.Combine(scratch,"download.zip");
   fetch(file,progress);
   if(!Same(file,Archive))throw new IOException("Download verification failed.");
   string staged=Directory.CreateDirectory(Path.Combine(scratch,"tools")).FullName;
   using(var stream=File.OpenRead(file))using(var zip=new ZipArchive(stream,ZipArchiveMode.Read)){
    foreach(var part in new[]{"bin/ffmpeg.exe","LICENSE"}){
     var entry=zip.GetEntry("ffmpeg-9.1-essentials_build/"+part);
     if(entry==null)throw new IOException();
     using(var input=entry.Open())using(var dest=File.Open(Path.Combine(staged,part=="LICENSE"?"LICENSE.txt":"ffmpeg.exe"),FileMode.CreateNew,FileAccess.Write))input.CopyTo(dest);
    }
   }
   if(!Own(staged))throw new IOException("Tool verification failed.");
   var state=new State();
   Inspect(state,Path.Combine(staged,"ffmpeg.exe"));
   if(!state.Ready)throw new IOException("Encoders unavailable.");
   Directory.Move(staged,target);
   state.Audio=state.Video=Path.Combine(target,"ffmpeg.exe");
   return state;
  }finally{if(Directory.Exists(scratch))Directory.Delete(scratch,true);}
 }
}
