using System;
using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media.Imaging;
using System.Threading.Tasks;
using System.Diagnostics;
using System.Reflection;
using System.Linq;

partial class Flight {
 bool IsAnalog{get{return Get<RadioButton>("Analog").IsChecked==true;}}
 bool UseExtreme{get{return Get<CheckBox>("ExtremeAuto").IsChecked==true;}}
 bool Assist{get{return Get<CheckBox>("Assist").IsChecked==true;}}
 bool SteamGL{get{return Get<CheckBox>("OpenGL").IsChecked==true;}}
 bool MatchInput{get{return Get<CheckBox>("MatchInput").IsChecked==true;}}
 bool busySteam;
 string[] accounts;
 string cliMode;
 string client;
 string preferences {get{return Path.Combine(Engine.Root,"flight-controls.txt");}}
 string Executable {get{return Assembly.GetExecutingAssembly().Location;}}
 void ControlsChanged(){
  Get<TextBlock>("PadSummary").Text=IsAnalog?"Joystick   /   Proportional":"Keyboard   /   Digital";
  bool logitech=NativeProfile>0;
  if(logitech)Get<TextBlock>("PadSummary").Text=FlightPort.Profiles[profile];
  Get<TextBlock>("DiagramHint").Text=logitech?"Move the stick to steer. Pick a diagram to see the buttons and views.":"Choose any diagram, even with the controller unplugged.";
  ++stickProbe;
  Get<CheckBox>("Assist").Visibility=IsAnalog?Visibility.Visible:Visibility.Collapsed;
  var info=Get<TextBlock>("PlayInfo");
  bool mismatch=(cliMode=="--analogue"||cliMode=="--digital")&&IsAnalog!=(cliMode=="--analogue");
  info.Foreground=Tint(mismatch?"#FFCA82":"#A6C5D6");
  stick=mismatch?(MatchInput?"Refresh Steam setup":"Check custom layout"):
    IsAnalog?"Proportional stick":"Arrow-key steering   â€¢   Shared pilot";
  info.Text=stick;info.ToolTip=stick;
  if(IsAnalog&&!mismatch&&win.IsLoaded){lastPort=CurrentPort();ProbeStick();}
 }
 void SaveControls(Stick candidate=null){
  var selected=candidate??stickSettings;
  Directory.CreateDirectory(Engine.Root);
  SaveDevice(selected);
  File.WriteAllLines(preferences,new[]{IsAnalog?"analogue":"digital",selected.halfPercent>0?"steady":"full",MatchInput?"match":"manual",selected.Save(),SteamGL?"opengl":"original",Assist?"assist":"raw",UseExtreme?"extreme":"standard"});
 }
 void InitModes(string preset){
  cliMode=preset;
  string[] saved=File.Exists(preferences)?File.ReadAllLines(preferences):new string[0];
  stickSettings=Stick.Read(saved);
  Get<CheckBox>("ExtremeAuto").IsChecked=saved.Length<7||saved[6]!="standard";
  InitDevices();
  if(!test&&UseExtreme&&active!=null&&profile>0&&preset!="--digital"&&(saved.Length<7||saved[0]!="digital"))Get<RadioButton>("Analog").IsChecked=true;
  Get<CheckBox>("Assist").IsEnabled=Steering.Available;
  Get<CheckBox>("Assist").IsChecked=Steering.Available&&(saved.Length<6||saved[5]!="raw");
  if(!Steering.Available)Get<CheckBox>("Assist").ToolTip="Extract the full Windows package to enable steering assist.";
  Get<CheckBox>("OpenGL").IsChecked=saved.Length<5||saved[4]!="original";
  Get<CheckBox>("OpenGL").Click+=(o,e)=>{
   try{SaveControls();Note(SteamGL?"OpenGL enabled for the next Steam launch. No Steam restart needed.":"Original DOSBox output restored for the next launch.",true);}
   catch(Exception ex){Note(ex.Message);}
  };
  Get<CheckBox>("MatchInput").IsChecked=saved.Length<3||saved[2]!="manual";
  if(preset=="--analogue"||(preset==null||preset=="--steam")&&saved.Length>0&&saved[0]=="analogue")Get<RadioButton>("Analog").IsChecked=true;
  RoutedEventHandler update=(o,e)=>{if(changingPorts)return;ControlsChanged();try{SaveControls();}catch(Exception x){Error(x);}};
  Get<RadioButton>("Analog").Checked+=update;Get<RadioButton>("Digital").Checked+=update;
  Get<CheckBox>("MatchInput").Click+=update;
  Get<CheckBox>("ExtremeAuto").Click+=(o,e)=>{if(UseExtreme)Get<RadioButton>("Analog").IsChecked=true;update(o,e);};
  Get<CheckBox>("Assist").Click+=(o,e)=>{try{SaveControls();}catch(Exception x){Error(x);}};
  ControlsChanged();
 }
 void Note(string s,bool good=false){
  var t=Get<TextBlock>("SteamStatus");t.Text=s;t.ToolTip=s;t.Foreground=Tint(good?"#87E1C0":"#FFCA82");
 }
 void RefreshAccount(){
  if(busySteam)return;
  int i=Get<ComboBox>("Account").SelectedIndex;
  bool selected=i>=0&&accounts!=null&&i<accounts.Length;
  bool old=selected&&new SteamIntegration(client,accounts[i],Executable).Installed;
  Get<Button>("AddSteam").IsEnabled=selected;
  Get<Button>("AddSteam").Content=old?"Refresh integration":"Apply integration";
  Get<Button>("RemoveSteam").IsEnabled=old;
  Get<Button>("RepairInput").IsEnabled=old;
  Get<Button>("RepairInput").Content="Check / repair "+ControlMode;
  Get<TextBlock>("AccountStatus").Text=old?"Integrated   â€¢   Changes can be removed":selected?"Ready to add or update Flight Deck":accounts!=null&&accounts.Length>0?"Select your Steam account":"No local Steam account found";
  Get<TextBlock>("SteamEntryName").Text=SteamShortcuts.Legacy;
  Get<TextBlock>("PresetHelp").Text=Engine.Preview
   ?"Apply the "+ControlMode+" layout to the Roland Preview only. Your usual Flight Deck shortcut and pilot stay separate. Close Steam before changing layouts."
   :"Apply the "+ControlMode+" layout to one shortcut. This replaces older managed entries. To switch, choose a mode in Controls and refresh here with Steam closed. Personal layouts are kept.";
 }
 static BitmapImage ImageFromBytes(byte[] data){
  using(var stream=new MemoryStream(data)){
   var b=new BitmapImage();b.BeginInit();b.CacheOption=BitmapCacheOption.OnLoad;
   b.StreamSource=stream;b.EndInit();b.Freeze();return b;
  }
 }
 void ShowSteam(){
  if(working)return;
  try{
   client=SteamIntegration.Find();accounts=SteamIntegration.Users(client);
   var select=Get<ComboBox>("Account");select.ItemsSource=test?new[]{"Steam account   â€¢   Preview"}:
     accounts.Select(id=>"Steam account   â€¢   "+id).ToArray();
   select.SelectedIndex=test||accounts.Length==1?0:Array.IndexOf(accounts,SteamIntegration.PreferredUser(client));
   Get<Grid>("SteamPane").Visibility=Visibility.Visible;
   Get<Grid>("SteamPane").Focus();RefreshAccount();
   Note(accounts.Length==0?"Sign in to Steam once, then reopen this panel.":!test&&SteamIntegration.Running()?
     "Quit Steam completely before applying changes. If that closes Flight Deck too, open Flight Deck.exe directly.":
     "Leave Flight Deck in this folder. Quit Steam before applying changes, then restart it when setup finishes.");
   try{
    var hero=SteamArt.Bundled(2)??SteamArt.Cached(client,2);var logo=SteamArt.Bundled(3)??SteamArt.Cached(client,3);
    if(hero!=null)Get<Image>("SteamHero").Source=ImageFromBytes(hero.data);
    Get<Image>("SteamLogo").Source=logo==null?Get<Image>("Art").Source:ImageFromBytes(logo.data);
   }catch(Exception){}
   Get<Button>("SteamBack").Focus();
  }catch(Exception e){Error(e);}
 }
 void HideSteam(){
  if(busySteam)return;
  Get<PasswordBox>("ArtKey").Clear();
  Get<Grid>("SteamPane").Visibility=Visibility.Collapsed;Get<Button>("Integration").Focus();
 }
 async void SteamChange(bool remove){
  if(test||busySteam)return;
  var i=Get<ComboBox>("Account").SelectedIndex;
  if(i<0||i>=accounts.Length)return;
  if(SteamIntegration.Running()){Note("Quit Steam and give it a moment to close before you try again.");return;}
  if(remove&&MessageBox.Show(win,"Remove the managed shortcut, layouts and artwork for this account? Previously upgraded shortcuts will be restored. Saves stay in place.","Remove integration",MessageBoxButton.YesNo,MessageBoxImage.Question)!=MessageBoxResult.Yes)return;
  try{
   var integration=new SteamIntegration(client,accounts[i],Executable);
   var box=Get<PasswordBox>("ArtKey");string key=box.Password.Trim();box.Clear();
   bool analog=IsAnalog;
   busySteam=true;Get<Grid>("SteamPane").IsEnabled=false;
   Note(remove?"Restoring your previous Steam settingsâ€¦":key==""?"Preparing local artwork and controller layoutsâ€¦":"Checking SteamGridDB for Strike Commander artworkâ€¦");
   string message=await Task.Run(()=>integration.Apply(remove,remove?null:SteamArt.Prepare(client,key),analog));
   Note(message,true);
  }catch(Exception e){Fixer.Stage="Steam change";Note(e.Message);Error(e);Fixer.Stage="menu";}
  finally{busySteam=false;Get<Grid>("SteamPane").IsEnabled=true;RefreshAccount();}
 }
 void OpenWeb(string url){
  try{Process.Start(new ProcessStartInfo(url){UseShellExecute=true});}catch(Exception ex){Error(ex);}
 }
 // Called only by the per-user wizard. Steam owns shortcuts.vdf while
 // it's open. Ask before a normal shutdown, never kill or edit a live client.
 static int SetupShortcut(bool remove){
  string root=SteamIntegration.Find(),steam=Path.Combine(root,"steam.exe");
  var users=SteamIntegration.Users(root);
  if(!File.Exists(steam)||users.Length==0)return remove?0:3;
  string exe=Assembly.GetExecutingAssembly().Location;
  var targets=users.Select(u=>new SteamIntegration(root,u,exe)).ToArray();
  if(remove)targets=targets.Where(x=>x.OwnsLauncher()).ToArray();
  else if(users.Length>1){
   var selected=SteamIntegration.PreferredUser(root);
   targets=targets.Where(x=>x.User==selected).ToArray();
   if(targets.Length!=1)return 4;
  }
  if(targets.Length==0)return 0;
  bool restart=SteamIntegration.Running();
  if(restart){
   // A running Steam title may have unsaved progress. Don't send a shutdown
   // request while Steam reports a game, or to a different running client.
   var game=Microsoft.Win32.Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam","RunningAppID",0);
   if(Convert.ToInt64(game)!=0)return 5;
   foreach(var p in Process.GetProcessesByName("steam"))using(p){
    if(!String.Equals(p.MainModule.FileName,steam,StringComparison.OrdinalIgnoreCase))return 5;
   }
  }
  if(restart||users.Length>1||remove){
   string text=remove?"Remove this installation’s managed Steam shortcut and layouts?":
    "Add "+SteamShortcuts.Legacy+" and its controller layouts to Steam?";
   if(users.Length>1)text+="\nSteam account "+String.Join(", ",targets.Select(t=>t.User));
   if(restart)text+="\n\nSteam needs to close briefly. Finish any games first. Setup will reopen Steam afterwards.";
   text+=remove?"\n\nChoose No to cancel removal.":"\n\nChoose No to skip this step. You can add it later in Flight Deck.";
   if(MessageBox.Show(text,"Flight Deck  /  Steam",MessageBoxButton.YesNo,MessageBoxImage.Question)!=MessageBoxResult.Yes)return 6;
  }
  if(restart){
   using(var p=Process.Start(new ProcessStartInfo(steam,"-shutdown"){UseShellExecute=false,WorkingDirectory=root})){}
   for(int i=0;i<180&&SteamIntegration.Running();i++)System.Threading.Thread.Sleep(250);
   if(SteamIntegration.Running())return 5;
  }
  try{
   foreach(var target in targets){
    string uri=target.ConfigureSetup(remove,Path.Combine(Engine.Root,"flight-controls.txt"));
    if(uri==null)return 7;
    if(!remove)Console.WriteLine(uri);
   }
   return 0;
  }finally{
   if(restart&&!SteamIntegration.Running())
    using(var p=Process.Start(new ProcessStartInfo(steam){UseShellExecute=false,WorkingDirectory=root})){}
  }
 }
 void InitPanel(){
  Get<Button>("Integration").Click+=(o,e)=>ShowSteam();
  Get<Button>("SteamBack").Click+=(o,e)=>HideSteam();
  Get<Button>("SteamGrid").Click+=(o,e)=>OpenWeb(SteamArt.Page);
  Get<Button>("GetKey").Click+=(o,e)=>OpenWeb(SteamArt.Keys);
  Get<Button>("RepairInput").Click+=(o,e)=>CheckOrRepair();
  Get<Button>("AddSteam").Click+=(o,e)=>SteamChange(false);
  Get<Button>("RemoveSteam").Click+=(o,e)=>SteamChange(true);
  Get<ComboBox>("Account").SelectionChanged+=(o,e)=>RefreshAccount();

  win.Closing+=(o,e)=>{if(busySteam)e.Cancel=true;};
 }
}
