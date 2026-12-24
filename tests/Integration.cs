using System.Windows.Input;
using System.Windows.Controls;
using System;
using System.Linq;
using System.IO;
using System.Text;
using System.Collections.Generic;

class IntegrationTests {
 static void Check(bool b,string message){if(!b)throw new Exception(message);}
 static Dictionary<string,string> Files(string folder){
  return Directory.GetFiles(folder,"*",SearchOption.AllDirectories).ToDictionary(f=>f,f=>Engine.Hash(f));
 }
 static void Equal(Dictionary<string,string> a,Dictionary<string,string> b){
  Check(a.Count==b.Count&&a.All(x=>b.ContainsKey(x.Key)&&b[x.Key]==x.Value),"Steam file set changed.");
 }
 static void TestStick(string app){
  var standard=new Stick();
  foreach(bool gl in new[]{true,false}){
   var child=new System.Diagnostics.ProcessStartInfo{UseShellExecute=false};
   child.EnvironmentVariables["SDL_VIDEODRIVER"]="directx";
   Steering.Configure(child,new Stick{x=66,y=61},gl);
   Check(child.EnvironmentVariables["SDL_VIDEODRIVER"]==(gl?"windib":"directx"),"Steering input backend");
   Check(child.EnvironmentVariables["SC_CENTER_X"]=="1024"&&child.EnvironmentVariables["SC_CENTER_Y"]=="-1536","Steering centre");
  }
  short[] expected={0,0,64,64,127,127,32,32,2,2,2,2,71,71,56,56,139};
  Check(standard.Encode().SequenceEqual(expected.SelectMany(BitConverter.GetBytes)),"Default calibration");
  var pitch=standard.Encode(true);
  Check(BitConverter.ToInt16(pitch,24)==71&&BitConverter.ToInt16(pitch,28)==56,"Unexpected roll change");
  Check(BitConverter.ToInt16(pitch,26)==64&&BitConverter.ToInt16(pitch,30)==63,"Pitch deadzone applied twice");
  var sample=new System.Diagnostics.ProcessStartInfo{UseShellExecute=false};
  Steering.Configure(sample,standard,true);
  foreach(string direction in new[]{"UP","DOWN"}){
   Check(sample.EnvironmentVariables["SC_PITCH_ZONE_"+direction]=="4096","Pitch deadzone");
   Check(sample.EnvironmentVariables["SC_PITCH_EDGE_"+direction]=="32768","Pitch edge");
  }
  var offset=new Stick{y=60,top=2,bottom=126,halfPercent=32};
  Steering.Configure(sample,offset,true);
  Check(sample.EnvironmentVariables["SC_PITCH_ZONE_UP"]=="4608"&&sample.EnvironmentVariables["SC_PITCH_ZONE_DOWN"]=="5632","Offset pitch zone");
  Check(sample.EnvironmentVariables["SC_PITCH_EDGE_UP"]=="29696"&&sample.EnvironmentVariables["SC_PITCH_EDGE_DOWN"]=="34304","Offset pitch end stops");
  Check(BitConverter.ToInt16(offset.Encode(true),26)==60&&BitConverter.ToInt16(offset.Encode(true),30)==59,"Offset centre");
  expected[12]=expected[13]=64;expected[14]=expected[15]=63;
  Check(Stick.Read(new[]{"analogue","full"}).Encode().SequenceEqual(expected.SelectMany(BitConverter.GetBytes)),"Legacy full range");
  var m=new Measurement();
  for(int i=0;i<30;i++)m.Sample(0,0);
  Check(!m.Centred,"Stick not centred");
  for(int i=0;i<25;i++)m.Sample(62,65);
  m.Sample(3,65);m.Sample(121,65);m.Sample(62,122);
  Check(!m.Range&&!m.Complete,"Partial travel accepted");
  m.Sample(62,4);
  for(int i=0;i<8;i++)m.Sample(62,65);
  var custom=m.Result(40);
  Check(custom.Xmin==50&&custom.Ymax==75&&custom.Valid,"Custom deadzone");
  Check(Stick.Read(new[]{"","","",custom.Save()}).Save()==custom.Save(),"Calibration persistence");
  Check(Stick.Read(new[]{"","","","10,11,12,100,0,0,555"}).Save()==standard.Save(),"Malformed calibration");
  var dir=Engine.Profile;Directory.CreateDirectory(dir);
  string cfg=Path.Combine(dir,"OPTIONS.CFG"),a=Path.Combine(dir,"JOYA.DAT"),b=Path.Combine(dir,"JOYB.DAT");
  var options=new byte[50];options[15]=1;File.WriteAllBytes(cfg,options);
  File.WriteAllText(b,"second stick");
  foreach(bool analog in new[]{false,true}){
   Analogue.Begin(analog,custom);
   var actual=File.ReadAllBytes(cfg);
   Check(actual[15]==(analog?2:0)&&File.ReadAllBytes(a).SequenceEqual(custom.Encode())&&File.ReadAllBytes(b).SequenceEqual(custom.Encode()),"Wrong temporary controls");
   actual[7]=33;File.WriteAllBytes(cfg,actual);
   Analogue.Restore();
   Check(!File.Exists(a)&&File.ReadAllText(b)=="second stick"&&File.ReadAllBytes(cfg)[7]==33&&File.ReadAllBytes(cfg)[15]==1,"Restoring controls");
  }
  Analogue.Begin(true,custom,true);
  Check(File.ReadAllBytes(a).SequenceEqual(custom.Encode(true))&&File.ReadAllBytes(b).SequenceEqual(custom.Encode(true)),"Assisted pitch calibration on both ports");
  Analogue.Restore();
  Check(!File.Exists(a)&&File.ReadAllText(b)=="second stick"&&File.ReadAllBytes(cfg)[15]==1,"Restore after pitch assist");
  File.WriteAllText(a,"first stick");
  Analogue.Begin(true,standard);Analogue.Begin(false,standard);Analogue.Restore();
  Check(File.ReadAllText(a)=="first stick","Interrupted session recovery");
  Transfer.Save(app,"--analogue",false,Practice.Codes.First(),true);
  var t=Transfer.Take(app,"--analogue");
  Check(t!=null&&t.ai&&t.mission==Practice.Codes.First()&&Transfer.Take(app,"--analogue")==null,"One-time practice hand-off");
  Transfer.Save(app,"--analogue",true,null,false);
  Check(Transfer.Take(app,"--digital")==null,"Wrong profile");
  Transfer.Save(app,"--digital",false,"unknown",false);
  Check(Transfer.Take(app,"--digital")==null,"Unknown mission");
  Transfer.Save(app,"--analogue",true,null,false);
  Check(Transfer.Take(app,"--analogue").calibration,"Calibrate hand-off");
  Console.WriteLine("OK  Default and custom calibration, measured travel, both ports, options, interrupted recovery and Steam hand-off");
 }
 static void TestReleaseStatus(){
  Check(AppDomain.CurrentDomain.SetupInformation.TargetFrameworkName==".NETFramework,Version=v4.8","Use the Windows .NET 4.8 networking defaults");
  var local=new Version(1,9,9);
  Func<string,ReleaseStatus> read=tag=>ReleaseStatus.Read("{\"draft\":false,\"prerelease\":false,\"tag_name\":\""+tag+"\"}",local);
  var newer=read("v1.10.0");
  Check(newer.Available&&!newer.Failed&&newer.Link==ReleaseStatus.Releases+"/tag/v1.10.0","Numeric release ordering");
  Check(!read("1.9.9").Available&&!read("1.9.9").Failed,"Current version");
  Check(!read("v1.8.2").Available&&read("v1.8.2").Title!=read("v1.9.9").Title,"Ahead of public release");
  foreach(var bad in new[]{"1.10.0-rc1","v1.2.3/other","1.2","https://invalid.example","9999999999999999999.1.1"})
   Check(read(bad).Failed&&read(bad).Link==ReleaseStatus.Releases,"Untrusted tag");
  Check(ReleaseStatus.Read("{\"draft\":false,\"prerelease\":true,\"tag_name\":\"v2.0.0\"}",local).Failed,"Preview ignored");
  Check(ReleaseStatus.Read("not json",local).Failed,"Unreadable release");
 }
 static void TestReports(){
  // A miniature FORM INVN with a 16-byte STAT and a padded one-byte EXIT.
  byte[] b=new byte[46];
  foreach(var item in new[]{new{tag="FORM",start=0},new{tag="INVNSTAT",start=8},new{tag="EXIT",start=36}})
   Encoding.ASCII.GetBytes(item.tag).CopyTo(b,item.start);
  b[7]=38;b[19]=16;b[43]=1;b[44]=1;b[20]=1;b[32]=122;
  string stage;
  StudioFlight.ReadReport(b,out stage);Check(stage=="success","Success debrief");
  b[34]=1;StudioFlight.ReadReport(b,out stage);Check(stage=="failure","Protection takes precedence");
  b[34]=0;b[32]=0;StudioFlight.ReadReport(b,out stage);Check(stage=="incomplete","Unmarked result");
  b[44]=2;StudioFlight.ReadReport(b,out stage);Check(stage=="incomplete","Unmarked aircraft loss");
  var crash=b.Concat(new byte[]{74,69,84,83,0,0,0,2,1,0}).ToArray();crash[7]=48;crash[32]=122;
  var reason=StudioFlight.ReadReport(crash,out stage);Check(stage=="failure"&&reason.Contains("ejected"),"Surviving pilot");
  crash[44]=3;reason=StudioFlight.ReadReport(crash,out stage);Check(stage=="failure"&&reason.Contains("killed"),"Pilot lost");
  crash[44]=4;StudioFlight.ReadReport(crash,out stage);Check(stage=="incomplete","Abort ignores JETS");
  var sparse=crash.Concat(new byte[]{87,80,78,83,0,0,0,10,1,0,65,77,82,65,65,77,0,0}).ToArray();
  sparse[7]=66;sparse[44]=3;
  var account=new System.Web.Script.Serialization.JavaScriptSerializer().Serialize(StudioFlight.Accounting(sparse));
  Check(account.Contains("\"stock\":[0,0,0,0,0,0,0,0,1]")&&account.Contains("\"killed\":true"),"Sparse inventory stays indexed by name");
  b[44]=0;StudioFlight.ReadReport(b,out stage);Check(stage=="incomplete","Early exit");
  b[44]=1;b[32]=122;
  for(int n=0;n<b.Length;n++){
   StudioFlight.ReadReport(b.Take(n).ToArray(),out stage);Check(stage=="incomplete","Partial report");
  }
  StudioFlight.ReadReport(null,out stage);Check(stage=="incomplete","Missing report");
  var d=Encoding.ASCII.GetBytes("FDI1").Concat(Enumerable.Repeat((byte)10,24)).Concat(new byte[24]).ToArray();
  d[51]=3;
  Check(StudioFlight.ReadInspection(d)[47]==3,"Independent FLCS value");
  Check(StudioFlight.ReadInspection(d.Take(51).ToArray())==null,"Truncated damage sample");
  d[51]=11;Check(StudioFlight.ReadInspection(d)==null,"Out of range damage");
  d[51]=0;d[0]=0;Check(StudioFlight.ReadInspection(d)==null,"Wrong damage schema");
  var dir=Engine.FindSteam().FirstOrDefault();
  if(dir!=null){
   Check(Bonus.ReadGamePath((k,v)=>k==@"GOG.com\Games\1207659195"&&v=="path"?"\""+dir+"\"":null)==dir,"GOG product path");
   Check(Bonus.ReadGamePath((k,v)=>k.EndsWith("1207659195_is1")&&v=="InstallLocation"?dir:@"Z:\missing")==dir,"Stale GOG product path with uninstall fallback");
  }
  Check(Bonus.ReadGamePath((k,v)=>@"..\missing")=="","Unusable GOG entry");
  Console.WriteLine("OK  GOG registry fixtures, sparse stores, casualty reports and damage record validation");
 }
 static void MainTest(){
  TestReports();
  TestReleaseStatus();
  Check(Practice.Codes.Distinct().Count()==76&&Practice.All.Count(x=>x.page==0)==30,"Mission coverage");
  Check(ConnectedPad.Identify("VID_28DE&PID_1304 Xbox 360")=="triton"&&ConnectedPad.Identify("VID_28DE&PID_1205")=="neptune"&&ConnectedPad.Identify("VID_28DE&PID_1142")=="steamcontroller_gordon"&&ConnectedPad.Identify("VID_045E&PID_0B12")=="xboxone"&&ConnectedPad.Identify("VID_045E&PID_028E")=="xbox360","Controller selection");
  var fdFolder=Directory.CreateDirectory(Path.Combine(Path.GetTempPath(),"FDpilot"+Guid.NewGuid().ToString("N"))).FullName;
  var fresh=PilotFile.Start();
  var altered=PilotFile.Customize(fresh,"Lucy","Tester","Falcon",new int[]{61,17,15,23,25,28});
  string slotName=PilotFile.Create(fdFolder,"Wildcat","WILDCAT.SAV",altered);
  bool collision=false;
  try{PilotFile.Create(fdFolder,"Wildcat",slotName,fresh);}catch(IOException){collision=true;}
  Check(collision&&File.ReadAllBytes(Path.Combine(fdFolder,slotName)).SequenceEqual(altered)&&PilotFile.Alias(fdFolder,"Wildcat")=="WILDCAT1.SAV","No save collisions");
  Check(PilotFile.Read(fresh,477)=="Alex"&&PilotFile.Read(altered,497)=="Falcon"&&altered[367]==61&&altered[381]==28,"Pilot fields");
  var toPilot=PilotFile.NewPilot(true);
  Check(toPilot.Length==598&&PilotFile.Dollars(toPilot)=="23,000,000"&&toPilot[593]==2,"TO1 defaults");
  var allPoints=Practice.All.Where(m=>m.checkpoint!=null).ToList();
  Check(allPoints.Count==75&&allPoints.Count(m=>m.page==0)==30,"Campaign checkpoint coverage");
  foreach(var m in allPoints){
   var startData=m.page==0?toPilot:fresh;
   var generated=PilotFile.Progress(startData,m,"$45,678,000");
   Check(generated.Length==startData.Length&&generated[8]==m.checkpoint.stage&&generated[10]==m.checkpoint.room&&PilotFile.Dollars(generated)=="45,678,000","Checkpoint "+m.code);
  }
  var toSave=PilotFile.Progress(toPilot,Practice.All.Single(x=>x.code=="C3"),"0");
  Check(toSave[11+87]==1&&PilotFile.Progress(toSave,null,"0").SequenceEqual(toSave),"Keep TO1 branch");
  var toName=PilotFile.Create(fdFolder,"Alaska","ALASKA.TO1",toSave);
  Check(File.ReadAllBytes(Path.Combine(fdFolder,toName)).SequenceEqual(toSave),"Native TO1 file");
  foreach(string bad in new[]{"","$1,230","-1000","1,0,00","1,000,000,000"}){
   bool rejected=false;
   try{PilotFile.Cash(toPilot,bad);}catch(InvalidDataException){rejected=true;}
   Check(rejected,"Reject invalid funds");
  }
  File.Delete(Path.Combine(fdFolder,toName));
  File.Delete(Path.Combine(fdFolder,slotName));Directory.Delete(fdFolder);
  Console.WriteLine("OK  76 missions, 75 save checkpoints, both formats, cash validation and copy protection");

  string login="\"76561197960265729\" { \"MostRecent\" \"1\" } \"76561197960265730\" { \"AccountName\" \"Pilot\" }";
  Check(SteamIntegration.LastLogin(login,"pilot")=="2","Offline login selection failed.");
  Check(SteamIntegration.LastLogin(login,null)=="1","Most recent login selection failed.");
  Check(SteamIntegration.LastLogin(login.Replace("MostRecent","Other"),"")==null,"Guessed an inactive account.");
  string root=Path.Combine(Path.GetTempPath(),"FlightDeck-"+Guid.NewGuid().ToString("N"));
  Directory.CreateDirectory(root);
  string app=Path.Combine(root,"Test pilot","Flight Deck.exe");
  Directory.CreateDirectory(Path.GetDirectoryName(app));File.WriteAllText(app,"fixture");
  string steam=Path.Combine(root,"Steam");string user="1234";
  string config=Path.Combine(steam,"userdata",user,"config");
  string settings=Path.Combine(steam,@"steamapps\common\Steam Controller Configs",user,"config");
  string shortFile=Path.Combine(config,"shortcuts.vdf");
  string cfg=Path.Combine(settings,"configset_controller_triton.vdf");
  string tmp=Path.Combine(steam,@"controller_base\templates");
  Engine.Root=Path.Combine(root,"state");
  Directory.CreateDirectory(config);Directory.CreateDirectory(settings);Directory.CreateDirectory(tmp);
  File.WriteAllText(Path.Combine(steam,"steam.exe"),"fixture");
  var start=Files(steam);
  bool running=true;
  var manager=new SteamIntegration(steam,user,app,()=>running);
  try{manager.Apply(false,null);throw new Exception("Ignored Steam process.");}catch(IOException){}
  Equal(start,Files(steam));running=false;
  manager.TestStep=n=>{if(n==5)throw new IOException("Simulated interruption");};
  try{manager.Apply(false,null);throw new Exception("Fault injection failed.");}catch(IOException){}
  Equal(start,Files(steam));manager.TestStep=null;
  manager.Apply(false,null,false);
  var test=new SteamShortcuts(File.ReadAllBytes(shortFile));
  Check(test.Has(SteamShortcuts.Legacy)&&!test.Has(SteamShortcuts.Title)&&!test.Has(SteamShortcuts.Other),"One shortcut");
  uint digital,analog;
  Check(manager.CheckProfile(false,out digital)==null&&digital!=0,"Digital profile");
  var withoutPreview=Files(steam);
  var rootBeforePreview=Engine.Root;
  try{
   Engine.UsePreview();
   var pilot=Path.Combine(root,"Preview","Flight Deck.exe");
   Directory.CreateDirectory(Path.GetDirectoryName(pilot));File.WriteAllText(pilot,"preview");
   var preview=new SteamIntegration(steam,user,pilot,()=>false);
   Check(!preview.Installed,"Preview shares stable record");
   var setupPrefs=Path.Combine(Engine.Root,"flight-controls.txt");
   var uri=preview.ConfigureSetup(false,setupPrefs);
   Check(preview.OwnsLauncher()&&File.ReadAllLines(setupPrefs)[0]=="analogue","Setup did not save the Joystick default");
   uint previewId;
   Check(preview.CheckProfile(true,out previewId,true)==null&&previewId!=digital,"Separate joystick preview");
   var both=new SteamShortcuts(File.ReadAllBytes(shortFile));
   Check(both.Has(SteamShortcuts.Stable)&&both.Has(SteamShortcuts.Legacy),"Lost one of the Steam shortcuts");
   Check(uri==Transfer.GameUri(previewId),"Setup URI");
   var otherCopy=new SteamIntegration(steam,user,app,()=>false);
   Check(!otherCopy.OwnsLauncher(),"Other copy claimed the preview");
   otherCopy.ConfigureSetup(true,setupPrefs);
   Check(preview.Installed,"Wrong launcher uninstalled");
   File.WriteAllText(setupPrefs,"digital\ncustom");
   Check(preview.ConfigureSetup(false,setupPrefs)==uri&&File.ReadAllText(setupPrefs)=="digital\ncustom","Setup lost saved layout");
   uint secondId;
   Check(preview.CheckProfile(false,out secondId,true)==null&&secondId==previewId,"Setup refresh");
   preview.ConfigureSetup(true,setupPrefs);
  }finally{Engine.Root=rootBeforePreview;Engine.Preview=false;}
  Equal(withoutPreview,Files(steam));
  Check(manager.CheckProfile(false,out digital)==null,"Stable profile changed by preview");
  Console.WriteLine("OK  Stable and Preview 11 coexist with separate mappings, refresh and removal");
  manager.Apply(false,null);
  string rel="{\"tag_name\":\"december_081_fixes\",\"draft\":false,\"prerelease\":false,\"assets\":[{\"name\":\"NeoSC-0.8.1-win64.zip\",\"size\":1024,\"id\":321,\"digest\":\"sha256:"+new string('a',64)+"\",\"browser_download_url\":\""+Neo.Project+"/releases/download/december_081_fixes/NeoSC-0.8.1-win64.zip\"}]}";
  Check(Neo.Parse(rel).version=="0.8.1","NeoSC release detection");
  foreach(string badData in new[]{rel.Replace("false","true"),rel.Replace("sha256","test"),rel.Replace("github.com/","invalid/"),rel.Replace("win64","linux")}){
   try{Neo.Parse(badData);throw new Exception("Unexpected package accepted");}catch(IOException){}
  }
  var archive=Path.Combine(root,"unsafe.zip");
  using(var z=System.IO.Compression.ZipFile.Open(archive,System.IO.Compression.ZipArchiveMode.Create)){
   z.CreateEntry("neosc.exe");z.CreateEntry("../outside.txt");
  }
  try{Neo.Extract(archive,Path.Combine(root,"extract"));throw new Exception("Archive escape");}catch(IOException){}
  Check(!File.Exists(Path.Combine(root,"outside.txt")),"Unexpected extraction");
  Console.WriteLine("OK  NeoSC release selection, unverified sources and ZIP paths");
  foreach(var xbox in new[]{"xboxone","xbox360"}){
   string xboxCfg=File.ReadAllText(Path.Combine(settings,"configset_controller_"+xbox+".vdf"));
   foreach(var mode in new[]{"Joystick","Keyboard"}){
    string name="SC_Flight_"+mode+"_controller_"+xbox+".vdf";
    Check((mode=="Keyboard"||xboxCfg.Contains(name))&&File.Exists(Path.Combine(tmp,name)),"Missing Xbox layout");
   }
  }
  Check(File.ReadAllText(cfg).Contains("SC_Flight_Joystick_controller_triton.vdf"),"Missing analogue layout");
  var installed=Files(steam);manager.Apply(false,null);Equal(installed,Files(steam));
  Check(manager.CheckProfile(true,out analog)==null&&analog==digital,"Same ID after layout switch");
  Check(manager.CheckProfile(false,out digital)!=null,"Reject wrong layout");
  File.Delete(Path.Combine(tmp,"SC_Flight_Joystick_controller_triton.vdf"));
  Check(manager.CheckProfile(true,out analog)!=null,"Detect absent template");
  var absent=Files(steam);
  running=true;
  try{manager.RepairProfile(true);throw new Exception("Live profile repair allowed");}catch(IOException){}
  Equal(absent,Files(steam));running=false;
  manager.RepairProfile(true);Equal(installed,Files(steam));
  File.Delete(shortFile);
  Check(manager.CheckProfile(false,out digital)!=null,"Detect absent shortcut");
  manager.RepairProfile(false);manager.RepairProfile(true);Equal(installed,Files(steam));
  Console.WriteLine("OK  Both preset checks, missing shortcut and template repairs, running Steam blocks repair");
  manager.Apply(true,null);Equal(start,Files(steam));
  Console.WriteLine("OK  Fresh install, one shortcut, both modes, offline check, idempotence, rollback, removal");
  var upgrade=new SteamShortcuts(null);
  var prior=new SteamIntegration.State{created=true};
  var js=new System.Web.Script.Serialization.JavaScriptSerializer();
  var records=Path.Combine(Engine.Root,"Steam integration",user);
  prior.entries.Add(upgrade.Add(SteamShortcuts.Title,app,"--digital",null));
  prior.entries.Add(upgrade.Add(SteamShortcuts.Other,app,"--analogue",null));
  prior.entries[0].previousTitle=SteamShortcuts.Legacy;
  var neoRecord=new SteamIntegration.State();
  neoRecord.entries.Add(upgrade.Add(SteamIntegration.NeoTitle,app,"--neosc",null));
  File.WriteAllBytes(shortFile,upgrade.Encode());
  File.WriteAllText(Path.Combine(records,"installed.json"),js.Serialize(prior));
  File.WriteAllText(Path.Combine(records,"neosc.json"),js.Serialize(neoRecord));
  string v10="\"controller_config\"\n{\n\t\"strike commander - flight deck\"\n\t{\n\t\t\"template\" \"SC_Flight_10_controller_triton.vdf\"\n\t}\n}\n";
  File.WriteAllText(cfg,v10);
  var three=Files(steam);
  manager.TestStep=n=>{if(n==3)throw new IOException("Interruption");};
  try{manager.Apply(false,null);throw new Exception("Merge rollback failed");}catch(IOException){}
  manager.TestStep=null;Equal(three,Files(steam));
  manager.Apply(false,null);
  var merged=new SteamShortcuts(File.ReadAllBytes(shortFile));
  Check(manager.CheckProfile(true,out analog)==null&&analog==prior.entries[1].id&&
    !merged.Has(SteamShortcuts.Title)&&!merged.Has(SteamShortcuts.Other)&&!merged.Has(SteamIntegration.NeoTitle),"3 to 1 migration");
  manager.Apply(true,null);
  Check(File.ReadAllText(cfg)==v10,"Pre-record controller binding not restored");
  File.Delete(cfg);Equal(start,Files(steam));
  Console.WriteLine("OK  Three managed shortcuts consolidated, rollback and remove");
  var file=new SteamShortcuts(null);
  file.Add("My other game",app,"",null);
  var legacy=file.Add(SteamShortcuts.Legacy,Path.Combine(root,"older","Flight Deck.exe"),"",null);
  file.Add(SteamShortcuts.Other,Path.Combine(root,"older","Flight Deck Analogue.exe"),"",null);
  File.WriteAllBytes(shortFile,file.Encode());
  File.WriteAllText(cfg,"\"controller_config\"\n{\n\t\"strike commander - flight deck\"\n\t{\n\t\t\"template\" \"my_custom.vdf\"\n\t}\n}\n");
  Directory.CreateDirectory(Path.Combine(config,"grid"));
  var savedGrid=Path.Combine(config,"grid",legacy.id+"p.jpg");
  File.WriteAllText(savedGrid,"hand chosen");
  var template=Path.Combine(tmp,"SC_Flight_Joystick_controller_triton.vdf");
  File.WriteAllText(template,"modified template");
  var orig=Files(steam);
  var art=SteamArt.Prepare(steam,"dummy",(i,key)=>{throw new IOException("no connection");});
  Check(art.images.All(x=>x!=null)&&art.status.Contains("unavailable"),"Offline fallback");
  for(int i=0;i<4;i++)Check(Engine.Hash(art.images[i].data)==Engine.Hash(SteamArt.Bundled(i).data),"Missing Flight Deck artwork");
  var mock=SteamArt.Prepare(steam,"dummy",(i,key)=>new SteamArt.Image{gridDB=true,data=art.images[3].data,ext=".png"});
  manager.Apply(false,mock);
  Check(File.ReadAllText(cfg).Contains("my_custom.vdf")&&File.ReadAllText(template)=="modified template","Modified control settings");
  Check(File.ReadAllText(savedGrid)=="hand chosen"&&!File.Exists(Path.ChangeExtension(savedGrid,"png")),"Custom grid art");
  var first=Files(steam);manager.Apply(false,mock);Equal(first,Files(steam));
  Check(Directory.GetFiles(tmp,"FD14_*triton*").Length>0,"Alternative template name");
  Check(manager.CheckProfile(false,out digital)!=null,"Custom binding was mistaken for stock");
  manager.TestStep=n=>{if(n==1)throw new IOException("Simulated interruption");};
  try{manager.RepairProfile(false);throw new Exception("Interruption ignored");}catch(IOException){}
  manager.TestStep=null;
  Equal(first,Files(steam));
  manager.RepairProfile(false);
  Check(!File.ReadAllText(cfg).Contains("my_custom.vdf")&&manager.CheckProfile(false,out digital)==null,"Custom binding repair");
  Check(Directory.GetFiles(Engine.Root,"*configset_controller_triton.vdf",SearchOption.AllDirectories).Any(f=>File.ReadAllText(f).Contains("my_custom.vdf")),"Missing backup");
  manager.Apply(true,null);Equal(orig,Files(steam));
  Console.WriteLine("OK  Custom profile detected, repair rolled back, backed up, applied, original restored");
  Console.WriteLine("OK  Upgrade and reverse, foreign shortcut, custom artwork, template collision, offline fallback and simulated remote art");
  var other=new SteamShortcuts(null);other.Add(SteamShortcuts.Legacy,Path.Combine(root,"other.exe"),"",null);
  File.WriteAllBytes(shortFile,other.Encode());
  try{manager.Apply(false,null);throw new Exception("Allowed shortcut conflict");}catch(IOException){}
  File.WriteAllBytes(shortFile,new byte[]{0,1,2});
  try{manager.Apply(false,null);throw new Exception("Allowed invalid file");}catch(EndOfStreamException){}
  Check(File.ReadAllBytes(shortFile).Length==3,"Invalid file lost");
  Console.WriteLine("OK  Malformed and conflicting Steam entries left in place");
  TestStick(app);
  var pad=new MenuPad();
  Check(MenuPad.Decode(64,64,0,65535,true)==Key.None,"Quiet at centre");
  Check(MenuPad.Decode(27,77,0,65535,true)==Key.Left&&MenuPad.Decode(65,110,0,65535,true)==Key.Down,"Dominant axis");
  Check(MenuPad.Decode(127,1,0,65535,false)==Key.None&&MenuPad.Decode(127,1,0,9000,false)==Key.Right,"Calibration ignores stick, accepts D-pad");
  Check(MenuPad.Decode(64,64,1,65535,true)==Key.Enter&&MenuPad.Decode(64,64,2,65535,true)==Key.Escape,"Native buttons");
  Check(!pad.Press(Key.Enter,0)&&!pad.Press(Key.None,55)&&pad.Press(Key.Enter,130)&&!pad.Press(Key.Enter,720),"Enter once, wait for neutral");
  Check(!pad.Press(Key.None,760)&&pad.Press(Key.Down,880)&&!pad.Press(Key.Down,1110)&&pad.Press(Key.Down,1330),"Hold direction delay");
  Check(MenuPad.Direction(Key.OemPlus)==Key.Up&&MenuPad.Direction(Key.OemMinus)==Key.Down&&MenuPad.Direction(Key.D5)==Key.Left&&MenuPad.Direction(Key.D0)==Key.Right,"Throttle keys");
  Flight.TestStartup();
  // Only the unique synthetic fixture created by this test.
  foreach(var path in Directory.GetFiles(root,"*",SearchOption.AllDirectories))File.Delete(path);
  foreach(var path in Directory.GetDirectories(root,"*",SearchOption.AllDirectories).OrderByDescending(f=>f.Length))Directory.Delete(path,false);
  Directory.Delete(root,false);
 }
 static void TestDisc(){
  string input=Environment.GetEnvironmentVariable("FLIGHT_TEST_ISO");
  if(String.IsNullOrEmpty(input))return;
  string previous=Engine.Root;
  Engine.Root=Path.Combine(Path.GetTempPath(),"Flight-CD-test-"+Guid.NewGuid().ToString("N"));
  var token=System.Threading.CancellationToken.None;
  try{
   int percent=0;
   string game=OriginalCD.Import(input,false,p=>{Check(p>=percent,"Progress reversed");percent=p;},token);
   Check(Engine.Check(game)==null&&Engine.Hash(Path.Combine(game,"SC.iso"))==Engine.Cooked,"ISO verification failed");
   Check(File.Exists(Engine.Prepare(game,false))&&File.Exists(Engine.Prepare(game,true)),"CD or Floppy mode preparation failed");
   Practice.Manual(false);
   Check(File.Exists(Path.Combine(Engine.Root,"Reference 1.2","CD.html")),"Missing CD manual");
   var cancel=new System.Threading.CancellationTokenSource();
   try{OriginalCD.Import(input,false,p=>cancel.Cancel(),cancel.Token);throw new Exception("Cancellation ignored");}
   catch(OperationCanceledException){}
   string bad=Path.Combine(Engine.Root,"bad.iso");
   using(var f=File.Create(bad))f.SetLength(OriginalCD.Size);
   try{OriginalCD.Import(bad,false,p=>{},token);throw new Exception("Bad disc accepted");}
   catch(IOException ex){Check(ex.Message.Contains("doesnÃ¢â‚¬â„¢t match"),ex.Message);}
   Check(Directory.GetDirectories(Path.GetDirectoryName(game)).Length==1,"Failed import left files");
   string raw=Environment.GetEnvironmentVariable("FLIGHT_TEST_RAW");
   if(!String.IsNullOrEmpty(raw)){
    string second=OriginalCD.Import(raw,false,p=>{},token);
    Check(second!=game&&Engine.Check(second)==null,"Second import replaced first");
    foreach(string name in new[]{"SC.iso","SC.CFG","SCTO1.CFG","SCCD.EXE","STRIKE.EXE","LILTRE.TRE"}){
     Check(Engine.Hash(Path.Combine(game,name))==Engine.Hash(Path.Combine(second,name)),name+" mismatch");
     if(name!="SC.iso")Check(Engine.Hash(Path.Combine(game,name))==Engine.Hash(Path.Combine(Path.GetDirectoryName(raw),name)),name+" reference mismatch");
    }
    Engine.Prepare(Path.GetDirectoryName(raw),false);
    Engine.Prepare(game,false);
    Console.WriteLine("OK  Raw image, repeat import, original files and switching to Steam and back");
   }
   Console.WriteLine("OK  CD import, both profiles, offline manual, cancellation and invalid disc");
  }finally{
   string temp=Engine.Root;Engine.Root=previous;
   if(Directory.Exists(temp))Directory.Delete(temp,true);
  }
 }
 static void TestPorts(){
  var steamPad=new FlightPort{id=0,vid=0x045e,pid=0x028e};
  Check(Flight.GripRoute(null,0,0)&&Flight.GripRoute(steamPad,1,0),"Radio keyboard and Steam route");
  Check(!Flight.GripRoute(steamPad,2,0)&&!Flight.GripRoute(steamPad,1,4),"Ambiguous or direct radio route");
  Check(!Flight.GripRoute(new FlightPort{vid=0x046d,pid=0xc215},1,0),"Never send controller radio on a flight stick");
  foreach(int pid in new[]{0x1302,0x1304,0x1305})
   Check(Flight.GripRoute(new FlightPort{vid=0x28de,pid=pid},1,0),"Triton transport");
  Check(!Flight.GripRoute(new FlightPort{vid=0x28de,pid=0x1102},1,0),"Original Steam Controller has no PCM radio");
  var primary=new FlightPort{id=0,vid=0x54c,pid=0xce6,name="DualSense"};
  var second=new FlightPort{id=3,vid=0x46d,pid=0xc215,name="Logitech"};
  var other=new FlightPort{id=5,vid=second.vid,pid=second.pid,ordinal=1};
  var list=new List<FlightPort>{primary,second,other};
  Check(FlightPort.Choose(list,"")==primary&&FlightPort.Choose(list,other.Key)==other,"Choose by model and ordinal");
  Check(FlightPort.Choose(list,"missing")==primary && FlightPort.Choose(new List<FlightPort>(),"")==null,"Missing controller");
  Check(second.Diagram(0,true)=="extreme"&&primary.Diagram(0,true)=="ps5"&&primary.Diagram(4,true)=="generic","Diagram choice");
  Check(second.Route(1)=="3:1133:49685:1:0:0","Selected WinMM port");
  list.RemoveAt(0);Check(FlightPort.Choose(list,second.Key)==second,"Changed enumeration order");
  Console.WriteLine("OK  Controller identities, selection, fallback, routing and automatic cards");
 }
 static void TestExtreme(){
  var m=new Extreme.Mapping();
  var held=new HashSet<int>();
  var pulses=new List<int>();
  Action<int,bool> emit=(k,d)=>{if(d)held.Add(k);else held.Remove(k);};
  Action<uint,uint,uint,uint> tick=(b,h,z,r)=>m.Sample(b,h,z,r,emit,pulses.Add);
  tick(0,65535,65535,32768);
  Check(!held.Any()&&!pulses.Any(),"Idle commands");
  for(int shift=0;shift<2;shift++)for(int i=0;i<11;i++){
   tick((uint)((shift<<11)|(1<<i)),65535,65535,32768);
   Check(held.SetEquals(new[]{(shift==1?Extreme.Shift:Extreme.Normal)[i]}),"Button "+i);
   tick(0,65535,65535,32768);Check(!held.Any(),"Button release");
  }
  for(uint i=0;i<8;i++)tick(0,i*4500,65535,32768);
  tick(0,65535,65535,32768);
  Check(pulses.SequenceEqual(new[]{112,113,115,121,116,117,114,118,112}),"Hat");
  pulses.Clear();
  for(int j=1;j<10;j++)tick(0,65535,(uint)(65535-j*6553-3200),32768);
  tick(0,65535,65535,32768);
  Check(pulses.SequenceEqual(new[]{50,51,52,53,54,55,56,57,48,49}),"Throttle");
  tick(9,9000,65535,0);Check(held.SetEquals(new[]{32,84,188}),"Compound input");
  tick(0,65535,65535,65535);Check(held.SetEquals(new[]{190}),"Right rudder");
  Console.WriteLine("OK  Extreme 3D Pro port "+(Extreme.Find()+1)+", 22 button bindings, 8 views, 10 power settings, twist and simultaneous inputs");
 }
 [STAThread] public static int Main(){
  try{TestPorts();TestExtreme();TestDisc();MainTest();return 0;}catch(Exception e){Console.Error.WriteLine(e);return 1;}
 }
}

