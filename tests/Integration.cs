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
 static void MainTest(){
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
  manager.Apply(false,null,false,true);
  var test=new SteamShortcuts(File.ReadAllBytes(shortFile));
  Check(test.Has(SteamShortcuts.Other)&&!test.Has(SteamShortcuts.Title),"Individual shortcut choice");
  manager.Apply(false,null);
  foreach(var xbox in new[]{"xboxone","xbox360"}){
   string xboxCfg=File.ReadAllText(Path.Combine(settings,"configset_controller_"+xbox+".vdf"));
   foreach(var mode in new[]{"Joystick","Keyboard"}){
    string name="SC_Flight_"+mode+"_controller_"+xbox+".vdf";
    Check(xboxCfg.Contains(name)&&File.Exists(Path.Combine(tmp,name)),"Missing Xbox layout");
   }
  }
  Check(File.ReadAllText(cfg).Contains("SC_Flight_Joystick_controller_triton.vdf"),"Missing analogue layout");
  Check(File.ReadAllText(cfg).Contains("SC_Flight_Keyboard_controller_triton.vdf"),"Missing digital layout");
  var installed=Files(steam);manager.Apply(false,null);Equal(installed,Files(steam));
  uint digital,analog;
  Check(manager.CheckProfile(false,out digital)==null&&digital!=0,"Digital profile");
  Check(manager.CheckProfile(true,out analog)==null&&analog!=0&&analog!=digital,"Analogue profile");
  File.Delete(Path.Combine(tmp,"SC_Flight_Joystick_controller_triton.vdf"));
  Check(manager.CheckProfile(true,out analog)!=null,"Detect absent template");
  var absent=Files(steam);
  running=true;
  try{manager.RepairProfile(true);throw new Exception("Live profile repair allowed");}catch(IOException){}
  Equal(absent,Files(steam));running=false;
  manager.RepairProfile(true);Equal(installed,Files(steam));
  File.Delete(shortFile);
  Check(manager.CheckProfile(false,out digital)!=null,"Detect absent shortcut");
  manager.RepairProfile(true);manager.RepairProfile(false);Equal(installed,Files(steam));
  Console.WriteLine("OK  Both preset checks, missing shortcut and template repairs, running Steam blocks repair");
  manager.Apply(true,null);Equal(start,Files(steam));
  Console.WriteLine("OK  Fresh install, one then both presets, offline check, idempotence, rollback, removal");
  var upgrade=new SteamShortcuts(null);
  var before=upgrade.Add(SteamShortcuts.Legacy,app,"",null);
  var originalUpgrade=upgrade.Encode();
  var entry=upgrade.Add(SteamShortcuts.Legacy,app,"--digital",null);
  upgrade.RenamePreset(entry);
  Check(entry.id==before.id&&upgrade.Matches(entry,app,false),"Preserve shortcut identity");
  Check(upgrade.Undo(entry)&&upgrade.Encode().SequenceEqual(originalUpgrade),"Restore previous shortcut name");
  Console.WriteLine("OK  Shortcut names upgraded without changing IDs and restored");
  var file=new SteamShortcuts(null);
  file.Add("My other game",app,"",null);
  var legacy=file.Add(SteamShortcuts.Title,Path.Combine(root,"older","Flight Deck.exe"),"",null);
  file.Add(SteamShortcuts.Other,Path.Combine(root,"older","Flight Deck Analogue.exe"),"",null);
  File.WriteAllBytes(shortFile,file.Encode());
  File.WriteAllText(cfg,"\"controller_config\"\n{\n\t\"strike commander - flight deck (keyboard)\"\n\t{\n\t\t\"template\" \"my_custom.vdf\"\n\t}\n}\n");
  Directory.CreateDirectory(Path.Combine(config,"grid"));
  var savedGrid=Path.Combine(config,"grid",legacy.id+"p.jpg");
  File.WriteAllText(savedGrid,"hand chosen");
  var template=Path.Combine(tmp,"SC_Flight_Joystick_controller_triton.vdf");
  File.WriteAllText(template,"modified template");
  var orig=Files(steam);
  var art=SteamArt.Prepare(steam,"dummy",(i,key)=>{throw new IOException("no connection");});
  Check(art.images[3]!=null&&art.status.Contains("unavailable"),"Offline fallback");
  var mock=SteamArt.Prepare(steam,"dummy",(i,key)=>new SteamArt.Image{gridDB=true,data=art.images[3].data,ext=".png"});
  manager.Apply(false,mock);
  Check(File.ReadAllText(cfg).Contains("my_custom.vdf")&&File.ReadAllText(template)=="modified template","Modified control settings");
  Check(File.ReadAllText(savedGrid)=="hand chosen"&&!File.Exists(Path.ChangeExtension(savedGrid,"png")),"Custom grid art");
  var first=Files(steam);manager.Apply(false,mock);Equal(first,Files(steam));
  Check(manager.CheckProfile(true,out analog)==null,"Alternative template name");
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
  var other=new SteamShortcuts(null);other.Add(SteamShortcuts.Title,Path.Combine(root,"other.exe"),"",null);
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
 [STAThread] public static int Main(){
  try{MainTest();return 0;}catch(Exception e){Console.Error.WriteLine(e);return 1;}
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
   if(f.stick.Contains("Connect your controller")){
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
    Console.WriteLine("OK  Launcher focus, calibration, both campaigns, generator, Steam settings and Back");
    poll.Stop();f.win.Close();
   }else if(++ticks>=200){poll.Stop();f.win.Close();}
  };
  poll.Start();app.Run(f.win);
  if(!ready)throw new Exception("Controller status did not update.");
  Console.WriteLine("OK  WPF analogue startup, reconnect and disconnect, no repeat probe on steady input");
 }
}
