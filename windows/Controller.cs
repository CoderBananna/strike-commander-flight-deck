using System;
using System.IO;
using System.Diagnostics;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Runtime.InteropServices;

static class Analogue {
 internal static string Folder {get{return Path.Combine(Engine.Studio?Engine.Profile:Engine.Root,"Analogue controls");}}
 static string Stash {get{return Path.Combine(Folder,"session");}}
 static string Cfg {get{return Path.Combine(Engine.Profile,"OPTIONS.CFG");}}
 static readonly string[] Ports={"JOYA.DAT","JOYB.DAT"};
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
    try{if(String.Equals(proc.MainModule.FileName,dos,StringComparison.OrdinalIgnoreCase)||String.Equals(proc.MainModule.FileName,Steering.Exe,StringComparison.OrdinalIgnoreCase))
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
  var applied=Path.Combine(Stash,"applied.dat");
  bool legacy=!File.Exists(applied);
  for(int i=0;i<(legacy?1:2);i++){
   var joy=Path.Combine(Engine.Profile,Ports[i]);
   var saved=Path.Combine(Stash,i==0?"original.dat":"originalB.dat");
   if(File.Exists(saved))Write(joy,File.ReadAllBytes(saved));
   else if(File.Exists(joy)){
    var bytes=File.ReadAllBytes(joy);
    bool expected=legacy?(bytes.SequenceEqual(new Stick().Encode())||bytes.SequenceEqual(new Stick{halfPercent=0}.Encode())):
     bytes.SequenceEqual(File.ReadAllBytes(applied));
    if(!expected)Write(Path.Combine(Folder,i==0?"last-custom-joystick.dat":"last-custom-joystickB.dat"),bytes);
    File.Delete(joy);
   }
  }
  string last=Path.Combine(Folder,"last");
  if(Directory.Exists(last)){
   foreach(string filename in new[]{"original.cfg","original.dat","originalB.dat","applied.dat"}){
    var f=Path.Combine(last,filename);if(File.Exists(f))File.Delete(f);
   }
   Directory.Delete(last,false);
  }
  Directory.Move(Stash,last);
 }
 public static void Begin(bool analog,Stick calibration,bool assisted=false){
  Idle();Restore();
  byte[] current=Options(File.Exists(Cfg)?Cfg:Path.Combine(Engine.Profile,"OPTDFLT.CFG"));
  byte[] applied=calibration.Encode(analog&&assisted);
  Directory.CreateDirectory(Folder);
  string stage=Path.Combine(Folder,"prepare-"+Guid.NewGuid().ToString("N"));
  Directory.CreateDirectory(stage);
  File.WriteAllBytes(Path.Combine(stage,"original.cfg"),current);
  File.WriteAllBytes(Path.Combine(stage,"applied.dat"),applied);
  for(int i=0;i<Ports.Length;i++){
   string joy=Path.Combine(Engine.Profile,Ports[i]);
   if(File.Exists(joy))File.Copy(joy,Path.Combine(stage,i==0?"original.dat":"originalB.dat"));
  }
  Directory.Move(stage,Stash);
  try{
   current[15]=(byte)(analog?2:0);
   // MENU checks for calibration independently of the pilot's input selection.
   foreach(string port in Ports)Write(Path.Combine(Engine.Profile,port),applied);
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
