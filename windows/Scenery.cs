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
  var pair=roland?Roland.Find():null;
  if(roland&&pair==null)throw new IOException("Choose your ROM ZIP in pre-flight or untick Roland music.");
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
 static readonly string[] FeedbackControls={"CMHud","CMRumble","WeaponRumble","DamageRumble","BurnerRumble","LandingRumble","RolandMusic"};
 int FeedbackFlags { get {
  int flags=0;
  for(int i=0;i<FeedbackControls.Length;i++)if(Get<CheckBox>(FeedbackControls[i]).IsChecked==true)flags|=1<<i;
  return flags;
 }}
 void WireFeedback(){
  var boxes=FeedbackControls.Select(name=>Get<CheckBox>(name)).ToArray();
  var choose=Get<Button>("AddRoms");
  foreach(var box in boxes)box.IsEnabled=Scenery.Available;
  choose.IsEnabled=Scenery.Available;
  if(!choose.IsEnabled||test)return;
  var music=boxes[6];
  var path=Path.Combine(Engine.Root,"countermeasures.txt");
  int value=0;
  Action<string[]> show=pair=>{music.Content=pair==null?"Roland music":"Roland "+(pair[0]=="mt32"?"MT-32":"CM-32L")+"  ·  v"+pair[1];};
  try{
   show(Roland.Find());
   if(File.Exists(path)&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)==0)Int32.TryParse(File.ReadAllText(path),out value);
  }catch(Exception ex){Status(ex.Message,false);}
  if(value>=0&&value<=127)for(int i=0;i<boxes.Length;i++)boxes[i].IsChecked=(value&(1<<i))!=0;
  Action import=()=>{
   try{
    var file=new Microsoft.Win32.OpenFileDialog{Title="Your own MT-32 or CM-32L ROMs",Filter="Roland ROM archive (*.zip)|*.zip"};
    if(file.ShowDialog(win)==true){show(Roland.Install(file.FileName));music.IsChecked=true;}
   }catch(Exception ex){MessageBox.Show(win,ex.Message,"Roland music",MessageBoxButton.OK,MessageBoxImage.Warning);}
  };
  choose.Click+=(s,e)=>import();
  music.Click+=(s,e)=>{
   if(music.IsChecked!=true)return;
   try{if(Roland.Find()!=null)return;}catch(Exception ex){Status(ex.Message,false);}
   music.IsChecked=false;import();
  };
  RoutedEventHandler save=(s,e)=>{
   try{
    Directory.CreateDirectory(Engine.Root);
    if(File.Exists(path)&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected feedback preference link.");
    File.WriteAllText(path,FeedbackFlags.ToString());
   }catch(Exception ex){Status("Could not save feedback settings. "+ex.Message,false);}
  };
  foreach(var box in boxes){box.Checked+=save;box.Unchecked+=save;}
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
 internal static string[] Find(){
  if(!Directory.Exists(Dir))return null;
  if((File.GetAttributes(Dir)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected Roland folder link.");
  foreach(string family in new[]{"mt32","cm32l"}){
   var paths=Names.Select(n=>Path.Combine(Dir,family.ToUpperInvariant()+n)).ToArray();
   if(paths.Any(p=>!File.Exists(p)||(File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0||new FileInfo(p).Length>1048576))continue;
   var id=paths.Select(p=>Engine.Hash(p)).ToArray();
   var match=Pairs.FirstOrDefault(row=>row[0]==family&&row[2]==id[0]&&row[3]==id[1]);
   if(match!=null)return match;
  }
  return null;
 }
 internal static string[] Install(string zip){
  if(new FileInfo(zip).Length>33554432)throw new IOException("Choose a ROM ZIP under 32 MB.");
  var images=new System.Collections.Generic.Dictionary<string,byte[]>();
  using(var archive=System.IO.Compression.ZipFile.OpenRead(zip)){
   if(archive.Entries.Count>128)throw new IOException("Too many files in this ROM ZIP.");
   foreach(var entry in archive.Entries){
    if(!entry.Name.EndsWith(".rom",StringComparison.OrdinalIgnoreCase)||
       !new long[]{65536,131072,524288,1048576}.Contains(entry.Length))continue;
    using(var stream=entry.Open())using(var reader=new BinaryReader(stream)){
     var data=reader.ReadBytes((int)entry.Length);
     if(data.Length!=entry.Length||stream.ReadByte()!=-1)throw new IOException("Incorrect ROM length.");
     var digest=Engine.Hash(data);
     if(Pairs.Any(row=>row[2]==digest||row[3]==digest))images[digest]=data;
    }
   }
  }
  var pair=Pairs.FirstOrDefault(row=>images.ContainsKey(row[2])&&images.ContainsKey(row[3]));
  if(pair==null)throw new IOException("Choose a ZIP with a complete MT-32 or CM-32L control and PCM ROM pair.");
  Directory.CreateDirectory(Dir);
  Find(); // Reject links before writing.
  Directory.CreateDirectory(Path.Combine(Dir,"soundfonts")); // DOSBox enumerates this even for Munt.
  var targets=Names.Select(n=>Path.Combine(Dir,pair[0].ToUpperInvariant()+n)).ToArray();
  for(int j=0;j<2;j++)if(File.Exists(targets[j])&&
    ((File.GetAttributes(targets[j])&FileAttributes.ReparsePoint)!=0||Engine.Hash(targets[j])!=pair[j+2]))
   throw new IOException("A different ROM is already in "+Dir+". Back it up before replacing it.");
  for(int j=0;j<2;j++)if(!File.Exists(targets[j])){
   var data=images[pair[j+2]];
   using(var f=new FileStream(targets[j],FileMode.CreateNew,FileAccess.Write))f.Write(data,0,data.Length);
  }
  if(Find()[0]!=pair[0])throw new IOException("The installed MT-32 takes priority. Back up its two ROMs and move them out of "+Dir+" to use the CM-32L.");
  return pair;
 }
}
