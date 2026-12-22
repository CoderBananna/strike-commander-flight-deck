using System;
using System.IO;
using System.Diagnostics;
using System.Globalization;

// Keep the original DOSBox + SDL folder intact. The alternate runtime lives
// beside it so the game's relative mounts and save paths remain unchanged.
internal static class Steering {
 internal static string Library {get{return Path.Combine(Engine.Here,"Steering","SDL.dll");}}
 internal static string Folder {get{return Path.Combine(Engine.Profile,"Steering");}}
 internal static string Exe {get{return Path.Combine(Folder,"DOSBox.exe");}}
 static string Expected(){
  using(var s=Engine.Resource("steering.sha256")){
   if(s==null)return "";
   using(var reader=new StreamReader(s))return reader.ReadToEnd().Trim().ToLowerInvariant();
  }
 }
 internal static bool Available {get{return File.Exists(Library)&&Expected().Length==64;}}
 static void Install(string source,string fingerprint,string dest){
  if(Engine.Hash(source)!=fingerprint)throw new IOException("Unexpected "+Path.GetFileName(source)+". Untick Steering assist to use the original controls.");
  if(File.Exists(dest)){
   if((File.GetAttributes(dest)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected link in the steering folder.");
   if(Engine.Hash(dest)==fingerprint)return;
  }
  string tmp=dest+"."+Guid.NewGuid().ToString("N");
  try{
   File.Copy(source,tmp);
   if(Engine.Hash(tmp)!=fingerprint)throw new IOException("Steering files changed while copying.");
   if(File.Exists(dest))File.Replace(tmp,dest,null);else File.Move(tmp,dest);
  }finally{if(File.Exists(tmp))File.Delete(tmp);}
 }
 internal static string Prepare(string original){
  if(!Available)throw new IOException("The optional Steering folder is missing. Untick Steering assist or extract the complete Windows ZIP.");
  var src=Path.GetDirectoryName(original);
  Directory.CreateDirectory(Folder);
  if((File.GetAttributes(Folder)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected link in the steering folder.");
  Install(original,"8a7a7fedd222bf985b51191000557f9ee2ffb033be02c6c59594dbbec013cd41",Exe);
  Install(Path.Combine(src,"SDL_net.dll"),"2f39dc04acbecf47efa45034891602b6ea7bf6fd2f27b5c0a5ca8d7fb155c929",Path.Combine(Folder,"SDL_net.dll"));
  Install(Library,Expected(),Path.Combine(Folder,"SDL.dll"));
  return Exe;
 }
 internal static void Configure(ProcessStartInfo si,Stick settings,bool steamGL){
  // SDL 1.2's DirectInput mouse driver can confine the pointer as it
  // crosses an unfocused window. Keep OpenGL, but take keyboard and mouse
  // events through WinDIB in this child only. WinMM still reads the stick.
  if(steamGL)si.EnvironmentVariables["SDL_VIDEODRIVER"]="windib";
  si.EnvironmentVariables["SC_CENTER_X"]=((settings.x-64)*512).ToString(CultureInfo.InvariantCulture);
  si.EnvironmentVariables["SC_CENTER_Y"]=((settings.y-64)*512).ToString(CultureInfo.InvariantCulture);
  si.EnvironmentVariables["SC_PITCH_ZONE_UP"]=((settings.y-settings.Ymin)*512).ToString(CultureInfo.InvariantCulture);
  si.EnvironmentVariables["SC_PITCH_ZONE_DOWN"]=((settings.Ymax-settings.y+1)*512).ToString(CultureInfo.InvariantCulture);
  si.EnvironmentVariables["SC_PITCH_EDGE_UP"]=((settings.y-settings.top)*512).ToString(CultureInfo.InvariantCulture);
  si.EnvironmentVariables["SC_PITCH_EDGE_DOWN"]=((settings.bottom-settings.y+1)*512).ToString(CultureInfo.InvariantCulture);
 }
}
