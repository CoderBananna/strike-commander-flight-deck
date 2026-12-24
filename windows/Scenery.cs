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
  return (enhanced?"":" --original")+((flags&1)!=0?" --cm-hud":"")+((flags&2)!=0?" --cm-rumble":"")+((flags&4)!=0?" --weapon-rumble":"")+((flags&8)!=0?" --damage-rumble":"")+((flags&16)!=0?" --burner-rumble":"")+((flags&32)!=0?" --landing-rumble":"");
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
 static readonly string[] FeedbackControls={"CMHud","CMRumble","WeaponRumble","DamageRumble","BurnerRumble","LandingRumble"};
 static readonly string[] SoundControls={"MusicFM","MusicMT","MusicCM","AddRoms"};
 int FeedbackFlags { get {
  int flags=Roland.Selected=="adlib"?0:64;
  for(int i=0;i<FeedbackControls.Length;i++)if(Get<CheckBox>(FeedbackControls[i]).IsChecked==true)flags|=1<<i;
  return flags;
 }}
 void WireFeedback(){
  var boxes=FeedbackControls.Select(name=>Get<CheckBox>(name)).ToArray();
  foreach(var box in boxes)box.IsEnabled=Scenery.Available;
  foreach(var name in SoundControls)Get<Button>(name).IsEnabled=Scenery.Available;
  var models=new[]{"adlib","mt32","cm32l"};
  var help=Get<TextBlock>("SoundInfo");
  var path=Path.Combine(Engine.Root,"countermeasures.txt");
  int value=0;
  if(!test&&Scenery.Available)try{
   if(File.Exists(path)&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)==0)Int32.TryParse(File.ReadAllText(path),out value);
   if(value>=0&&value<=127)for(int i=0;i<boxes.Length;i++)boxes[i].IsChecked=(value&(1<<i))!=0;
   Roland.Selected=Roland.Preferred(value);
  }catch(Exception ex){Status(ex.Message,false);}
  Action refresh=()=>{
   for(int i=0;i<3;i++){
    var button=Get<Button>(SoundControls[i]);var selected=models[i]==Roland.Selected;
    button.Background=Tint(selected?"#82DFCD":"#142838");
    button.Foreground=Tint(selected?"#081F27":"#D2E8F6");
    button.BorderBrush=Tint(selected?"#ACF9E7":"#3F596B");
    var pair=i==0||test?null:Roland.Find(models[i]);
    button.Content=new[]{"AdLib","MT-32","CM-32L"}[i]+(pair==null?"":"  "+pair[1]);
   }
   help.Text=Roland.Selected=="adlib"?"AdLib music and Sound Blaster effects. No ROMs needed.":"Roland music via Munt. Speech and effects stay on Sound Blaster.";
  };
  refresh();
  if(test||!Scenery.Available)return;
  RoutedEventHandler save=(s,e)=>{
   try{
    Directory.CreateDirectory(Engine.Root);
    if(File.Exists(path)&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected feedback preference link.");
    File.WriteAllText(path,FeedbackFlags.ToString());
   }catch(Exception ex){Status("Could not save feedback settings. "+ex.Message,false);}
  };
  foreach(var box in boxes){box.Checked+=save;box.Unchecked+=save;}
  Action<string> select=model=>{
   try{
    if(model==null||(model!="adlib"&&Roland.Find(model)==null)){
     var picker=new Microsoft.Win32.OpenFileDialog{Title="Choose a ROM ZIP or your control and PCM files together",Multiselect=true,
       Filter="Roland ROMs or ZIP|*.rom;*.zip|ROM files|*.rom|ZIP archives|*.zip"};
     if(picker.ShowDialog(win)!=true)return;
     var first=Roland.Import(picker.FileNames);
     refresh();
     if(model!=null&&Roland.Find(model)==null)throw new IOException("That selection did not include a complete "+(model=="mt32"?"MT-32":"CM-32L")+" pair.");
     model=model??first;
    }
    Roland.Remember(model);save(null,null);refresh();
   }catch(Exception ex){Error(ex);}
  };
  for(int i=0;i<SoundControls.Length;i++){
   var target=i<3?models[i]:null;
   Get<Button>(SoundControls[i]).Click+=(s,e)=>select(target);
  }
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


// Identify complete ROM images by content. The archive never controls an output path.
// Both the imported pair and the selected music setting stay in the private preview.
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
  if(flags<0||flags>127||(flags&64)==0)return "adlib";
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
  if(ready.Length==0)throw new IOException("Select a complete MT-32 or CM-32L control and PCM pair, or a ZIP with both images.");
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
