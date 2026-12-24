using System;
using System.IO;
using System.Diagnostics;
using System.Reflection;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows;
using Microsoft.Win32;

// Shared by Setup, Uninstall and Flight Deck. Build a report from facts we
// recognise. Never copy exception messages, command lines, paths or names.
internal static class Fixer {
 [DllImport("winmm.dll")] static extern uint joyGetNumDevs();
 [DllImport("winmm.dll")] static extern uint joyGetPosEx(uint id,[In,Out] uint[] state);
 [DllImport("winmm.dll")] static extern uint joyGetDevCapsA(UIntPtr id,[Out] byte[] caps,uint size);
 [DllImport("xinput1_4.dll")] static extern uint XInputGetCapabilities(uint id,uint flags,[Out] byte[] caps);
 [StructLayout(LayoutKind.Sequential)]
 struct Raw {public IntPtr handle;public uint kind;}
 [DllImport("user32.dll")] static extern uint GetRawInputDeviceList([Out] Raw[] devices,ref uint count,uint size);
 [DllImport("user32.dll")] static extern uint GetRawInputDeviceInfoW(IntPtr handle,uint command,[In,Out] uint[] info,ref uint size);
 static string last="";
 internal static string Stage="startup";
 internal static string Settings="";
 static string Yes(bool b){return b?"yes":"no";}
 static string Location(string kind){
  return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                      "Strike Commander - Flight Deck","Fixer reports",kind);
 }
 static void ReadPads(StringBuilder lines){
  // Restrict the inventory to joystick usages and known Valve pad interfaces.
  // The device path can contain a serial number. We never request it.
  try{
   uint n=0,bytes=(uint)Marshal.SizeOf(typeof(Raw));
   if(GetRawInputDeviceList(null,ref n,bytes)==0&&n>0&&n<=512){
    var devices=new Raw[n];
    var controllers=new HashSet<string>();
    if(GetRawInputDeviceList(devices,ref n,bytes)!=UInt32.MaxValue)
     foreach(Raw d in devices){
      if(d.kind!=2)continue;
      uint size=32;
      var data=new uint[8];data[0]=size;
      if(GetRawInputDeviceInfoW(d.handle,0x2000000b,data,ref size)==UInt32.MaxValue)continue;
      uint page=data[5]&65535,usage=data[5]>>16;
      bool valve=data[2]==0x28de&&(data[3]==0x1302||data[3]==0x1304||data[3]==0x1305||data[3]==0x1205);
      if((page==1&&(usage==4||usage==5||usage==8))||(valve&&page==0xff00))
       controllers.Add(String.Format("{0:x4}:{1:x4}",data[2]&65535,data[3]&65535));
      if(controllers.Count>=8)break;
     }
    if(controllers.Count>0)lines.AppendLine("HID interfaces "+String.Join(" ",controllers));
   }
  }catch{lines.AppendLine("HID check unavailable");}
  int count=0;
  try{
   for(uint n=0;n<Math.Min(joyGetNumDevs(),16u);n++){
    // Request no axis/button values. Only the connection result is used.
    uint[] state=new uint[13];state[0]=52;
    if(joyGetPosEx(n,state)!=0)continue;
    var cap=new byte[404];
    if(joyGetDevCapsA(new UIntPtr(n),cap,(uint)cap.Length)!=0)continue;
    if(++count<=6)lines.AppendLine(String.Format("Joy {0} {1:x4}:{2:x4} axes {3} buttons {4} POV {5}",
      n+1,BitConverter.ToUInt16(cap,0),BitConverter.ToUInt16(cap,2),
      BitConverter.ToUInt32(cap,104),BitConverter.ToUInt32(cap,60),Yes((cap[96]&16)!=0)));
   }
   lines.AppendLine("WinMM connected "+count);
  }catch{lines.AppendLine("WinMM unavailable");}
  try{
   var slots=new List<string>();
   for(uint i=0;i<4;i++){
    byte[] caps=new byte[20];
    if(XInputGetCapabilities(i,0,caps)==0)
     slots.Add(String.Format("#{0} type {1} FFB {2}",i+1,caps[1],Yes((caps[2]&1)!=0)));
   }
   lines.AppendLine("XInput "+(slots.Count==0?"none":String.Join(", ",slots)));
  }catch{lines.AppendLine("XInput 1.4 unavailable");}
 }
 static string Kind(Exception ex){
  var pieces=new List<string>();
  for(int n=0;n<3&&ex!=null;n++,ex=ex.InnerException){
   string type=ex.GetType().Name;
   var where="";
   var frames=new StackTrace(ex,false).GetFrames();
   if(frames!=null)foreach(var f in frames){
    MethodBase m=f.GetMethod();
    if(m==null||m.Module.Assembly!=typeof(Fixer).Assembly)continue;
    where=" method "+m.MetadataToken.ToString("X")+"+"+f.GetILOffset().ToString("X");break;
   }
   var io=ex as System.ComponentModel.Win32Exception;
   string extra=io==null?"":" Win32 "+io.NativeErrorCode;
   var network=ex as System.Net.WebException;
   if(network!=null)extra+=" "+network.Status;
   pieces.Add(type+" 0x"+ex.HResult.ToString("X8")+extra+where);
  }
  return String.Join(" > ",pieces);
 }
 internal static string Collect(string kind,Exception e){
  var lines=new StringBuilder();
  lines.AppendLine("The Fixer Upper 2.1.4 Preview 1 / "+kind);
  lines.AppendLine(DateTime.UtcNow.ToString("yyyy-MM-dd HH:mm")+" UTC / "+Stage);
  if(e!=null)lines.AppendLine("Error "+Kind(e));
  if(Settings.Length>0)lines.AppendLine(Settings);
  string build="?";
  try{
   int b;
   if(Int32.TryParse(Registry.GetValue(@"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows NT\CurrentVersion","CurrentBuildNumber","") as string,out b))build=b.ToString();
  }catch{}
  lines.AppendLine("Windows "+build+" OS "+(Environment.Is64BitOperatingSystem?64:32)+" app "+(IntPtr.Size*8)+" CLR "+Environment.Version);
  try{
   var running=Process.GetProcessesByName("steam");
   lines.AppendLine("Steam running "+Yes(running.Length!=0)+" Steam launch ID present "+Yes(!String.IsNullOrEmpty(Environment.GetEnvironmentVariable("SteamAppId"))||!String.IsNullOrEmpty(Environment.GetEnvironmentVariable("SteamGameId"))));
   foreach(var p in running)p.Dispose();
   string steam=Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam","SteamPath",null) as string;
   if(!String.IsNullOrEmpty(steam))lines.AppendLine("Steam client "+Yes(File.Exists(Path.Combine(steam,"steam.exe")))+" userdata "+Yes(Directory.Exists(Path.Combine(steam,"userdata"))));
  }catch{lines.AppendLine("Steam check unavailable");}
  try{
   long mb=new DriveInfo(Path.GetPathRoot(Location(kind))).AvailableFreeSpace>>20;
   lines.AppendLine("Local free "+(mb<512?"<512MiB":mb<2048?"<2GiB":mb<10240?"<10GiB":"10+GiB"));
  }catch{}
  ReadPads(lines);
  return lines.ToString().Replace("\r","");
 }
 internal static string Write(string file,string data){
  Directory.CreateDirectory(Path.GetDirectoryName(file));
  string html;
  using(var s=Assembly.GetExecutingAssembly().GetManifestResourceStream("fixer-report"))
  using(var r=new StreamReader(s))html=r.ReadToEnd();
  File.WriteAllText(file+".txt",data);
  File.WriteAllText(file+".html",html.Replace("__REPORT__",Convert.ToBase64String(Encoding.ASCII.GetBytes(data))),Encoding.UTF8);
  return file+".html";
 }
 internal static void Record(string kind,Exception e){
  try{last=Write(Location(kind+"-error"),Collect(kind,e));}catch{last="";}
 }
 internal static void LabReport(string notes){
  try{
   string file=Write(Location("Rumble Lab"),Collect("Rumble Lab",null)+notes);
   Process.Start(new ProcessStartInfo(file){UseShellExecute=true});
  }catch(Exception e){MessageBox.Show("Couldn’t open your report. "+e.Message,"Rumble Lab");}
 }
 internal static void View(string kind,bool preferError){
  try{
   if(!preferError||!File.Exists(last))last=Write(Location(kind),Collect(kind,null));
   Process.Start(new ProcessStartInfo(last){UseShellExecute=true});
  }catch{
   MessageBox.Show("Couldn’t open your report. Check your default browser and free space.\n\n"+Location(kind)+"\n\nhttps://github.com/CoderBananna/strike-commander-flight-deck/issues/new","The Fixer Upper");
  }
 }
 internal static void Warn(string kind,Exception e){
  Record(kind,e);
  if(MessageBox.Show(e.Message+"\n\nOpen your report and QR code? Nothing is sent automatically.","Flight Deck  /  "+kind,MessageBoxButton.YesNo,MessageBoxImage.Warning)==MessageBoxResult.Yes)
   View(kind,true);
 }
}
