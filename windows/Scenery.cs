using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Windows;
using System.Windows.Controls;

// Keep the DOS profile and pilot identical in both display modes.
// Only the program that hosts DOSBox and its presentation settings change.
internal static class Scenery {
 internal static readonly string Folder=Path.Combine(Engine.Here,"Scenery","Engine");
 internal static bool Available { get {return Environment.Is64BitOperatingSystem && File.Exists(Path.Combine(Folder,"Air.exe")) && System.Reflection.Assembly.GetExecutingAssembly().GetManifestResourceNames().Contains("scenery.sha256");} }
 internal static string FeedbackOptions(int flags,bool enhanced){
  return (enhanced?"":" --original")+((flags&1)!=0?" --cm-hud":"")+((flags&2)!=0?" --cm-rumble":"")+((flags&4)!=0?" --weapon-rumble":"")+((flags&8)!=0?" --damage-rumble":"");
 }
 internal static void Check(){
  if(!Available)throw new IOException("Extract the complete 64-bit Windows release to use enhanced scenery. Original graphics are always available.");
  using(var r=new StreamReader(Engine.Resource("scenery.sha256"))){
   string line;
   while((line=r.ReadLine())!=null){
    if(line.Length<66)throw new IOException("Incomplete scenery manifest.");
    string name=line.Substring(65),path=Path.Combine(Folder,name);
    if(!File.Exists(path)||!Engine.Hash(path).Equals(line.Substring(0,64),StringComparison.OrdinalIgnoreCase))
     throw new IOException("Missing or changed scenery file "+name+". Extract the complete release or select original graphics.");
   }
  }
 }
 internal static ProcessStartInfo Prepare(bool floppy,bool analog,bool assist,bool sortie,bool ai,bool distant,Stick settings){
  Check();
  string loader=sortie?"cd DRILL12\r\nsortie.exe":ai?"ai12.exe":"sccd.exe";
  string[] conf={"[dosbox]","memsize=16","machine=svga_s3","[cpu]","core=auto","cycles=fixed 26500","[sblaster]","irq=5",
   "[midi]","mididevice=none","[joystick]",analog?"joysticktype=2axis":"joysticktype=none","timed=false",
   "[autoexec]","@echo off","mount c .","imgmount d \""+(floppy?"FLOPPY":"CD")+".ISO\" -t iso -fs iso","c:",loader,"exit"};
  var path=Path.Combine(Engine.Profile,"FDVIEW.conf");
  if(File.Exists(path)&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected scenery configuration link.");
  File.WriteAllLines(path,conf,Encoding.ASCII);
  var si=new ProcessStartInfo(Path.Combine(Folder,"Air.exe"),(floppy?"--floppy ":"")+(analog?"--stick ":"")+(assist?"":"--raw ")+(distant?"--buildings":"")){
   WorkingDirectory=Engine.Profile,UseShellExecute=false,CreateNoWindow=true};
  if(assist){
   Steering.Configure(si,settings,false);
   si.EnvironmentVariables["SC_ROLL_ZONE_LEFT"]=((settings.x-settings.Xmin)*512).ToString();
   si.EnvironmentVariables["SC_ROLL_ZONE_RIGHT"]=((settings.Xmax-settings.x+1)*512).ToString();
  }
  return si;
 }
}
partial class Flight {
 bool Enhanced {get{return Get<CheckBox>("Enhanced").IsChecked==true;}}
 bool Distant {get{return Enhanced && Get<CheckBox>("Distant").IsChecked==true;}}
 int FeedbackFlags { get {
  return (Get<CheckBox>("CMHud").IsChecked==true?1:0)|(Get<CheckBox>("CMRumble").IsChecked==true?2:0)|(Get<CheckBox>("WeaponRumble").IsChecked==true?4:0)|(Get<CheckBox>("DamageRumble").IsChecked==true?8:0);
 }}
 void WireFeedback(){
  var hud=Get<CheckBox>("CMHud");var rumble=Get<CheckBox>("CMRumble");
  var weapons=Get<CheckBox>("WeaponRumble");var damage=Get<CheckBox>("DamageRumble");
  hud.IsEnabled=rumble.IsEnabled=weapons.IsEnabled=damage.IsEnabled=Scenery.Available;
  if(!hud.IsEnabled||test)return;
  var path=Path.Combine(Engine.Root,"countermeasures.txt");
  int value=0;
  try{
   if(File.Exists(path)&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)==0)Int32.TryParse(File.ReadAllText(path),out value);
  }catch{}
  if(value>=0&&value<=15){hud.IsChecked=(value&1)!=0;rumble.IsChecked=(value&2)!=0;weapons.IsChecked=(value&4)!=0;damage.IsChecked=(value&8)!=0;}
  RoutedEventHandler save=(s,e)=>{
   try{
    Directory.CreateDirectory(Engine.Root);
    if(File.Exists(path)&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected feedback preference link.");
    File.WriteAllText(path,FeedbackFlags.ToString());
   }catch(Exception ex){Status("Could not save feedback settings. "+ex.Message,false);}
  };
  hud.Checked+=save;hud.Unchecked+=save;rumble.Checked+=save;rumble.Unchecked+=save;
  weapons.Checked+=save;weapons.Unchecked+=save;
  damage.Checked+=save;damage.Unchecked+=save;
 }
 void WireGraphics(){
  WireFeedback();
  var box=Get<CheckBox>("Enhanced");var far=Get<CheckBox>("Distant");
  var path=Path.Combine(Engine.Root,"graphics.txt");
  box.IsEnabled=Scenery.Available;
  if(!box.IsEnabled)box.ToolTip="Enhanced scenery needs the complete 64-bit Windows ZIP.";
  string saved="";
  try{if(!test && File.Exists(path))saved=File.ReadAllText(path);}catch{}
  box.IsChecked=box.IsEnabled&&(saved=="enhanced"||saved=="buildings");
  far.IsChecked=Enhanced&&saved=="buildings";
  Action refresh=()=>{
   far.IsEnabled=Enhanced&&!working;
   if(!Enhanced&&far.IsChecked==true)far.IsChecked=false;
   Get<TextBlock>("GraphicsInfo").Text=Enhanced?"1280 × 800   /   Extended terrain   ·   Ctrl+F12 compares views":"Original graphics   /   Tick to extend terrain and render at 1280 × 800";
   Get<TextBlock>("MissionGraphics").Text=Enhanced?"Enhanced scenery   ·   Practice leaves your saves untouched.":"Original graphics   ·   Practice leaves your saves untouched.";
  };
  RoutedEventHandler change=(s,e)=>{
   refresh();
   if(!test)try{
    Directory.CreateDirectory(Engine.Root);
    if(File.Exists(path)&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected display preference link.");
    File.WriteAllText(path,Distant?"buildings":Enhanced?"enhanced":"original");
   }catch(Exception ex){Status("Could not save display setting. "+ex.Message,false);}
  };
  box.Checked+=change;box.Unchecked+=change;far.Checked+=change;far.Unchecked+=change;refresh();
 }
}

