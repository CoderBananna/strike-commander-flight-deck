using System;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Media;
using System.Windows.Controls;
using System.Windows.Markup;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using System.Threading;
using System.Threading.Tasks;
using System.Diagnostics;
using System.Collections.Generic;
using Forms=System.Windows.Forms;

// Opt into the .NET 4.8 networking defaults, including Windows TLS negotiation.
[assembly: System.Runtime.Versioning.TargetFramework(".NETFramework,Version=v4.8")]
[assembly: System.Reflection.AssemblyFileVersion("2.1.4.1")]
[assembly: System.Reflection.AssemblyTitle("Strike Commander - Flight Deck")]
[assembly: System.Reflection.AssemblyProduct("Strike Commander - Flight Deck")]
[assembly: System.Reflection.AssemblyDescription("Community launcher for Strike Commander with enhanced scenery, missile fixes, modern controls and Asset Studio.")]

partial class Flight{
 Window win;
 TextBox path;
 Button launch;
 RadioButton cd,floppy;
 DispatcherTimer delay=new DispatcherTimer();
 bool test,working;
 int serial;
 string[] docs=new string[6];
 string extras;
 string trusted="";
 string steam="";
 T Get<T>(string name)where T:class{return win.FindName(name) as T;}
 bool Hard{get{return floppy.IsChecked==true;}}
 string Folder{get{return Environment.ExpandEnvironmentVariables(path.Text.Trim().Trim('"'));}}
 static Brush Tint(string hex){return (Brush)new BrushConverter().ConvertFromString(hex);}
 void Status(string msg,bool good){
  var c=Tint(good?"#83D9BD":"#F6BD79");
  var s=Get<TextBlock>("Status");var state=Get<TextBlock>("FolderStatus");state.Text=msg;state.Foreground=c;
  s.Text=msg;s.ToolTip=msg;s.Foreground=c;Get<System.Windows.Shapes.Ellipse>("Lamp").Fill=c;
 }
 void Describe(){
  Get<TextBlock>("Details").Text=Hard?"Prideaux has flares and chaff in the final duel, making his YF-23 harder to hit.":"Only the final duel changes. All the other flight and damage fixes stay on.";
 }
 void DiagnosticSettings(){
  try{
   Fixer.Settings=String.Format("Route {0} profile {1} port {2} Steam layout launch {3}\nGame verified {4} scenery {5} feedback {6:X} assist {7}",
    IsAnalog?"joystick":"keyboard",profile,active==null?"none":active.Key,SteamLaunch(),trusted!="",Enhanced,FeedbackFlags,Get<CheckBox>("Assist").IsChecked==true);
   if(stickSettings!=null)Fixer.Settings+=String.Format("\nCalibration {0} centre {1}/{2} spans {3}/{4} deadzone {5}",stickSettings.Valid,stickSettings.x,stickSettings.y,stickSettings.right-stickSettings.left,stickSettings.bottom-stickSettings.top,stickSettings.halfPercent);
   Fixer.Settings+="\nSDL probe "+probeState+" match profile "+MatchInput+" session pending "+Directory.Exists(Path.Combine(Analogue.Folder,"session"));
  }catch{Fixer.Settings="Controls not initialised";}
 }
 string probeState="unknown";
 void Error(Exception e){Status(e.Message,false);if(!test){DiagnosticSettings();Fixer.Warn("Launcher",e);}}
 void Open(string x){
  try{if(!File.Exists(x)&&!Directory.Exists(x))throw new IOException("This item is no longer available. Check the game folder.");
    if(File.Exists(x)&&Path.GetExtension(x).ToLowerInvariant()!=".pdf")throw new IOException("Only PDF documents can be opened here.");
    Process.Start(new ProcessStartInfo(x){UseShellExecute=true});
  }catch(Exception e){Error(e);}
 }
 void Library(string p){
  docs=Engine.Books(p).Concat(Bonus.Find(p)).ToArray();
  var names=new[]{"Pilot’s manual","Reference card","Tactical Operations","Playtesters’ guide","Strategy guide","Chris Roberts bibliography"};
  for(int i=0;i<6;i++){
   var b=Get<Button>("Book"+i);bool ok=docs[i]!=null;
   DockPanel d=new DockPanel();
   var icon=new System.Windows.Shapes.Path {Data=Geometry.Parse(i==1?"M0,2 L20,2 20,17 0,17Z M4,7 L16,7 M4,11 L9,11 M12,11 L16,11":"M2,0 H13 L18,5 V21 H2 Z M13,0 V6 H18 M6,10 H14 M6,14 H13"),Stroke=Tint("#EDB870"),StrokeThickness=1.4,VerticalAlignment=VerticalAlignment.Center,Width=22,Margin=new Thickness(0,0,12,0)};
   DockPanel.SetDock(icon,Dock.Left);d.Children.Add(icon);
   string src=i>3?"GOG bonus":i==1||i==3?"Steam extra":"Game manual";
   var label=new TextBlock{Text=src+(ok?"   /   PDF   ↗":"   /   Missing"),FontFamily=new FontFamily("Segoe UI"),Foreground=Tint("#B0C9D9"),FontSize=15,VerticalAlignment=VerticalAlignment.Center};
   DockPanel.SetDock(label,Dock.Right);d.Children.Add(label);
   d.Children.Add(new TextBlock{Text=names[i],VerticalAlignment=VerticalAlignment.Center,FontSize=19});
   b.Content=d;b.IsEnabled=ok;b.ToolTip=docs[i]??"Document missing in this installation";
   System.Windows.Automation.AutomationProperties.SetName(b,names[i]);
  }
  extras=String.IsNullOrEmpty(p)?null:Path.Combine(p,"Extras");
  if(!Directory.Exists(extras)){var first=docs.FirstOrDefault(v=>v!=null);extras=first==null?null:Path.GetDirectoryName(first);}
  Get<Button>("Extras").IsEnabled=Directory.Exists(extras);
  var saves=Get<Button>("Saves");saves.IsEnabled=Directory.Exists(Engine.Profile);
  saves.ToolTip=saves.IsEnabled?Engine.Profile:"Your local profile is created on first launch.";
 }
 async void Check(){
  delay.Stop();int n=++serial;string p=Folder;
  launch.IsEnabled=false;trusted="";Library(p);
  Status("Checking game files…",true);
  string err=await Task.Run(()=>Engine.Check(p));
  if(n!=serial||working||p!=Folder)return;
  if(err==null){trusted=p;launch.IsEnabled=true;Status(String.Equals(p,steam,StringComparison.OrdinalIgnoreCase)?"Steam installation verified":File.Exists(Path.Combine(p,"goggame-1207659195.info"))?"GOG installation verified":"Compatible CD installation verified",true);
   try{Engine.Save(p,Hard);}catch(Exception e){Status(e.Message,false);}
   if(win.IsActive&&!win.IsKeyboardFocusWithin&&ActiveRows()==homeRows)FocusPad("Launch");
   ResumeLaunch();
  }else{resume=null;Status(err,false);if(ActiveRows()==homeRows)FocusPad("Settings");}
 }
 void Change(){
  ++serial;delay.Stop();launch.IsEnabled=false;trusted="";
  foreach(var label in new[]{"Book0","Book1","Book2","Book3","Book4","Book5","Extras"})Get<Button>(label).IsEnabled=false;
  Status("Checking folder…",true);delay.Start();
 }
 void Find(){
  steam=Engine.FindSteam().FirstOrDefault()??"";
  if(steam!=""){path.Text=steam;Check();}
  else Status("Open Settings to find your game or import a CD.",false);
 }
 void Pick(){
  using(var f=new Forms.FolderBrowserDialog()){
   f.Description="Select the Strike Commander folder containing STRIKE.EXE";f.ShowNewFolderButton=false;
   if(Directory.Exists(Folder))f.SelectedPath=Folder;
   if(f.ShowDialog()==Forms.DialogResult.OK){path.Text=f.SelectedPath;Check();}
  }
 }
 string stick="Checking the controller…";
 int stickProbe;
 readonly DispatcherTimer watchStick=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(1250)};
 string lastPort;
 static string CurrentPort(){
  int x,y;
  try{return Gameport.Read(out x,out y);}
  catch(System.Runtime.InteropServices.ExternalException){return null;}
 }
 void RefreshStick(string port){
  if(port==lastPort||working||!IsAnalog||cliMode=="--digital")return;
  lastPort=port;ProbeStick();
  if(sheetName=="Preflight"||sheetName=="FeedbackPane"){RefreshDevices();ProbeGrips();}
 }
 async void ProbeStick(){
  if(test||!IsAnalog)return;
  int which=++stickProbe;
  string port=lastPort;
  var line=Get<TextBlock>("PlayInfo");
  try{
   string dev=await Task.Run(()=>Analogue.Probe());
   if(!IsAnalog||which!=stickProbe||!win.IsLoaded)return;
   // Record availability only, never axes or buttons. The SDL probe runs in Steam's process tree.
   probeState=dev==""?"unknown":dev=="none"?"absent":"present";
   if(dev!="")try{
    File.WriteAllLines(Path.Combine(Analogue.Folder,"check","input-status.txt"),new[]{
     "Windows joystick = "+(port==null?"absent":"present"),
     "DOSBox joystick = "+(dev=="none"?"absent":"present")});
   }catch(IOException){}catch(UnauthorizedAccessException){}
   stick=NativeProfile>0?FlightPort.Profiles[profile]+" ready":dev=="none"?"Check Steam Input":
     dev==""?"Connect your controller":"Stick ready";
   line.ToolTip=active!=null?active.ToString():dev=="none"?"Check that Steam Input is enabled for Flight Deck.":dev;
   if(dev=="none")line.Foreground=Tint("#F6BD79");
   else if(dev!="")line.Foreground=Tint("#83D9BD");
  }catch(Exception e){
   if(!IsAnalog||which!=stickProbe||!win.IsLoaded)return;
   stick="Check controller before launch";line.ToolTip=e.Message;
  }
  if(!working)line.Text=stick;
 }
 void Lock(bool value){
  working=value;Get<Button>("Studio").IsEnabled=!value;
  Get<CheckBox>("Enhanced").IsEnabled=!value&&Scenery.Available;
  Get<CheckBox>("Distant").IsEnabled=!value&&Enhanced;
  Get<CheckBox>("GripRadio").IsEnabled=!value;
  foreach(var name in FeedbackControls)Get<CheckBox>(name).IsEnabled=!value&&Scenery.Available;
  Get<ComboBox>("MusicChoice").IsEnabled=Get<Button>("AddRoms").IsEnabled=!value&&Scenery.Available;
  Get<CheckBox>("Assist").IsEnabled=!value&&Steering.Available;
  Get<CheckBox>("MatchInput").IsEnabled=!value;Get<Button>("Calibrate").IsEnabled=!value;
  foreach(var ctrl in new Control[]{Get<RadioButton>("Digital"),Get<RadioButton>("Analog"),Get<Button>("Integration"),Get<Button>("Practice"),Get<Button>("SaveLab"),path,launch,floppy,cd,Get<Button>("Browse"),Get<Button>("Detect")})ctrl.IsEnabled=!value;
  Get<TextBlock>("PlayInfo").Text=value?"Preparing your local profile…":stick;
 }
 void Guides(bool print){
  try{Practice.Cards(print,IsAnalog,ActiveDiagram());}catch(Exception e){Error(e);}
 }
 void HideMenu(){Get<Grid>("Panel12").Visibility=Visibility.Collapsed;Get<CheckBox>("TrialAI").IsChecked=false;Get<Button>("Practice").Focus();}
 void Fly12(string code){
  bool ai=Get<CheckBox>("TrialAI").IsChecked==true;
  HideMenu();Preflight(code,ai);
 }
 async void Play(string mission=null,bool ai=false,StudioFlight custom=null){
  if(working||trusted==""||Folder!=trusted){if(custom!=null)custom.Notify("cancelled","The game folder changed.");return;}
  Fixer.Stage="preflight";
  string p=trusted;bool mode=Hard,analog=IsAnalog,enhanced=Enhanced,distant=Distant;
  if(!test&&RefreshDevices()&&ports.Count>1&&IsAnalog){Status("Controllers changed. Check Control mappings before flying.",false);return;}
  var chosen=analog?active:null;
  int native=NativeProfile;
  int extremePort=native==1?chosen.id:-1;
  bool route=chosen!=null&&(ports.Count>1||native>0||chosen.id!=0);
  string flightPort=route?chosen.Route(native==1?0:native):null;
  bool recorder=custom!=null&&custom.TrackDamage&&Scenery.Available;
  int feedback=FeedbackFlags;
  bool host=enhanced||recorder||feedback!=0;
  try{
   if(custom==null){
    Engine.Save(p,mode);SaveControls();
    if(!ReadyForInput(false,mission,ai))return;
   }
  }catch(Exception e){Error(e);return;}
  Fixer.Stage="flight";
  Lock(true);Engine.Studio=custom!=null;
  try{
   string grips=RadioRoute&&gripPreference!=""?await Task.Run(()=>Scenery.ProbeRadio()):"";
   if(grips!=gripPreference)grips="";
   if(grips!="")host=true;
   bool gl=SteamGL&&cliMode!=null;
   string app=await Task.Run(()=>Engine.Prepare(p,mode,gl));
   bool assist=analog&&Assist;
   if((assist||route)&&!host)app=Steering.Prepare(app);
   if(mission!=null||ai)await Task.Run(()=>Practice.Configure(mission,ai,analog));
   Library(p);
   Get<TextBlock>("PlayInfo").Text="Game running  •  return here when you finish flying.";
   var si=new ProcessStartInfo(app,(mission!=null||ai)?@"-conf ..\dosboxSC.conf -conf ..\FD12.conf -noconsole":!analog?@"-conf ..\dosboxSC.conf -conf ..\Flight.conf -noconsole":@"-conf ..\dosboxSC.conf -conf ..\FlightAnalog.conf -noconsole"){WorkingDirectory=Path.GetDirectoryName(app),UseShellExecute=false};
   if(host)si=await Task.Run(()=>Scenery.Prepare(mode,analog,assist,mission!=null,ai,distant,stickSettings,(feedback&64)!=0));
   else if(assist)Steering.Configure(si,stickSettings,gl);
   if(host)si.Arguments+=Scenery.FeedbackOptions(feedback,enhanced);
   if(grips!=""){
    si.EnvironmentVariables["FD_RADIO_DEVICE"]=grips;
    si.Arguments+=" --grip-radio"+(mission!=null&&!si.Arguments.Contains("--sortie")?" --sortie":"");
   }
   if(custom!=null){
    var target=await Task.Run(()=>custom.Apply(Engine.Profile,mode,host));
    if(host)si.WorkingDirectory=target;
    if(recorder){
     custom.ArmInspection(si);
    }
   }
   if(route){
    si.EnvironmentVariables["FD_FLIGHT_PORT"]=flightPort;
    if(!assist)si.EnvironmentVariables["FD_RAW"]="1";
    if(!host)si.EnvironmentVariables["SDL_VIDEODRIVER"]="windib";
   }
   if(extremePort>=0)Extreme.Configure(si,host);
   int exitCode;
   Analogue.Begin(analog,stickSettings,assist);
   try{if(mission!=null)Practice.Controls();using(var proc=Process.Start(si))using(var logitech=extremePort<0?null:new Extreme(proc,extremePort)){
    if(custom!=null)custom.Notify("running");
    win.WindowState=WindowState.Minimized;
    await Task.Run(()=>proc.WaitForExit());
    exitCode=proc.ExitCode;
    win.WindowState=WindowState.Normal;win.Activate();
   }}finally{Analogue.Restore();}
   if(exitCode!=0){
    Fixer.Stage="flight exit 0x"+exitCode.ToString("X8");
    if(custom!=null)custom.Notify("incomplete","The game closed unexpectedly. No result was recorded.");
    Error(new Exception((enhanced?"Enhanced scenery exited with code 0x":"DOSBox exited with code 0x")+exitCode.ToString("X8")+". Unsaved mission progress may be lost."+
     (enhanced?" Try original graphics or check your controller.":assist?" If this happens again, try turning off Steering assist for one flight.":"")));
   }else if(custom!=null&&custom.design!=null){
    string stage;
    var result=custom.Debrief(Engine.Profile,out stage);
    custom.Notify(stage,result);
    Status(result,true);
    MessageBox.Show(win,custom.design.title+"\n\n"+result+"\n\nReturn to the Studio tab for the mission map and debrief. Your original game saves are unchanged.",
     "Flight Deck   /   Mission debrief",MessageBoxButton.OK,MessageBoxImage.Information);
   }else Status("DOSBox closed. Ready to fly again.",true);
  }catch(Exception e){
   if(custom!=null)custom.Notify("incomplete","The launcher could not complete this flight. Check Flight Deck for details.");
   Error(e);
  }finally{Fixer.Stage="menu";if(custom!=null)custom.ClearInspection();Engine.Studio=false;Lock(false);}
 }
 void PickMode(){
  Describe();
  if(trusted.Length>0&&!test)try{Engine.Save(trusted,Hard);}catch(Exception e){Status(e.Message,false);}
 }
 public Flight(bool selfTest,string preset){
  test=selfTest;
  using(var s=Engine.Resource("Flight.xaml"))win=(Window)XamlReader.Load(s);
  path=Get<TextBox>("Folder");cd=Get<RadioButton>("CD");floppy=Get<RadioButton>("Floppy");launch=Get<Button>("Launch");
  try{
   string art=Path.Combine(Engine.Here,"StrikeCommander.png");
   BitmapImage bmp=new BitmapImage();
   using(Stream stream=File.Exists(art)?(Stream)File.OpenRead(art):Engine.Resource("StrikeCommander.png")){
    bmp.BeginInit();bmp.CacheOption=BitmapCacheOption.OnLoad;bmp.StreamSource=stream;bmp.EndInit();bmp.Freeze();
   }
   Get<Image>("Art").Source=bmp;
  }catch{Get<StackPanel>("Wordmark").Visibility=Visibility.Visible;}
  using(var s=Engine.Resource("Sunset.jpg")){
   var sky=new BitmapImage();sky.BeginInit();sky.CacheOption=BitmapCacheOption.OnLoad;sky.StreamSource=s;sky.EndInit();sky.Freeze();Get<Image>("Sunset").Source=sky;
  }
  InitPanel();InitModes(preset);InitCalibration();WireGraphics();WireStudio();WireCouch();WireNeo();ExplainControls(win);
  if(!test)resume=Transfer.Take(Executable,preset);
  var settings=Engine.Settings();
  steam=Engine.FindSteam().FirstOrDefault()??"";
  path.Text=File.Exists(Path.Combine(settings[0],"STRIKE.EXE"))?settings[0]:steam!=""?steam:Bonus.Gog();
  if(settings[1]=="Floppy")floppy.IsChecked=true;
  Describe();
  cd.Checked+=(o,e)=>PickMode();floppy.Checked+=(o,e)=>PickMode();
  Get<Button>("RumbleLab").Click+=(o,e)=>{
   DiagnosticSettings();
   try{RumbleLab.Show(win);}catch(Exception ex){Error(ex);}
  };
  Get<Button>("Diagnostic").Click+=(o,e)=>{Fixer.Stage="settings";DiagnosticSettings();Fixer.View("Launcher",false);};
  Get<Button>("ImportCD").Click+=(o,e)=>{try{ShowImport();}catch(Exception ex){Error(ex);}};
  Get<Button>("CDGuide").Click+=(o,e)=>{try{Practice.Manual(false);Process.Start(new ProcessStartInfo(Path.Combine(Engine.Root,"Reference 1.2","CD.html")){UseShellExecute=true});}catch(Exception ex){Error(ex);}};
  Get<Button>("Browse").Click+=(o,e)=>Pick();Get<Button>("Detect").Click+=(o,e)=>Find();
  Get<Button>("Extras").Click+=(o,e)=>Open(extras);
  Get<Button>("Saves").Click+=(o,e)=>Open(Engine.Profile);
  for(int j=0;j<6;j++){int k=j;Get<Button>("Book"+j).Click+=(o,e)=>OpenBook(k);}
  launch.Click+=(o,e)=>Preflight(null,false);
  Get<Button>("Practice").Click+=(o,e)=>{
   if(working||trusted==""||trusted!=Folder){Status("Select a verified game folder first.",false);return;}
   OpenMissions();
  };
  Get<Button>("Manual").Click+=(o,e)=>{try{Practice.Manual(true);}catch(Exception ex){Error(ex);}};
  Get<Button>("Controls").Click+=(o,e)=>Guides(false);
  Get<Button>("PrintCards").Click+=(o,e)=>Guides(true);
  Get<Button>("Back12").Click+=(o,e)=>HideMenu();
  Get<Button>("TrialCampaign").Click+=(o,e)=>Fly12(null);
  WireOperations();
  WireNavigation();WireUpdates();
  delay.Interval=TimeSpan.FromMilliseconds(450);delay.Tick+=(o,e)=>Check();
  path.TextChanged+=(o,e)=>Change();path.KeyDown+=(o,e)=>{if(e.Key==System.Windows.Input.Key.Enter)Check();};
  win.Closing+=(o,e)=>{if(working){e.Cancel=true;Status("Please finish the active game before closing Flight Deck.",false);}};
  var bounds=SystemParameters.WorkArea;
  win.MinWidth=Math.Min(win.MinWidth,bounds.Width);win.MinHeight=Math.Min(win.MinHeight,bounds.Height);
  win.Width=Math.Min(win.Width,bounds.Width);win.Height=Math.Min(win.Height,bounds.Height);
  // Start asynchronous probes only once the WPF dispatcher is running.
  if(!test){
   // Only rerun the DOSBox check on a change in joystick availability.
   watchStick.Tick+=(o,e)=>{
    if(!working&&win.IsActive)RefreshDevices();
    if(!working&&win.IsActive&&IsAnalog&&cliMode!="--digital")RefreshStick(CurrentPort());
   };
   SetScreen(true);
   win.Loaded+=(o,e)=>{
    Check();ControlsChanged();watchStick.Start();
    if(ports.Count>1&&!ports.Any(d=>d.Key==preferred)&&resume==null){
     OpenSheet("PadPane");FocusPad("FlightDevice");
     Get<TextBlock>("DiagramHint").Text="Choose a stick or use Press to identify. You can still use a pad in the menus.";
    }
   };
   win.Closed+=(o,e)=>{watchStick.Stop();++stickProbe;};
  }
 }
 void Render(string filename){
  var pane=(FrameworkElement)((Viewbox)win.Content).Child;
  pane.Measure(new Size(1440,864));pane.Arrange(new Rect(0,0,1440,864));pane.UpdateLayout();
  var image=new RenderTargetBitmap(1440,864,96,96,PixelFormats.Pbgra32);image.Render(pane);
  var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(image));using(var s=File.Create(filename))enc.Save(s);
 }
 void Test(string folder,bool prepare){
  if(!Directory.Exists(steam))throw new Exception("Steam not found");
  var log=new List<string>();
  string er=Engine.Check(steam);if(er!=null)throw new Exception(er);
  log.Add(steam);Library(steam);log.AddRange(docs);
  if(docs.Take(4).Any(x=>x==null))throw new Exception("Missing installed book");
  if(Engine.Check(folder)==null)throw new Exception("Unsupported folder accepted");
  foreach(bool hard in new[]{false,true,false}){
   if(hard)floppy.IsChecked=true;else cd.IsChecked=true;
   if(Hard!=hard)throw new Exception("Switch failed");
   Engine.Save(steam,hard);
   if((Engine.Settings()[1]=="Floppy")!=hard)throw new Exception("Choice not saved");
   if(prepare){
    var original=Engine.Prepare(steam,hard,hard);
    if(Steering.Available){
     var alt=Steering.Prepare(original);
     if(alt==original||Engine.Hash(alt)!=Engine.Hash(original))throw new Exception("Alternate runtime mismatch");
     if(Engine.Hash(Path.Combine(Steering.Folder,"SDL.dll"))!=Engine.Hash(Steering.Library))throw new Exception("Steering build mismatch");
    }
    foreach(bool analog in new[]{false,true}){
    string cfg=File.ReadAllText(Path.Combine(Engine.Profile,analog?"FlightAnalog.conf":"Flight.conf"));
    if(cfg.Contains("output=opengl")!=hard)throw new Exception("Wrong display mode");
    if(!cfg.Contains(hard?"FLOPPY.ISO":"CD.ISO")||cfg.Contains("joysticktype=2axis")!=analog)throw new Exception("Incorrect mount or mode");
    log.Add(cfg);
    Get<RadioButton>(analog?"Digital":"Analog").IsChecked=true;Get<RadioButton>(analog?"Analog":"Digital").IsChecked=true;
    if(IsAnalog!=analog||File.ReadAllLines(preferences)[0]!=(analog?"analogue":"digital"))throw new Exception("Mode persistence failed");
    foreach(bool trial in new[]{true,false}){
     foreach(string code in Practice.Codes){
      string practice=Practice.Configure(code,trial,analog);
      if(File.ReadAllText(practice).Contains("output=opengl")!=hard)throw new Exception("Practice display mismatch");
      if(File.ReadAllText(practice).Contains("joysticktype=2axis")!=analog)throw new Exception("Wrong flight mode");
      string dir=Path.Combine(Engine.Profile,"DRILL12");
      if(!File.ReadAllText(practice).Contains("cd DRILL12") || !System.Text.Encoding.ASCII.GetString(File.ReadAllBytes(Path.Combine(dir,"OP2MISN.IFF"))).Contains("MISN-"+code))throw new Exception("Bad route "+code);
      if(Engine.Hash(Path.Combine(dir,"SC.CFG"))!=Engine.Hash(Path.Combine(Engine.Profile,Practice.All.Single(x=>x.code==code).page==0?"SCTO1.CFG":"SC.CFG")))throw new Exception("Wrong campaign");
      if(Engine.Hash(Path.Combine(dir,"STRIKE.EXE"))!=(trial?Practice.PilotHash:Engine.Hash(Path.Combine(Engine.Profile,"STRIKE.EXE"))))throw new Exception("Practice executable mismatch");
      log.Add("OK "+code+" trial "+trial+" analogue "+analog);
     }
    }
    if(!File.ReadAllText(Practice.Configure(null,true,analog)).Contains("ai12.exe"))throw new Exception("Experiment not selected");
    log.Add("OK campaign");
    }
    Get<RadioButton>("Digital").IsChecked=true;
   }
   Library(steam);Status("Steam installation verified",true);
   Render(Path.Combine(folder,hard?"Floppy.png":"Deck.png"));
  }
  Get<RadioButton>("Analog").IsChecked=true;
  // A nested panel has no button on the home screen. Exercise the same
  // forward/back route the player uses, including the three ROM help links.
  foreach(var sheet in openers.Keys){
   OpenSheet(sheet);Render(Path.Combine(folder,sheet+".png"));
   foreach(var link in new[]{"FeedbackOpen","FlightRomHelp","ConfigRomHelp","StudioRomHelp"}){
    if(!sheets[sheet].SelectMany(row=>row).Contains(link))continue;
    Get<Button>(link).RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
    string child=link=="FeedbackOpen"?"FeedbackPane":"RomPane";
    if(sheetName!=child||parentSheet!=sheet)throw new Exception("Panel did not open: "+link);
    Render(Path.Combine(folder,child+".png"));CloseSheet();
    if(sheetName!=sheet||parentSheet!=null)throw new Exception("Panel did not return: "+link);
   }
   CloseSheet();
  }
  Render(Path.Combine(folder,"Analogue.png"));
  if(Scenery.Available){
   Get<CheckBox>("Enhanced").IsChecked=true;
   Render(Path.Combine(folder,"Enhanced.png"));
   if(prepare){
    foreach(bool to in new[]{false,true})foreach(bool hard in new[]{false,true})foreach(bool analog in new[]{false,true})foreach(bool ai in new[]{false,true}){
     var session=Scenery.Prepare(hard,analog,analog,to,ai,true,new Stick());
     var cfg=File.ReadAllText(Path.Combine(Engine.Profile,"FDVIEW.conf"));
     if(!cfg.Contains(to?"sortie.exe":ai?"ai12.exe":"sccd.exe")||!cfg.Contains(hard?"FLOPPY.ISO":"CD.ISO")||!session.Arguments.Contains("--buildings")||session.Arguments.Contains("--stick")!=analog)throw new Exception("Scenery route failed");
    }
   }
  }
  ShowUpdate(ReleaseStatus.Read("{\"tag_name\":\"v"+ReleaseStatus.Installed+"\",\"draft\":false,\"prerelease\":false}",ReleaseStatus.Installed));
  Render(Path.Combine(folder,"Updates.png"));HideUpdates();
  ShowCalibration();Render(Path.Combine(folder,"Calibration.png"));HideCalibration();
  ShowSteam();Render(Path.Combine(folder,"Steam.png"));HideSteam();
  OpenMissions();
  Render(Path.Combine(folder,"Practice.png"));
  if(prepare){
   foreach(var m in Practice.All){
    SelectMission(m);
    if(m.scan.Length==6&&Get<Image>("GuideMap").Source==null)throw new Exception("Map unavailable "+m.code);
   }
  }
  ChooseGame(true);Get<ListBox>("Sorties").SelectedIndex=7;
  Render(Path.Combine(folder,"Tactical.png"));HideMenu();
  ShowGenerator();Render(Path.Combine(folder,"Generator.png"));ShowGenerator(true);Get<ComboBox>("ProgressPoint").SelectedIndex=7;Render(Path.Combine(folder,"GeneratorTO.png"));CloseGenerator();
  Practice.Manual(false);
  File.WriteAllLines(Path.Combine(folder,"verified.txt"),log);
 }
 [STAThread] public static int Main(string[] args){
  Engine.UsePreview();
  bool qa=args.Length==2 && (args[0]=="--verify"||args[0]=="--render");
  string dest=qa?Path.GetFullPath(args[1]):"";
  try{
   if(args.Length==1&&args[0]=="--rumble-lab"){new Application();RumbleLab.Show(null);return 0;}
   if(args.Length==2&&args[0]=="--report-test"){
    Fixer.Write(Path.Combine(Path.GetFullPath(args[1]),"Launcher"),Fixer.Collect("Launcher",new IOException("private_test_name")));
    return 0;
   }
   if(args.Length==1&&args[0]=="--neosc")return Neo.Direct();
   if(qa){Directory.CreateDirectory(dest);Engine.Root=dest;}
   bool granted;
   using(var guard=new Mutex(true,qa?"Local\\SCFlightTest"+Guid.NewGuid().ToString("N"):"Local\\SCFlightDeck_v1",out granted)){
    if(!granted){MessageBox.Show("Flight Deck is already open. Choose Control mappings there to switch modes.","Strike Commander");return 1;}
    if(args.Length==1&&(args[0]=="--setup-steam"||args[0]=="--remove-steam"))
     return SetupShortcut(args[0]=="--remove-steam");
    if(!qa)Analogue.Restore();
    var app=new Application();var f=new Flight(qa,args.Length==1&&(args[0]=="--analogue"||args[0]=="--digital"||args[0]=="--steam")?args[0]:null);
    Fixer.Stage="menu";
    if(qa)f.Test(dest,args[0]=="--verify");
    else app.Run(f.win);
   }
   if(nextSteam!=null)using(var p=Process.Start(nextSteam)){}
   return 0;
  }catch(Exception e){
   if(qa)File.WriteAllText(Path.Combine(dest,"error.txt"),e.ToString());
   else Fixer.Warn("Launcher",e);
   return 2;
  }
 }
}
