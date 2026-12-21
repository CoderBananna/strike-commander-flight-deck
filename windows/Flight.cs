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

partial class Flight{
 Window win;
 TextBox path;
 Button launch;
 RadioButton cd,floppy;
 DispatcherTimer delay=new DispatcherTimer();
 bool test,working;
 int serial;
 string[] docs=new string[4];
 string extras;
 string trusted="";
 string steam="";
 T Get<T>(string name)where T:class{return win.FindName(name) as T;}
 bool Hard{get{return floppy.IsChecked==true;}}
 string Folder{get{return Environment.ExpandEnvironmentVariables(path.Text.Trim().Trim('"'));}}
 static Brush Tint(string hex){return (Brush)new BrushConverter().ConvertFromString(hex);}
 void Status(string msg,bool good){
  var c=Tint(good?"#83D9BD":"#F6BD79");
  var s=Get<TextBlock>("Status");s.Text=msg;s.ToolTip=msg;s.Foreground=c;Get<System.Windows.Shapes.Ellipse>("Lamp").Fill=c;
 }
 void Describe(){
  Get<TextBlock>("Details").Text=Hard?"Restores Prideaux’s flares and chaff in the final duel. Expect a tougher fight against the YF-23.":"Keeps Prideaux’s original CD loadout in the final duel. All other flight and damage fixes stay active.";
 }
 void Error(Exception e){Status(e.Message,false);if(!test)MessageBox.Show(win,e.Message,"Flight Deck",MessageBoxButton.OK,MessageBoxImage.Warning);}
 void Open(string x){
  try{if(!File.Exists(x)&&!Directory.Exists(x))throw new IOException("This item is no longer available. Check the game folder.");
    if(File.Exists(x)&&Path.GetExtension(x).ToLowerInvariant()!=".pdf")throw new IOException("Only PDF documents can be opened here.");
    Process.Start(new ProcessStartInfo(x){UseShellExecute=true});
  }catch(Exception e){Error(e);}
 }
 void Library(string p){
  docs=Engine.Books(p);
  var names=new[]{"Pilot’s manual","Reference card","Tactical Operations","Playtesters’ guide"};
  for(int i=0;i<4;i++){
   var b=Get<Button>("Book"+i);bool ok=docs[i]!=null;
   DockPanel d=new DockPanel();
   var icon=new System.Windows.Shapes.Path {Data=Geometry.Parse(i==1?"M0,2 L20,2 20,17 0,17Z M4,7 L16,7 M4,11 L9,11 M12,11 L16,11":"M2,0 H13 L18,5 V21 H2 Z M13,0 V6 H18 M6,10 H14 M6,14 H13"),Stroke=Tint("#EDB870"),StrokeThickness=1.4,VerticalAlignment=VerticalAlignment.Center,Width=22,Margin=new Thickness(0,0,12,0)};
   DockPanel.SetDock(icon,Dock.Left);d.Children.Add(icon);
   var label=new TextBlock{Text=ok?"PDF   ↗":"Missing",FontFamily=new FontFamily("Segoe UI"),Foreground=Tint("#95ADBF"),FontSize=12,VerticalAlignment=VerticalAlignment.Center};
   DockPanel.SetDock(label,Dock.Right);d.Children.Add(label);
   d.Children.Add(new TextBlock{Text=names[i],VerticalAlignment=VerticalAlignment.Center,FontSize=15});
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
  if(err==null){trusted=p;launch.IsEnabled=true;Status(String.Equals(p,steam,StringComparison.OrdinalIgnoreCase)?"Steam installation verified":"Compatible CD installation verified",true);
   try{Engine.Save(p,Hard);}catch(Exception e){Status(e.Message,false);}
  }else Status(err,false);
 }
 void Change(){
  ++serial;delay.Stop();launch.IsEnabled=false;trusted="";
  foreach(var label in new[]{"Book0","Book1","Book2","Book3","Extras"})Get<Button>(label).IsEnabled=false;
  Status("Checking folder…",true);delay.Start();
 }
 void Find(){
  steam=Engine.FindSteam().FirstOrDefault()??"";
  if(steam!=""){path.Text=steam;Check();}
  else Status("Steam copy not found. Use Browse to select the installation folder.",false);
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
 async void ProbeStick(){
  if(test||!IsAnalog)return;
  int which=++stickProbe;
  var line=Get<TextBlock>("PlayInfo");
  try{
   string dev=await Task.Run(()=>Analogue.Probe());
   if(!IsAnalog||which!=stickProbe)return;
   stick=dev=="none"?"No stick   •   Check Steam Input":
     dev==""?"Analogue flight  •  Connect your controller":"Stick ready   •   Shared pilot";
   line.ToolTip=dev=="none"?"Check that Steam Input is enabled for the Analogue shortcut.":dev;
   if(dev=="none")line.Foreground=Tint("#F6BD79");
   else if(dev!="")line.Foreground=Tint("#83D9BD");
  }catch(Exception e){stick="Analogue flight  •  Check controller before launch";line.ToolTip=e.Message;}
  if(!working)line.Text=stick;
 }
 void Lock(bool value){
  working=value;
  Get<CheckBox>("Steady").IsEnabled=!value;
  foreach(var ctrl in new Control[]{Get<RadioButton>("Digital"),Get<RadioButton>("Analog"),Get<Button>("Integration"),Get<Button>("Practice"),path,launch,floppy,cd,Get<Button>("Browse"),Get<Button>("Detect")})ctrl.IsEnabled=!value;
  Get<TextBlock>("PlayInfo").Text=value?"Preparing your local profile…":stick;
 }
 void Guides(bool print){
  try{Practice.Cards(print,IsAnalog);}catch(Exception e){Error(e);}
 }
 void HideMenu(){Get<Grid>("Panel12").Visibility=Visibility.Collapsed;Get<CheckBox>("TrialAI").IsChecked=false;Get<Button>("Practice").Focus();}
 void Fly12(string code){
  bool ai=Get<CheckBox>("TrialAI").IsChecked==true;
  HideMenu();Play(code,ai);
 }
 async void Play(string mission=null,bool ai=false){
  if(working||trusted==""||Folder!=trusted)return;
  string p=trusted;bool mode=Hard,analog=IsAnalog;Lock(true);
  try{
   Engine.Save(p,mode);SaveControls();
   string app=await Task.Run(()=>Engine.Prepare(p,mode));
   if(mission!=null||ai)await Task.Run(()=>Practice.Configure(mission,ai,analog));
   Library(p);
   Get<TextBlock>("PlayInfo").Text="Game running  •  return here when you finish flying.";
   var si=new ProcessStartInfo(app,(mission!=null||ai)?@"-conf ..\dosboxSC.conf -conf ..\FD12.conf -noconsole":!analog?@"-conf ..\dosboxSC.conf -conf ..\Flight.conf -noconsole":@"-conf ..\dosboxSC.conf -conf ..\FlightAnalog.conf -noconsole"){WorkingDirectory=Path.GetDirectoryName(app),UseShellExecute=false};
   Analogue.Steady=Get<CheckBox>("Steady").IsChecked==true;
   if(analog)Analogue.Begin();
   try{if(mission!=null)Practice.Controls();using(var proc=Process.Start(si)){
    win.WindowState=WindowState.Minimized;
    await Task.Run(()=>proc.WaitForExit());
    win.WindowState=WindowState.Normal;win.Activate();
   }}finally{if(analog)Analogue.Restore();}
   Status("Profile verified. Your progress is stored locally.",true);
  }catch(Exception e){Error(e);}
  finally{Lock(false);}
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
  InitPanel();InitModes(preset);
  var settings=Engine.Settings();
  steam=Engine.FindSteam().FirstOrDefault()??"";
  path.Text=Directory.Exists(settings[0])?settings[0]:steam;
  if(settings[1]=="Floppy")floppy.IsChecked=true;
  Describe();
  cd.Checked+=(o,e)=>PickMode();floppy.Checked+=(o,e)=>PickMode();
  Get<Button>("Browse").Click+=(o,e)=>Pick();Get<Button>("Detect").Click+=(o,e)=>Find();
  Get<Button>("Extras").Click+=(o,e)=>Open(extras);
  Get<Button>("Saves").Click+=(o,e)=>Open(Engine.Profile);
  for(int j=0;j<4;j++){int k=j;Get<Button>("Book"+j).Click+=(o,e)=>Open(docs[k]);}
  launch.Click+=(o,e)=>Play();
  Get<Button>("Practice").Click+=(o,e)=>{
   if(working||trusted==""||trusted!=Folder){Status("Select a verified game folder first.",false);return;}
   Get<Grid>("Panel12").Visibility=Visibility.Visible;Get<Button>("Fly0").Focus();
  };
  Get<Button>("Manual").Click+=(o,e)=>{try{Practice.Manual(true);}catch(Exception ex){Error(ex);}};
  Get<Button>("Controls").Click+=(o,e)=>Guides(false);
  Get<Button>("PrintCards").Click+=(o,e)=>Guides(true);
  Get<Button>("Back12").Click+=(o,e)=>HideMenu();
  Get<Button>("TrialCampaign").Click+=(o,e)=>Fly12(null);
  for(int j=0;j<6;j++){int k=j;Get<Button>("Fly"+j).Click+=(o,e)=>Fly12(Practice.Codes[k]);}
  win.PreviewKeyDown+=(o,e)=>{if(e.Key==System.Windows.Input.Key.Escape && Get<Grid>("Panel12").IsVisible){HideMenu();e.Handled=true;}};
  delay.Interval=TimeSpan.FromMilliseconds(450);delay.Tick+=(o,e)=>Check();
  path.TextChanged+=(o,e)=>Change();path.KeyDown+=(o,e)=>{if(e.Key==System.Windows.Input.Key.Enter)Check();};
  win.Closing+=(o,e)=>{if(working){e.Cancel=true;Status("Please finish the active game before closing Flight Deck.",false);}};
  var bounds=SystemParameters.WorkArea;
  win.MinWidth=Math.Min(win.MinWidth,bounds.Width);win.MinHeight=Math.Min(win.MinHeight,bounds.Height);
  win.Width=Math.Min(win.Width,bounds.Width);win.Height=Math.Min(win.Height,bounds.Height);
  // Start asynchronous probes only once the WPF dispatcher is running.
  if(!test)win.Loaded+=(o,e)=>{Check();ControlsChanged();};
 }
 void Render(string filename){
  var pane=(FrameworkElement)((Viewbox)win.Content).Child;
  pane.Measure(new Size(1040,772));pane.Arrange(new Rect(0,0,1040,772));pane.UpdateLayout();
  var image=new RenderTargetBitmap(1040,772,96,96,PixelFormats.Pbgra32);image.Render(pane);
  var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(image));using(var s=File.Create(filename))enc.Save(s);
 }
 void Test(string folder,bool prepare){
  if(!Directory.Exists(steam))throw new Exception("Steam not found");
  var log=new List<string>();
  string er=Engine.Check(steam);if(er!=null)throw new Exception(er);
  log.Add(steam);Library(steam);log.AddRange(docs);
  if(docs.Any(x=>x==null))throw new Exception("Missing installed book");
  if(Engine.Check(folder)==null)throw new Exception("Unsupported folder accepted");
  foreach(bool hard in new[]{false,true,false}){
   if(hard)floppy.IsChecked=true;else cd.IsChecked=true;
   if(Hard!=hard)throw new Exception("Switch failed");
   Engine.Save(steam,hard);
   if((Engine.Settings()[1]=="Floppy")!=hard)throw new Exception("Choice not saved");
   if(prepare){
    Engine.Prepare(steam,hard);
    foreach(bool analog in new[]{false,true}){
    string cfg=File.ReadAllText(Path.Combine(Engine.Profile,analog?"FlightAnalog.conf":"Flight.conf"));
    if(!cfg.Contains(hard?"FLOPPY.ISO":"CD.ISO")||cfg.Contains("joysticktype=2axis")!=analog)throw new Exception("Incorrect mount or mode");
    log.Add(cfg);
    Get<RadioButton>(analog?"Digital":"Analog").IsChecked=true;Get<RadioButton>(analog?"Analog":"Digital").IsChecked=true;
    if(IsAnalog!=analog||File.ReadAllLines(preferences)[0]!=(analog?"analogue":"digital"))throw new Exception("Mode persistence failed");
    foreach(bool trial in new[]{true,false}){
     foreach(string code in Practice.Codes){
      string practice=Practice.Configure(code,trial,analog);
      if(File.ReadAllText(practice).Contains("joysticktype=2axis")!=analog)throw new Exception("Wrong flight mode");
      string dir=Path.Combine(Engine.Profile,"DRILL12");
      if(!File.ReadAllText(practice).Contains("cd DRILL12") || !System.Text.Encoding.ASCII.GetString(File.ReadAllBytes(Path.Combine(dir,"OP2MISN.IFF"))).Contains("MISN-"+code))throw new Exception("Bad route "+code);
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
  Render(Path.Combine(folder,"Analogue.png"));
  ShowSteam();Render(Path.Combine(folder,"Steam.png"));HideSteam();
  Get<Grid>("Panel12").Visibility=Visibility.Visible;
  Render(Path.Combine(folder,"Practice.png"));
  Practice.Manual(false);
  File.WriteAllLines(Path.Combine(folder,"verified.txt"),log);
 }
 [STAThread] public static int Main(string[] args){
  bool qa=args.Length==2 && (args[0]=="--verify"||args[0]=="--render");
  string dest=qa?Path.GetFullPath(args[1]):"";
  try{
   if(qa){Directory.CreateDirectory(dest);Engine.Root=dest;}
   bool granted;
   using(var guard=new Mutex(true,qa?"Local\\SCFlightTest"+Guid.NewGuid().ToString("N"):"Local\\SCFlightDeck_v1",out granted)){
    if(!granted){MessageBox.Show("Flight Deck is already open. Use its flight controls selector to change modes.","Strike Commander");return 1;}
    if(!qa)Analogue.Restore();
    var app=new Application();var f=new Flight(qa,args.Length==1&&(args[0]=="--analogue"||args[0]=="--digital")?args[0]:null);
    if(qa)f.Test(dest,args[0]=="--verify");
    else app.Run(f.win);
    return 0;
   }
  }catch(Exception e){
   if(qa)File.WriteAllText(Path.Combine(dest,"error.txt"),e.ToString());
   else MessageBox.Show(e.Message,"Flight Deck");
   return 2;
  }
 }
}
