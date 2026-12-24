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
  return (enhanced?"":" --original")+((flags&1)!=0?" --cm-hud":"")+((flags&2)!=0?" --cm-rumble":"")+((flags&4)!=0?" --weapon-rumble":"")+((flags&8)!=0?" --damage-rumble":"")+((flags&16)!=0?" --burner-rumble":"")+((flags&32)!=0?" --landing-rumble":"")+((flags&128)!=0?" --gear-rumble":"");
 }
 // The Steam desktop and a receiver both show up as devices with no pad
 // attached. Accept only a fresh controller-state report. Never use the
 // printable-card guess as evidence that we may send output to the grips.
 internal static string ProbeRadio(){
  if(!Available)return "";
  try{
   Check();
   var start=new ProcessStartInfo(Path.Combine(Folder,"Air.exe"),"--probe-radio"){
    WorkingDirectory=Folder,UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true};
   using(var p=Process.Start(start)){
    if(!p.WaitForExit(3000)){try{p.Kill();}catch{}return "";}
    var key=p.StandardOutput.ReadToEnd().Trim();
    ulong number;
    if(p.ExitCode==0&&UInt64.TryParse(key,out number)&&number!=0&&key==number.ToString())return key;
   }
  }catch{}
  return "";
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
 internal static ProcessStartInfo Prepare(bool floppy,bool analog,bool assist,bool sortie,bool ai,bool distant,Stick settings,bool roland=false){
  Check();
  var pair=roland?Roland.Find(Roland.Selected):null;
  if(roland&&pair==null)throw new IOException("Select your ROMs or choose AdLib in Launch options.");
  string loader=sortie?"cd DRILL12\r\nsortie.exe":ai?"ai12.exe":"sccd.exe";
  string[] conf={"[dosbox]","memsize=16","machine=svga_s3","[cpu]","core=auto","cycles=fixed 26500","[sblaster]","irq=5",
   "[midi]",roland?"mpu401=intelligent":"mididevice=none","[joystick]",analog?"joysticktype=2axis":"joysticktype=none","timed=false",
   "[autoexec]",roland?"@echo off\r\nmixer master 70 > nul":"@echo off","mount c .","imgmount d \""+(floppy?"FLOPPY":"CD")+".ISO\" -t iso -fs iso","c:",loader,"exit"};
  var path=Path.Combine(Engine.Profile,"FDVIEW.conf");
  if(File.Exists(path)&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected scenery configuration link.");
  File.WriteAllLines(path,conf,Encoding.ASCII);
  var si=new ProcessStartInfo(Path.Combine(Folder,"Air.exe"),(floppy?"--floppy ":"")+(analog?"--stick ":"")+(assist?"":"--raw ")+(distant?"--buildings":"")){
   WorkingDirectory=Engine.Profile,UseShellExecute=false,CreateNoWindow=true};
  if(roland){
   si.EnvironmentVariables["FD_ROLAND"]=Roland.Dir;
   si.Arguments+=" --"+pair[0]+(sortie?" --sortie":"");
  }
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
 static readonly string[] FeedbackControls={"CMHud","CMRumble","WeaponRumble","DamageRumble","BurnerRumble","LandingRumble","GearRumble"};

 // Bit 64 already stores Roland music in existing previews.
 static int FeedbackBit(int index){return index==6?128:1<<index;}
 int FeedbackFlags { get {
  int flags=Roland.Selected=="adlib"?0:64;
  for(int i=0;i<FeedbackControls.Length;i++)if(Get<CheckBox>(FeedbackControls[i]).IsChecked==true)flags|=FeedbackBit(i);
  return flags;
 }}
 Action refreshSound;
 bool SteamLaunch(){
  // A running Steam client by itself doesn't activate this game's layout.
  return cliMode=="--steam"&&SteamIntegration.Running()&&
   new[]{"SteamAppId","SteamGameId","SteamOverlayGameId","SteamClientLaunch"}.Any(k=>!String.IsNullOrEmpty(Environment.GetEnvironmentVariable(k)));
 }
 string gripKey="",gripPreference="";
 int gripProbe;
 string GripFile {get{return Path.Combine(Engine.Root,"grip-radio.txt");}}
 internal static bool GripRoute(FlightPort d,int count,int native){
  if(native!=0||count>1)return false;
  // Keyboard layouts need no virtual joystick. The Joystick layout is
  // normally represented by Steam's single virtual Xbox 360 controller.
  if(count==0)return d==null;
  if(d==null)return false;
  return (d.vid==0x045e&&d.pid==0x028e)||
    (d.vid==0x28de&&(d.pid==0x1302||d.pid==0x1304||d.pid==0x1305||d.pid==0x11ff));
 }
 bool RadioRoute {get{
  if(test||!Scenery.Available||!GripRoute(active,ports.Count,NativeProfile))return false;
  // A physical Xbox pad outside Steam looks like Steam's virtual 360.
  return active==null||active.vid!=0x045e||SteamLaunch();
 }}
 async void ProbeGrips(){
  var box=Get<CheckBox>("GripRadio");
  int serial=++gripProbe;
  box.Visibility=Visibility.Collapsed;gripKey="";
  if(!RadioRoute)return;
  string token=await System.Threading.Tasks.Task.Run(()=>Scenery.ProbeRadio());
  if(serial!=gripProbe||working||(sheetName!="Preflight"&&sheetName!="FeedbackPane")||token==""||!RadioRoute)return;
  gripKey=token;
  box.IsChecked=token==gripPreference;
  box.Visibility=Visibility.Visible;FeedbackText();
 }
 void WireGrips(){
  if(test)return;
  try{
   if(File.Exists(GripFile)&&(File.GetAttributes(GripFile)&FileAttributes.ReparsePoint)==0)
    gripPreference=File.ReadAllText(GripFile).Trim();
  }catch{}
  var box=Get<CheckBox>("GripRadio");
  box.Click+=(s,e)=>{
   try{
    if(gripKey==""||!RadioRoute){box.IsChecked=false;return;}
    Directory.CreateDirectory(Engine.Root);
    if(File.Exists(GripFile)&&(File.GetAttributes(GripFile)&FileAttributes.ReparsePoint)!=0)
     throw new IOException("Unexpected link in the radio setting.");
    string choice=box.IsChecked==true?gripKey:"";
    File.WriteAllText(GripFile,choice);
    gripPreference=choice;FeedbackText();
   }catch(Exception ex){box.IsChecked=gripPreference==gripKey;Status("Couldn't save the grip setting. "+ex.Message,false);}
  };
 }
 static readonly string[] MusicIds={"adlib","mt32","cm32l"};
 int MusicIndex {get{return Math.Max(0,Array.IndexOf(MusicIds,Roland.Selected));}}
 void FeedbackText(){
  int count=FeedbackControls.Skip(1).Count(n=>Get<CheckBox>(n).IsChecked==true);
  var radio=Get<CheckBox>("GripRadio");
  string summary=count==0?"Rumble off":count==1?"1 rumble effect":count+" rumble effects";
  summary+=Get<CheckBox>("CMHud").IsChecked==true?"   ·   HUD count on":"   ·   HUD count off";
  if(radio.Visibility==Visibility.Visible)summary+=radio.IsChecked==true?"   ·   Grip radio on":"   ·   Grip radio off";
  Get<TextBlock>("FeedbackSummary").Text=summary;
 }
 // Older previews had no landing gear switch. Apply the new pair of
 // defaults once, then honour even an explicitly saved zero. Keep the
 // numeric file readable by earlier launchers sharing the preview profile.
 static int SavedFeedback(string path){
  const int wheels=32|128;
  if(!File.Exists(path))return 1|2|4|8|16|wheels; // Music still follows the player’s selection.
  int value;
  if((File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0||
     !Int32.TryParse(File.ReadAllText(path),out value)||value<0||value>255)return 0;
  return File.Exists(path+".wheels")?value:value|wheels;
 }
 void WireFeedback(){
  WireGrips();
  var boxes=FeedbackControls.Select(name=>Get<CheckBox>(name)).ToArray();
  foreach(var box in boxes)box.IsEnabled=Scenery.Available;
  var choice=Get<ComboBox>("MusicChoice");
  var pick=Get<Button>("AddRoms");
  choice.IsEnabled=pick.IsEnabled=Scenery.Available;
  var help=Get<TextBlock>("SoundInfo");
  var outcome=Get<TextBlock>("RomResult");
  string wanted=null;
  bool refreshing=false;
  var path=Path.Combine(Engine.Root,"countermeasures.txt");
  if(!test&&Scenery.Available)try{
   int value=SavedFeedback(path);
   for(int i=0;i<boxes.Length;i++)boxes[i].IsChecked=(value&FeedbackBit(i))!=0;
   Roland.Selected=Roland.Preferred(value);
  }catch(Exception ex){Status(ex.Message,false);}
  Action<string,bool> message=(text,good)=>{
   outcome.Text=text;outcome.Foreground=Tint(good?"#86DFCD":"#FFD087");
  };
  Action refresh=()=>{
   FeedbackText();
   if(choice.IsDropDownOpen||refreshing)return;
   refreshing=true;
   try{
    var mt=test?null:Roland.Find("mt32");var cm=test?null:Roland.Find("cm32l");
    choice.ItemsSource=new[]{"AdLib  ·  Built in","Roland MT-32"+(mt==null?"  ·  Add ROMs":"  ·  "+mt[1]),
     "Roland CM-32L"+(cm==null?"  ·  Add ROMs":"  ·  "+cm[1])};
    choice.SelectedIndex=MusicIndex;
    string ready=mt!=null&&cm!=null?"MT-32 and CM-32L are ready.":mt!=null?"MT-32 is ready.":cm!=null?"CM-32L is ready.":"";
    foreach(var item in new[]{"ConfigRomReady","StudioRomReady"})
     Get<TextBlock>(item).Text=ready!=""?ready:"Drop your ZIP or both files here.";
    if(sheetName!="RomPane")message(ready,true);
    help.Text="We reckon the music sounds much better on a Roland. "+(mt==null&&cm==null?"AdLib works straight away.":"Try it in Asset Studio.");
   }finally{refreshing=false;}
  };
  refreshSound=refresh;
  refresh();
  Action<string,string> guide=(opener,requested)=>{
   wanted=requested;
   Get<Border>("RomFiles").Visibility=Visibility.Collapsed;
   Get<Button>("RomExamples").Content="Show example filenames";
   refresh();
   OpenOption("RomPane",opener,"AddRoms");
   if(wanted!=null)message("Add your "+(wanted=="mt32"?"MT-32":"CM-32L")+" files to use this sound card.",false);
  };
  foreach(var item in new[]{"ConfigRomHelp","StudioRomHelp","FlightRomHelp"})Get<Button>(item).Click+=(s,e)=>guide(item,null);
  Get<Button>("RomExamples").Click+=(s,e)=>{
   var files=Get<Border>("RomFiles");
   bool more=files.Visibility!=Visibility.Visible;
   files.Visibility=more?Visibility.Visible:Visibility.Collapsed;
   Get<Button>("RomExamples").Content=more?"Hide example filenames":"Show example filenames";
  };
  if(test||!Scenery.Available)return;
  win.Activated+=(s,e)=>{if(!working&&sheetName!=null)refresh();};
  RoutedEventHandler save=(s,e)=>{
   FeedbackText();
   try{
    Directory.CreateDirectory(Engine.Root);
    if(File.Exists(path)&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected feedback preference link.");
    File.WriteAllText(path,FeedbackFlags.ToString());
    if(!File.Exists(path+".wheels"))using(File.Open(path+".wheels",FileMode.CreateNew,FileAccess.Write)){}
   }catch(Exception ex){Status("Could not save feedback settings. "+ex.Message,false);}
  };
  foreach(var box in boxes){box.Checked+=save;box.Unchecked+=save;}
  Action commit=()=>{
   int next=choice.SelectedIndex;
   if(refreshing||next<0||next>=MusicIds.Length||next==MusicIndex)return;
   string model=MusicIds[next];
   try{
    if(next!=0&&Roland.Find(model)==null){
     choice.SelectedIndex=MusicIndex;
     guide("MusicChoice",model);return;
    }
    Roland.Remember(model);save(null,null);refresh();
   }catch(Exception ex){refresh();Error(ex);}
  };
  choice.DropDownClosed+=(s,e)=>commit();
  choice.SelectionChanged+=(s,e)=>{if(!choice.IsDropDownOpen&&!refreshing)commit();};
  Action<string[]> add=paths=>{
   bool flight=sheetName=="Preflight"||parentSheet=="Preflight";
   string request=sheetName=="RomPane"?wanted:null;
   try{
    string first;lock(typeof(Roland)){first=Roland.Import(paths);}
    string use=request??first;
    if(request!=null&&Roland.Find(request)==null){
     refresh();message("Those files are for the other Roland. Add the "+(request=="mt32"?"MT-32":"CM-32L")+" pair, or go back and choose the other model.",false);return;
    }
    if(flight){Roland.Remember(use);save(null,null);}
    refresh();wanted=null;
    message(flight?(use=="mt32"?"MT-32":"CM-32L")+" is selected. Go back to start your flight.":"Ready to use in Launch options and Asset Studio.",true);
    Status("Roland music is ready in Flight Deck and Asset Studio.",true);
   }catch(Exception ex){
    if(sheetName!="RomPane")guide(sheetName=="Preflight"?"FlightRomHelp":sheetName=="ConfigPane"?"ConfigRomHelp":"StudioRomHelp",null);
    message(ex is InvalidDataException?"That ZIP won’t open. Try another copy or select both files together.":ex.Message,false);
   }
  };
  foreach(var name in new[]{"StudioRomImport","ConfigRomImport","AddRoms"}){
   Get<Button>(name).Click+=(sender,e)=>{
    var dialog=new Microsoft.Win32.OpenFileDialog{Multiselect=true,Title="Choose the ZIP or both files from your Roland",Filter="Roland files or ZIP|*.rom;*.zip"};
    if(dialog.ShowDialog(win)==true)add(dialog.FileNames);
   };
  }
  foreach(var name in new[]{"Preflight","ConfigPane","AssetPane","RomPane"}){
   var area=Get<Grid>(name);
   area.AllowDrop=true;
   area.PreviewDragOver+=(s,e)=>{e.Effects=!working&&e.Data.GetDataPresent(DataFormats.FileDrop)?DragDropEffects.Copy:DragDropEffects.None;e.Handled=true;};
   area.PreviewDrop+=(s,e)=>{
    e.Handled=true;
    if(!working&&e.Data.GetDataPresent(DataFormats.FileDrop))add((string[])e.Data.GetData(DataFormats.FileDrop));
   };
  }
 }
 void WireGraphics(){
  WireFeedback();
  var box=Get<CheckBox>("Enhanced");var far=Get<CheckBox>("Distant");
  var path=Path.Combine(Engine.Root,"graphics.txt");
  box.IsEnabled=Scenery.Available;
  if(!box.IsEnabled)box.ToolTip="Enhanced scenery needs the complete 64-bit Windows ZIP.";
  string saved="buildings";
  try{if(!test && File.Exists(path))saved=File.ReadAllText(path);}catch{}
  box.IsChecked=box.IsEnabled&&(saved=="enhanced"||saved=="buildings");
  far.IsChecked=Enhanced&&saved=="buildings";
  Action refresh=()=>{
   far.IsEnabled=Enhanced&&!working;
   if(!Enhanced&&far.IsChecked==true)far.IsChecked=false;
   far.Tag=Enhanced?"Extend the view of towns and bases":"Requires enhanced scenery";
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


// Identify complete ROM images by content. The archive never controls an output path.
// Both the imported pair and the selected music setting stay in the local Flight Deck profile.
internal static class Roland {
 internal static readonly string[] Names={"_CONTROL.ROM","_PCM.ROM"};
 internal static string Dir { get {return Path.Combine(Engine.Root,"Roland");} }
 static readonly string[][] Pairs={
  new[]{"mt32","1.07","a73a06c23ed38370e58a11fb1b86f7ea4c547061a60d7aa62bae446235fd2dff","d9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238"},
  new[]{"mt32","2.07","a1ee6ac3190bb94daeae1785b1c4b0f91dc1648880ecef0772df794f20673dfb","d9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238"},
  new[]{"mt32","2.06","91332e9baeb64971433497a5060b5f5aa5324a8bdf2db8e24a049386cf32bc7c","d9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238"},
  new[]{"mt32","2.04","a5339b966142dd2ca0e49b7c4cc1307510a753ea3331c85355706d306ac01d86","d9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238"},
  new[]{"mt32","1.06","1942ad350727dad28f986f89f473e5fb86b17aabf9c9b91fd1382ad6767b83a6","d9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238"},
  new[]{"mt32","1.05","a476d2f8273c06ffba54f6c828eb8184b44d89a6aed38a26dfd9096a2c8cc11a","d9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238"},
  new[]{"mt32","1.04","c0ea149eaadc48049572ec429e45f90ab1bb75f1ed07000c636fc0124b64da23","d9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238"},
  new[]{"cm32l","1.02","08d68695e5bff6bbcbb751d6e4453db9f5ead0b5f41e86480798a04376dfe090","0dc50190bb7ea3fb212c970346b771a511772b528801e7eda6d27efda8c40698"},
  new[]{"cm32l","1.00","c8aea5fb1b28183523601bbc5fd7e2f48397c1cb26f8687d240333c2190e83e2","0dc50190bb7ea3fb212c970346b771a511772b528801e7eda6d27efda8c40698"}
 };
 internal static string[] Find(string kind=null){
  if(!Directory.Exists(Dir))return null;
  if((File.GetAttributes(Dir)&FileAttributes.ReparsePoint)!=0)return null;
  foreach(string family in new[]{"mt32","cm32l"}){
   if(kind!=null&&kind!=family)continue;
   var paths=Names.Select(n=>Path.Combine(Dir,family.ToUpperInvariant()+n)).ToArray();
   if(paths.Any(p=>!File.Exists(p)||(File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0||new FileInfo(p).Length>1048576))continue;
   var id=paths.Select(p=>Engine.Hash(p)).ToArray();
   var match=Pairs.FirstOrDefault(row=>row[0]==family&&row[2]==id[0]&&row[3]==id[1]);
   if(match!=null)return match;
  }
  return null;
 }
 internal static string Selected="adlib";
 static string Preference {get{return Path.Combine(Engine.Root,"music-device.txt");}}
 internal static void Remember(string kind){
  Directory.CreateDirectory(Engine.Root);
  if(File.Exists(Preference)&&(File.GetAttributes(Preference)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected music preference link.");
  File.WriteAllText(Preference,kind);Selected=kind;
 }
 internal static string Preferred(int flags){
  if(flags<0||flags>255||(flags&64)==0)return "adlib";
  if(File.Exists(Preference)&&(File.GetAttributes(Preference)&FileAttributes.ReparsePoint)==0){
   string value=File.ReadAllText(Preference).Trim();
   return (value=="mt32"||value=="cm32l")&&Find(value)!=null?value:"adlib";
  }
  var prior=Find();return prior==null?"adlib":prior[0];
 }
 internal static string Info(){
  var mt=Find("mt32");var cm=Find("cm32l");
  return new System.Web.Script.Serialization.JavaScriptSerializer().Serialize(new{selected=Selected,mt32=mt==null?null:mt[1],cm32l=cm==null?null:cm[1]});
 }
 // Only the two verified local pairs are addressable by this Studio session.
 internal static byte[] ReadPart(string request){
  foreach(string family in new[]{"mt32","cm32l"})for(int j=0;j<2;j++){
   if(request!="synth/"+family+(j==0?"/control":"/pcm"))continue;
   var pair=Find(family);if(pair==null)return null;
   var bytes=File.ReadAllBytes(Path.Combine(Dir,family.ToUpperInvariant()+Names[j]));
   return Engine.Hash(bytes)==pair[j+2]?bytes:null;
  }
  return null;
 }
 internal static string[] Install(string zip){return Find(Import(new[]{zip}));}
 internal static string Import(string[] sources){
  var images=new System.Collections.Generic.Dictionary<string,byte[]>();
  if(sources.Length==1&&sources[0].EndsWith(".zip",StringComparison.OrdinalIgnoreCase)){
   var zip=sources[0];
   if(new FileInfo(zip).Length>33554432)throw new IOException("Choose a ROM ZIP under 32 MB.");
   using(var archive=System.IO.Compression.ZipFile.OpenRead(zip)){
    if(archive.Entries.Count>128)throw new IOException("Too many files in this ROM ZIP.");
    foreach(var entry in archive.Entries){
     if(!entry.Name.EndsWith(".rom",StringComparison.OrdinalIgnoreCase)||!new long[]{65536,131072,524288,1048576}.Contains(entry.Length))continue;
     using(var stream=entry.Open())using(var reader=new BinaryReader(stream)){
      var data=reader.ReadBytes((int)entry.Length);
      if(data.Length!=entry.Length||stream.ReadByte()!=-1)throw new IOException("Incorrect ROM length.");
      var digest=Engine.Hash(data);
      if(Pairs.Any(row=>row[2]==digest||row[3]==digest))images[digest]=data;
     }
    }
   }
  }else{
   if(sources.Length>128||sources.Any(p=>!p.EndsWith(".rom",StringComparison.OrdinalIgnoreCase)))throw new IOException("Choose one ZIP or select your control and PCM files together.");
   foreach(var path in sources){
    var file=new FileInfo(path);
    if(!new long[]{65536,131072,524288,1048576}.Contains(file.Length))continue;
    var data=File.ReadAllBytes(path);images[Engine.Hash(data)]=data;
   }
  }
  var ready=Pairs.Where(row=>images.ContainsKey(row[2])&&images.ContainsKey(row[3])).GroupBy(row=>row[0]).Select(group=>group.First()).ToArray();
  if(ready.Length==0)throw new IOException("I couldn’t find a matching pair. Pick the CONTROL and PCM files for the same Roland together, or try the original ZIP.");
  Directory.CreateDirectory(Dir);if((File.GetAttributes(Dir)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected Roland folder link.");
  Directory.CreateDirectory(Path.Combine(Dir,"soundfonts"));
  foreach(var pair in ready){
   if(Find(pair[0])!=null)continue; // Keep a working pair, even if a different revision is supplied.
   var targets=Names.Select(n=>Path.Combine(Dir,pair[0].ToUpperInvariant()+n)).ToArray();
   for(int j=0;j<2;j++)if(File.Exists(targets[j])&&
     ((File.GetAttributes(targets[j])&FileAttributes.ReparsePoint)!=0||Engine.Hash(targets[j])!=pair[j+2]))
    throw new IOException("A different ROM is already in "+Dir+". Back it up before replacing it.");
   for(int j=0;j<2;j++)if(!File.Exists(targets[j])){
    var data=images[pair[j+2]];
    using(var f=new FileStream(targets[j],FileMode.CreateNew,FileAccess.Write))f.Write(data,0,data.Length);
   }
  }
  return ready[0][0];
 }
}
