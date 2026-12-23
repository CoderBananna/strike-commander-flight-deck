using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using Microsoft.Win32;

internal sealed class FlightPort {
 internal int id,vid,pid,ordinal;
 internal string name;
 internal string Key { get { return String.Format("{0:x4}-{1:x4}-{2}",vid,pid,ordinal); } }
 internal int Model { get {
  switch(Key.Substring(0,9)){
   case "046d-c215":return 1;
   case "044f-b10a":return 2;
   case "044f-b108":return 3;
   default:return 0;
  }
 }}
 internal static readonly string[] Profiles={"Steam Input / own buttons","Logitech Extreme 3D Pro","Thrustmaster T.16000M","T.Flight HOTAS X","Generic joystick"};
 internal static readonly string[] Cards={"","extreme","t16000","hotasx","generic","triton","neptune","steamcontroller_gordon","xboxone","xbox360","ps4","ps5","switch_pro"};
 internal static readonly string[] Names={"Automatic","Logitech Extreme 3D Pro","Thrustmaster T.16000M","T.Flight HOTAS X","Generic joystick","Steam Controller","Steam Deck","Original Steam Controller","Xbox One / Series","Xbox 360","DualShock 4","DualSense","Switch Pro"};
 internal string Diagram(int profile,bool multiple){
  if(profile>0)return Cards[profile];
  if(Model>0)return Cards[Model];
  var exact=ConnectedPad.Identify(String.Format("VID_{0:X4}&PID_{1:X4} {2}",vid,pid,name));
  // A lone Steam virtual XInput pad may be backed by a different physical device.
  if(!multiple && exact.StartsWith("xbox"))return ConnectedPad.Detect();
  return exact;
 }
 public override string ToString(){return (id+1)+"   /   "+(Model>0?Profiles[Model]:name);}
 internal static string Product(uint id,byte[] caps){
  string fallback=System.Text.Encoding.Default.GetString(caps,4,32).Split('\0')[0];
  try{
   string reg=System.Text.Encoding.Default.GetString(caps,112,32).Split('\0')[0];
   string system=@"System\CurrentControlSet\Control\MediaProperties\PrivateProperties\Joystick\";
   foreach(var h in new[]{Registry.CurrentUser,Registry.LocalMachine}){
    using(var k=h.OpenSubKey(system+reg+@"\CurrentJoystickSettings")){
     if(k==null)continue;
     string oem=k.GetValue("Joystick"+(id+1)+"OEMName") as string;
     if(String.IsNullOrEmpty(oem))continue;
     using(var o=Registry.LocalMachine.OpenSubKey(system+@"OEM\"+oem)){
      if(o!=null)return (o.GetValue("OEMName") as string)??fallback;
     }
    }
   }
  }catch(Exception){}
  return String.IsNullOrEmpty(fallback)?"Controller":fallback;
 }
 internal static FlightPort Choose(List<FlightPort> ports,string preferred){
  return ports.FirstOrDefault(d=>d.Key==preferred)??ports.FirstOrDefault();
 }
 internal string Route(int profile){
  return String.Join(":",id,vid,pid,profile,0,0);
 }
}
partial class Flight {
 List<FlightPort> ports=new List<FlightPort>();
 FlightPort active;
 bool changingPorts,listening;
 int profile;
 string preferred="";
 readonly Dictionary<int,uint> heldPads=new Dictionary<int,uint>();
 string devicesDir{get{return Path.Combine(Engine.Root,"Controllers");}}
 string PreferredFile{get{return Path.Combine(devicesDir,"preferred.txt");}}
 string DeviceFile{get{return Path.Combine(devicesDir,active.Key+".txt");}}
 int NativeProfile {get{return IsAnalog&&UseExtreme&&active!=null?profile:0;}}
 void SaveDevice(Stick settings){
  if(test||active==null||changingPorts)return;
  Directory.CreateDirectory(devicesDir);
  File.WriteAllLines(DeviceFile,new[]{profile.ToString(),UseExtreme?"on":"off","",settings.Save()});
 }
 void ChooseDevice(FlightPort d,bool explicitChoice){
  changingPorts=true;
  try{
   active=d;Gameport.Active=d;
   if(d!=null&&explicitChoice){
    preferred=d.Key;
    if(!test){Directory.CreateDirectory(devicesDir);File.WriteAllText(PreferredFile,preferred);}
   }
   var choices=Get<ComboBox>("FlightDevice");
   choices.SelectedItem=d;
   Get<FrameworkElement>("DeviceRow").Visibility=ports.Count>1?Visibility.Visible:Visibility.Collapsed;
   var settings=d!=null&&!test&&File.Exists(DeviceFile)?File.ReadAllLines(DeviceFile):new string[0];
   int saved;
   profile=settings.Length>0&&Int32.TryParse(settings[0],out saved)&&saved>=0&&saved<=4?saved:d==null?0:d.Model;
   Get<ComboBox>("ButtonPreset").SelectedIndex=profile;
   Get<CheckBox>("ExtremeAuto").IsChecked=profile!=0&&(settings.Length<2||settings[1]=="on");
   if(d!=null){
    if(settings.Length>=4)stickSettings=Stick.Read(settings);
    else if(Directory.Exists(devicesDir)||ports.Count>1)stickSettings=new Stick();
   }
   Get<ComboBox>("CardChoice").SelectedIndex=0;
   Get<CheckBox>("ExtremeAuto").IsEnabled=profile!=0;
   if(explicitChoice&&profile>0)Get<RadioButton>("Analog").IsChecked=true;
  }finally{changingPorts=false;}
  if(explicitChoice||win.IsLoaded){ControlsChanged();SaveDevice(stickSettings);}
 }
 bool RefreshDevices(){
  if(test||working||listening||Showing("StickPane"))return false;
  var found=Gameport.Ports();
  if(found.Select(p=>p.id+":"+p.Key).SequenceEqual(ports.Select(p=>p.id+":"+p.Key)))return false;
  ports=found;
  changingPorts=true;
  Get<ComboBox>("FlightDevice").ItemsSource=ports;
  ChooseDevice(FlightPort.Choose(ports,preferred),false);
  return true;
 }
 void StopListening(){
  listening=false;heldPads.Clear();
  Get<Button>("Identify").Content="Press to identify";
 }
 bool IdentifyInput(){
  if(!listening)return false;
  foreach(var d in ports){
   uint mask=Gameport.Buttons(d.id),last;
   if(heldPads.TryGetValue(d.id,out last)&&(mask&~last)!=0){
    StopListening();ChooseDevice(d,true);return true;
   }
   heldPads[d.id]=mask;
  }
  return true;
 }
 void InitDevices(){
  if(!test&&File.Exists(PreferredFile))preferred=File.ReadAllText(PreferredFile).Trim();
  var preset=Get<ComboBox>("ButtonPreset");
  preset.ItemsSource=FlightPort.Profiles;preset.SelectedIndex=0;
  var card=Get<ComboBox>("CardChoice");
  card.ItemsSource=FlightPort.Names;card.SelectedIndex=0;
  RefreshDevices();
  if(active==null){Get<CheckBox>("ExtremeAuto").IsEnabled=false;Get<CheckBox>("ExtremeAuto").IsChecked=false;}
  Get<ComboBox>("FlightDevice").SelectionChanged+=(s,e)=>{
   var d=Get<ComboBox>("FlightDevice").SelectedItem as FlightPort;
   if(!changingPorts&&d!=null)ChooseDevice(d,true);
  };
  Get<Button>("Identify").Click+=(s,e)=>{
   if(listening){StopListening();return;}
   listening=true;IdentifyInput();Get<Button>("Identify").Content="Press any button…";
  };
  preset.SelectionChanged+=(s,e)=>{
   if(changingPorts||preset.SelectedIndex<0)return;
   profile=preset.SelectedIndex;
   var check=Get<CheckBox>("ExtremeAuto");
   check.IsEnabled=profile>0;check.IsChecked=profile>0;
   if(profile>0)Get<RadioButton>("Analog").IsChecked=true;
   card.SelectedIndex=0;ControlsChanged();SaveDevice(stickSettings);
  };
  win.Loaded+=(s,e)=>SaveDevice(stickSettings);
 }
 string ActiveDiagram(){
  int i=Get<ComboBox>("CardChoice").SelectedIndex;
  if(i>0)return FlightPort.Cards[i];
  if(profile>0)return FlightPort.Cards[profile];
  return active!=null?active.Diagram(profile,ports.Count>1):ConnectedPad.Detect();
 }
}