partial class Flight {
 internal static void TestStartup(){
  // An empty test profile means no DOSBox or physical controller is required.
  var app=new System.Windows.Application();
  var f=new Flight(false,"--analogue");
  int checks=0;
  f.requestRelease=token=>{
   ++checks;
   return System.Threading.Tasks.Task.FromResult(ReleaseStatus.Error("Test offline"));
  };
  if(!f.IsAnalog||f.stickProbe!=1)throw new Exception("Controller check started before the window loaded.");
  if(!f.win.Title.Contains("\u2022"))throw new Exception("Launcher title encoding is incorrect.");
  foreach(string key in new[]{"Digital","Analog"}){
   var control=f.Get<System.Windows.Controls.RadioButton>(key);
   var tip=control.ToolTip as System.Windows.Controls.ToolTip;
   if(tip==null||!System.Windows.Controls.ToolTipService.GetIsEnabled(control)||
     System.Windows.Controls.ToolTipService.GetInitialShowDelay(control)!=300)throw new Exception("Missing hover tip");
   var content=(System.Windows.Controls.StackPanel)tip.Content;
   var body=(System.Windows.Controls.TextBlock)content.Children[1];
   if(body.TextWrapping!=System.Windows.TextWrapping.Wrap||!body.Text.Contains(key=="Digital"?"arrow keys":"deadzone")||
    body.Text!=System.Windows.Automation.AutomationProperties.GetHelpText(control))throw new Exception("Flight mode help");
   content.Measure(new System.Windows.Size(300,500));
   if(content.DesiredSize.Height<50||content.DesiredSize.Height>190)throw new Exception("Unexpected tooltip bounds");
  }
  Console.WriteLine("OK  Hover delay, wrapped Digital and Analogue hints, matching accessibility text");
  f.test=true;
  if(!f.SteamGL)throw new Exception("Missing OpenGL Steam default");
  f.Get<System.Windows.Controls.CheckBox>("OpenGL").IsChecked=false;
  if(!f.MatchInput)throw new Exception("Steam matching default");
  f.ShowCalibration();
  f.Get<System.Windows.Controls.Slider>("Zone").Value=21;
  f.HideCalibration();
  if(f.stickSettings.halfPercent!=25)throw new Exception("Cancel changed calibration");
  f.ShowCalibration();
  f.Get<System.Windows.Controls.Slider>("Zone").Value=21;
  f.Get<System.Windows.Controls.CheckBox>("MatchInput").IsChecked=false;
  f.Get<System.Windows.Controls.Button>("StickSave").RaiseEvent(new System.Windows.RoutedEventArgs(System.Windows.Controls.Button.ClickEvent));
  var saved=File.ReadAllLines(f.preferences);
  if(Stick.Read(saved).halfPercent!=42||saved[2]!="manual"||saved[4]!="original")throw new Exception("Preferences not saved");
  f.ShowCalibration();
  f.Get<System.Windows.Controls.Button>("Defaults").RaiseEvent(new System.Windows.RoutedEventArgs(System.Windows.Controls.Button.ClickEvent));
  if(f.draft.Save()!=new Stick().Save()||f.stickSettings.halfPercent!=42)throw new Exception("Recommended defaults");
  f.HideCalibration();f.test=false;
  Console.WriteLine("OK  WPF slider, cancel, restore, save and manual layout preference");
  f.win.Opacity=0;f.win.ShowActivated=false;f.win.ShowInTaskbar=false;
  var poll=new System.Windows.Threading.DispatcherTimer();
  poll.Interval=TimeSpan.FromMilliseconds(40);
  bool ready=false;
  int ticks=0;
  poll.Tick+=(o,e)=>{
   if(f.stick.Contains("Connect your controller") || (Extreme.Present && f.stick=="Extreme 3D Pro ready")){
    int initial=f.stickProbe;
    f.lastPort=null;
    f.RefreshStick("fixture");
    f.RefreshStick("fixture");
    f.RefreshStick(null);
    ready=f.stickProbe==initial+2;
    f.test=true;f.win.UpdateLayout();
    f.Get<Button>("Practice").IsEnabled=true;
    f.FocusPad("Practice");f.Navigate(Key.Right);
    if(FocusManager.GetFocusedElement(f.win)!=f.Get<Button>("SaveLab"))throw new Exception("D-pad focus");
    var neoButton=f.Get<Button>("NeoOpen");
    if(neoButton.Width!=137||neoButton.Height!=37||neoButton.HorizontalAlignment!=System.Windows.HorizontalAlignment.Right)throw new Exception("NeoSC button layout");
    f.Get<Button>("Campaigns").IsEnabled=true;
    f.FocusPad("Pads");f.Navigate(Key.Right);
    if(FocusManager.GetFocusedElement(f.win)!=neoButton)throw new Exception("NeoSC focus");
    f.Navigate(Key.Down);
    if(FocusManager.GetFocusedElement(f.win)!=f.Get<Button>("Campaigns"))throw new Exception("Right-hand column focus");
    f.Navigate(Key.Up);f.Navigate(Key.Enter);f.win.UpdateLayout();
    f.FocusPad("NeoPaneBack");f.Navigate(Key.Down);
    if(FocusManager.GetFocusedElement(f.win)!=f.Get<Button>("NeoReport")||ReleaseStatus.Issues!="https://github.com/CoderBananna/strike-commander-flight-deck/issues/new")throw new Exception("Flight Deck issue link");
    f.Navigate(Key.Escape);
    Console.WriteLine("OK  Compact NeoSC button, controller navigation and Flight Deck issue link");
    foreach(var pair in f.openers){
     var opener=f.Get<Button>(pair.Value);opener.IsEnabled=true;
     f.FocusPad(pair.Value);f.Navigate(Key.Enter);f.win.UpdateLayout();
     if(!f.Showing(pair.Key)||!f.Get<Grid>(pair.Key).IsKeyboardFocusWithin)throw new Exception("Sheet focus "+pair.Key);
     f.Navigate(Key.Escape);
     if(f.Showing(pair.Key)||FocusManager.GetFocusedElement(f.win)!=opener)throw new Exception("Back "+pair.Key);
    }
    if(f.win.WindowStyle!=System.Windows.WindowStyle.None||f.win.Width!=System.Windows.SystemParameters.PrimaryScreenWidth||f.win.Height!=System.Windows.SystemParameters.PrimaryScreenHeight)throw new Exception("Launcher did not fill screen");
    f.SetScreen(false);f.SetScreen(true);
    f.ShowCalibration();f.win.UpdateLayout();f.FocusPad("Zone");
    var zone=f.Get<Slider>("Zone");double old=zone.Value;f.Navigate(Key.Left);
    if(zone.Value>=old)throw new Exception("Slider step");
    f.Navigate(Key.Escape);
    if(f.Showing("StickPane"))throw new Exception("B cancels calibration");
    f.OpenMissions();f.win.UpdateLayout();f.FocusPad("Sorties");
    var list=f.Get<ListBox>("Sorties");int first=list.SelectedIndex;f.Navigate(Key.Down);
    if(list.SelectedIndex!=first+1)throw new Exception("Move one mission");
    f.Navigate(Key.Left);f.Navigate(Key.Right);f.Navigate(Key.Enter);
    if(!f.tactical||list.Items.Count!=30)throw new Exception("Change campaign");
    f.Navigate(Key.Escape);
    if(f.Showing("Panel12"))throw new Exception("Exit missions");
    f.ShowGenerator(true);f.win.UpdateLayout();f.Navigate(Key.Escape);
    if(f.Showing("SavePane"))throw new Exception("Exit generator");
    f.ShowSteam();f.win.UpdateLayout();f.Navigate(Key.Escape);
    if(f.Showing("SteamPane"))throw new Exception("Exit Steam settings");
    if(checks!=0||f.Showing("UpdatePane"))throw new Exception("Unexpected automatic update check");
    f.FocusPad("CheckUpdates");f.Navigate(Key.Enter);f.win.UpdateLayout();
    if(!f.Showing("UpdatePane")||checks!=1||!f.Get<Button>("UpdateRetry").IsVisible)throw new Exception("Manual update check");
    if(!f.Get<Button>("WebsiteLink").IsVisible||!f.Get<Button>("ReleaseLink").IsVisible)throw new Exception("Offline web links");
    f.Navigate(Key.Escape);f.win.UpdateLayout();
    if(f.Showing("UpdatePane")||checks!=1)throw new Exception("Back from updates");
    var pending=new System.Threading.Tasks.TaskCompletionSource<ReleaseStatus>();
    System.Threading.CancellationToken waiting=System.Threading.CancellationToken.None;
    f.requestRelease=token=>{++checks;waiting=token;return pending.Task;};
    f.CheckForUpdates();f.CheckForUpdates();f.HideUpdates();
    if(checks!=2||!waiting.IsCancellationRequested)throw new Exception("Repeated check or cancellation");
    pending.SetResult(ReleaseStatus.Error("Late"));
    if(f.Showing("UpdatePane"))throw new Exception("Late reply");
    Console.WriteLine("OK  Manual update, no startup check, Escape, timeout screen and duplicate suppression");
    if(Scenery.Available){
     f.OpenSheet("Preflight");f.win.UpdateLayout();
     Action<bool,string> verifyOption=(b,why)=>{if(!b)throw new Exception(why);};
     var music=f.Get<ComboBox>("MusicChoice");
     verifyOption(music.IsVisible&&music.SelectedIndex==0&&music.Items.Count==3,"Music menu");
     f.FocusPad("MusicChoice");f.Navigate(Key.Enter);f.Navigate(Key.Down);f.Navigate(Key.Escape);f.win.UpdateLayout();
     verifyOption(music.SelectedIndex==0&&f.Showing("Preflight"),"Keep current card on cancellation");
     f.FocusPad("FlightRomHelp");f.Navigate(Key.Enter);f.win.UpdateLayout();
     verifyOption(f.Showing("RomPane")&&!f.Showing("Preflight"),"Open Roland guide");
     f.FocusPad("RomExamples");f.Navigate(Key.Enter);f.win.UpdateLayout();
     verifyOption(f.Get<Border>("RomFiles").IsVisible,"Show filenames");
     f.Navigate(Key.Escape);f.win.UpdateLayout();
     verifyOption(f.Showing("Preflight"),"Return to launch options");
     f.FocusPad("FeedbackOpen");f.Navigate(Key.Enter);f.win.UpdateLayout();
     verifyOption(f.Showing("FeedbackPane"),"Open feedback preferences");
     var count=f.Get<System.Windows.Controls.CheckBox>("CMHud");
     var buzz=f.Get<System.Windows.Controls.CheckBox>("CMRumble");
     var weapon=f.Get<System.Windows.Controls.CheckBox>("WeaponRumble");
     var damageBox=f.Get<System.Windows.Controls.CheckBox>("DamageRumble");
     if(!damageBox.IsVisible||damageBox.IsChecked!=true||!weapon.IsVisible||weapon.IsChecked!=true||!count.IsVisible||!buzz.IsVisible||count.IsChecked!=true||buzz.IsChecked!=true)throw new Exception("Feedback defaults");
     var burner=f.Get<System.Windows.Controls.CheckBox>("BurnerRumble");
     var landing=f.Get<System.Windows.Controls.CheckBox>("LandingRumble");
     var gear=f.Get<CheckBox>("GearRumble");
     if(!f.Enhanced||!f.Distant||!burner.IsVisible||!landing.IsVisible||!gear.IsVisible||gear.IsChecked!=true||burner.IsChecked!=true||landing.IsChecked!=true||Roland.Selected!="adlib")throw new Exception("Flight defaults");
     string prefsFile=Path.Combine(Engine.Root,"countermeasures.txt");
     File.WriteAllText(prefsFile,"69");
     if(SavedFeedback(prefsFile)!=(69|32|128))throw new Exception("Upgrade lost preferences");
     for(int mode=0;mode<256;mode++){
      gear.IsChecked=(mode&128)!=0;
      burner.IsChecked=(mode&16)!=0;landing.IsChecked=(mode&32)!=0;Roland.Selected=(mode&64)!=0?"mt32":"adlib";
      count.IsChecked=(mode&1)!=0;buzz.IsChecked=(mode&2)!=0;weapon.IsChecked=(mode&4)!=0;damageBox.IsChecked=(mode&8)!=0;
      if(File.ReadAllText(prefsFile)!=mode.ToString()||SavedFeedback(prefsFile)!=mode)throw new Exception("Feedback setting");
      foreach(bool enhanced in new[]{true,false}){
       string cmargs=Scenery.FeedbackOptions(mode,enhanced);
       if(cmargs.Contains("--original")==enhanced || cmargs.Contains("--cm-hud")!=((mode&1)!=0) || cmargs.Contains("--cm-rumble")!=((mode&2)!=0) || cmargs.Contains("--weapon-rumble")!=((mode&4)!=0) || cmargs.Contains("--damage-rumble")!=((mode&8)!=0)||cmargs.Contains("--burner-rumble")!=((mode&16)!=0)||cmargs.Contains("--landing-rumble")!=((mode&32)!=0)||cmargs.Contains("--gear-rumble")!=((mode&128)!=0))throw new Exception("Feedback flags");
      }
     }
     Roland.Selected="adlib";f.CloseSheet();f.CloseSheet();Console.WriteLine("OK  Independent pre-flight feedback, persistence and both graphics routes");
    }
    Console.WriteLine("OK  Launcher focus, calibration, both campaigns, generator, Steam settings and Back");
    poll.Stop();
    f.test=true;f.OpenSheet("ConfigPane");f.win.UpdateLayout();
    if(!f.Get<Button>("ImportCD").IsVisible||!f.Get<Button>("CDGuide").IsVisible)throw new Exception("Missing CD controls");
    f.ShowImport();f.CloseSheet();
    var pad=new FlightPort{id=0,name="DualSense",vid=0x54c,pid=0xce6};
    var joystick=new FlightPort{id=3,name="Logitech",vid=0x46d,pid=0xc215};
    f.ports=new List<FlightPort>{pad};
    f.Get<ComboBox>("FlightDevice").ItemsSource=f.ports;
    f.ChooseDevice(pad,false);
    f.OpenSheet("PadPane");f.win.UpdateLayout();
    if(f.Get<System.Windows.FrameworkElement>("DeviceRow").IsVisible)throw new Exception("Single controller should bypass the chooser");
    f.ports=new List<FlightPort>{pad,joystick};
    var devices=f.Get<ComboBox>("FlightDevice");
    devices.ItemsSource=f.ports;
    devices.SelectedIndex=1;f.win.UpdateLayout();
    if(!devices.IsVisible||Gameport.Active!=joystick||f.ActiveDiagram()!="extreme"||f.NativeProfile!=1)throw new Exception("Second stick not selected");
    f.FocusPad("FlightDevice");f.Navigate(Key.Right);
    if(!f.Get<Button>("Identify").IsKeyboardFocusWithin)throw new Exception("Cannot reach identify by controller");
    var chart=f.Get<ComboBox>("CardChoice");
    for(int i=1;i<FlightPort.Cards.Length;i++){
     chart.SelectedIndex=i;
     if(f.ActiveDiagram()!=FlightPort.Cards[i]||f.NativeProfile!=1)throw new Exception("Diagram changed the controller");
    }
    chart.SelectedIndex=0;
    var snapshot=Environment.GetEnvironmentVariable("FD_TEST_CARD");
    if(!String.IsNullOrEmpty(snapshot))f.Render(snapshot);
    devices.SelectedIndex=0;if(f.ActiveDiagram()!="ps5")throw new Exception("Gamepad card not restored");
    f.CloseSheet();Gameport.Active=null;f.test=false;
    Console.WriteLine("OK  Single and dual controllers, identify navigation, 12 card choices, isolated flight selection");
    Console.WriteLine("OK  CD settings, import window and close");
    f.win.Close();
   }else if(++ticks>=200){poll.Stop();f.win.Close();}
  };
  poll.Start();app.Run(f.win);
  if(!ready)throw new Exception("Controller status did not update.");
  Console.WriteLine("OK  WPF analogue startup, reconnect and disconnect, no repeat probe on steady input");
 }
}
