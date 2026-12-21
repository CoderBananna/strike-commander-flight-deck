using System;
using System.IO;
using System.Diagnostics;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Runtime.InteropServices;

static class Analogue {
 internal static string Folder {get{return Path.Combine(Engine.Root,"Analogue controls");}}
 static string Stash {get{return Path.Combine(Folder,"session");}}
 static string Cfg {get{return Path.Combine(Engine.Profile,"OPTIONS.CFG");}}
 static string Joy {get{return Path.Combine(Engine.Profile,"JOYA.DAT");}}
 public static bool Steady=true;
 static byte[] Calibration(bool? steady=null){
  // DOSBox 0.74 with timed=false returns counts 0..127. Leave the neutral pair
  // silent and scale two counts per game step. Steam Input handles stick drift.
  Int16[] fields={0,0,64,64,127,127,32,32,2,2,2,2,64,64,63,63,139};
  if(steady??Steady){
   fields[12]=fields[13]=71;
   fields[14]=fields[15]=56;
  }
  return fields.SelectMany(BitConverter.GetBytes).ToArray();
 }
 static void Write(string path,byte[] data){
  string tmp=path+"."+Guid.NewGuid().ToString("N");
  File.WriteAllBytes(tmp,data);
  try{if(File.Exists(path))File.Replace(tmp,path,null);else File.Move(tmp,path);}
  finally{if(File.Exists(tmp))File.Delete(tmp);}
 }
 static byte[] Options(string f){
  var data=File.ReadAllBytes(f);
  if(data.Length!=50 || data[15]>3)throw new InvalidDataException("Unknown flight control settings. Check OPTIONS.CFG.");
  return data;
 }
 static void Idle(){
  string dos=Path.GetFullPath(Path.Combine(Engine.Profile,"DOSBOX","DOSBox.exe"));
  foreach(var proc in Process.GetProcessesByName("DOSBox")){
   using(proc){
    try{if(String.Equals(proc.MainModule.FileName,dos,StringComparison.OrdinalIgnoreCase))
     throw new IOException("Finish the running game before changing flight controls.");}
    catch(InvalidOperationException){}catch(System.ComponentModel.Win32Exception){}
   }
  }
 }
 public static void Restore(){
  if(!Directory.Exists(Stash))return;
  Idle();
  var old=Options(Path.Combine(Stash,"original.cfg"));
  var now=File.Exists(Cfg)?Options(Cfg):old;
  now[15]=old[15]; // Keep all other in-game preferences, including Smart Targeting.
  Write(Cfg,now);
  var saved=Path.Combine(Stash,"original.dat");
  if(File.Exists(saved))Write(Joy,File.ReadAllBytes(saved));
  else if(File.Exists(Joy)){
   var bytes=File.ReadAllBytes(Joy);
   if(!bytes.SequenceEqual(Calibration()) && !bytes.SequenceEqual(Calibration(false)))Write(Path.Combine(Folder,"last-custom-joystick.dat"),bytes);
   File.Delete(Joy);
  }
  string last=Path.Combine(Folder,"last");
  if(Directory.Exists(last)){
   foreach(string filename in new[]{"original.cfg","original.dat"}){
    var f=Path.Combine(last,filename);if(File.Exists(f))File.Delete(f);
   }
   Directory.Delete(last,false);
  }
  Directory.Move(Stash,last);
 }
 public static void Begin(){
  Idle();Restore();
  byte[] current=Options(Cfg);
  Directory.CreateDirectory(Folder);
  string stage=Path.Combine(Folder,"prepare-"+Guid.NewGuid().ToString("N"));
  Directory.CreateDirectory(stage);
  File.WriteAllBytes(Path.Combine(stage,"original.cfg"),current);
  if(File.Exists(Joy))File.Copy(Joy,Path.Combine(stage,"original.dat"));
  Directory.Move(stage,Stash);
  try{
   current[15]=2;
   Write(Joy,Calibration());
   Write(Cfg,current);
  }catch{Restore();throw;}
 }
 // Check the actual SDL joystick list from the same Steam process tree without starting the game.
 static readonly object ProbeLock=new object();
 public static string Probe(){lock(ProbeLock)return ProbeOnce();}
 static string ProbeOnce(){
  string app=Path.Combine(Engine.Profile,"DOSBOX","DOSBox.exe");
  if(!File.Exists(app))return "";
  if(Engine.Hash(Path.Combine(Path.GetDirectoryName(app),"DOSBox.exe"))!="8a7a7fedd222bf985b51191000557f9ee2ffb033be02c6c59594dbbec013cd41") return "";
  if(Engine.Hash(Path.Combine(Path.GetDirectoryName(app),"SDL.dll"))!="69037ebc43755296c0cc292d57d560028d7f2265f7b86ca84e714835c19bbd58") return "";
  if(Engine.Hash(Path.Combine(Path.GetDirectoryName(app),"SDL_net.dll"))!="2f39dc04acbecf47efa45034891602b6ea7bf6fd2f27b5c0a5ca8d7fb155c929") return "";
  string path=Path.Combine(Folder,"check");
  Directory.CreateDirectory(path);
  var cfg=Path.Combine(path,"probe.conf");
  File.WriteAllLines(cfg,new[]{"[sdl]","fullscreen=false","output=surface","waitonerror=false",
    "[joystick]","joysticktype=2axis","timed=false","buttonwrap=false","[mixer]","nosound=true",
    "[midi]","mididevice=none","[autoexec]","exit"},Encoding.ASCII);
  string log=Path.Combine(path,"stdout.txt");
  if(File.Exists(log))File.WriteAllText(log,"");
  var si=new ProcessStartInfo(app,"-conf probe.conf -noconsole"){
    WorkingDirectory=path,UseShellExecute=false,CreateNoWindow=true,WindowStyle=ProcessWindowStyle.Hidden};
  si.EnvironmentVariables["SDL_VIDEODRIVER"]="dummy";
  si.EnvironmentVariables["SDL_AUDIODRIVER"]="dummy";
  using(var p=Process.Start(si)){
   if(!p.WaitForExit(7500))return "";
  }
  var text=File.Exists(log)?File.ReadAllText(log):"";
  var m=Regex.Match(text,@"Using joystick (.+) with (\d+) axes");
  if(!m.Success || int.Parse(m.Groups[2].Value)<2)return "none";
  return m.Groups[1].Value;
 }
}
