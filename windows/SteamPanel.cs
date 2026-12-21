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
 bool Steady{get{return Get<CheckBox>("Steady").IsChecked==true;}}
 bool busySteam;
 string[] accounts;
 string cliMode;
 string client;
 string preferences {get{return Path.Combine(Engine.Root,"flight-controls.txt");}}
 string Executable {get{return Assembly.GetExecutingAssembly().Location;}}
 void ControlsChanged(){
  ++stickProbe;
  var info=Get<TextBlock>("PlayInfo");
  Get<CheckBox>("Steady").Visibility=IsAnalog?Visibility.Visible:Visibility.Collapsed;
  bool mismatch=!String.IsNullOrEmpty(cliMode)&&IsAnalog!=(cliMode=="--analogue");
  info.Foreground=Tint(mismatch?"#FFCA82":"#A6C5D6");
  stick=mismatch?"Switch Steam Input to SC Flight "+(IsAnalog?"Analogue":"1.0")+" too.":
    IsAnalog?"Proportional stick   •   Shared pilot":"Keyboard or digital Steam Input   •   Shared pilot";
  info.Text=stick;info.ToolTip=stick;
  if(IsAnalog&&!mismatch&&win.IsLoaded)ProbeStick();
 }
 void SaveControls(){
  Directory.CreateDirectory(Engine.Root);
  File.WriteAllLines(preferences,new[]{IsAnalog?"analogue":"digital",Steady?"steady":"full"});
 }
 void InitModes(string preset){
  cliMode=preset;
  string[] saved=File.Exists(preferences)?File.ReadAllLines(preferences):new string[0];
  Get<CheckBox>("Steady").IsChecked=saved.Length<2||saved[1]!="full";
  if(preset=="--analogue"||preset==null&&saved.Length>0&&saved[0]=="analogue")Get<RadioButton>("Analog").IsChecked=true;
  RoutedEventHandler update=(o,e)=>{ControlsChanged();try{SaveControls();}catch(Exception x){Error(x);}};
  Get<RadioButton>("Analog").Checked+=update;Get<RadioButton>("Digital").Checked+=update;
  Get<CheckBox>("Steady").Click+=update;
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
  Get<TextBlock>("AccountStatus").Text=old?"Integrated   •   Changes can be removed":selected?"Ready to add or update Flight Deck":accounts!=null&&accounts.Length>0?"Select your Steam account":"No local Steam account found";
  Get<TextBlock>("PresetHelp").Text=Get<CheckBox>("Both").IsChecked==true?
    "Two Steam entries open the same app with the matching control mode and Steam Input layout.":"Add the "+(IsAnalog?"Analogue":"Digital")+" shortcut. Existing Flight Deck entries are kept. Change the Steam layout too if you switch modes.";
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
   var select=Get<ComboBox>("Account");select.ItemsSource=test?new[]{"Steam account   •   Preview"}:
     accounts.Select(id=>"Steam account   •   "+id).ToArray();
   select.SelectedIndex=test||accounts.Length==1?0:Array.IndexOf(accounts,SteamIntegration.PreferredUser(client));
   Get<Grid>("SteamPane").Visibility=Visibility.Visible;
   Get<Grid>("SteamPane").Focus();RefreshAccount();
   Note(accounts.Length==0?"Sign in to Steam once, then reopen this panel.":!test&&SteamIntegration.Running()?
     "Steam is running. Exit Steam completely before applying changes. If you opened Flight Deck through Steam, run the EXE directly instead.":
     "Apply with Steam closed. Keep this launcher in its current folder. Start Steam again when setup finishes.");
   try{
    var hero=SteamArt.Cached(client,2);var logo=SteamArt.Cached(client,3);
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
  if(SteamIntegration.Running()){Note("Exit Steam before applying changes. Wait until Steam closes completely, then try again.");return;}
  if(remove&&MessageBox.Show(win,"Remove managed shortcuts, layouts and artwork for this account? Previously upgraded shortcuts will be restored. Saves stay in place.","Remove integration",MessageBoxButton.YesNo,MessageBoxImage.Question)!=MessageBoxResult.Yes)return;
  try{
   var integration=new SteamIntegration(client,accounts[i],Executable);
   var box=Get<PasswordBox>("ArtKey");string key=box.Password.Trim();box.Clear();
   bool both=Get<CheckBox>("Both").IsChecked==true,analog=IsAnalog;
   busySteam=true;Get<Grid>("SteamPane").IsEnabled=false;
   Note(remove?"Restoring your previous Steam settings…":key==""?"Preparing local artwork and controller layouts…":"Checking SteamGridDB for Strike Commander artwork…");
   string message=await Task.Run(()=>integration.Apply(remove,remove?null:SteamArt.Prepare(client,key),both,analog));
   Note(message,true);
  }catch(Exception e){Note(e.Message);}
  finally{busySteam=false;Get<Grid>("SteamPane").IsEnabled=true;RefreshAccount();}
 }
 void OpenWeb(string url){
  try{Process.Start(new ProcessStartInfo(url){UseShellExecute=true});}catch(Exception ex){Error(ex);}
 }
 void InitPanel(){
  Get<Button>("Integration").Click+=(o,e)=>ShowSteam();
  Get<Button>("SteamBack").Click+=(o,e)=>HideSteam();
  Get<Button>("SteamGrid").Click+=(o,e)=>OpenWeb(SteamArt.Page);
  Get<Button>("GetKey").Click+=(o,e)=>OpenWeb(SteamArt.Keys);
  Get<Button>("AddSteam").Click+=(o,e)=>SteamChange(false);
  Get<Button>("RemoveSteam").Click+=(o,e)=>SteamChange(true);
  Get<ComboBox>("Account").SelectionChanged+=(o,e)=>RefreshAccount();
  Get<CheckBox>("Both").Click+=(o,e)=>RefreshAccount();
  win.PreviewKeyDown+=(o,e)=>{if(e.Key==System.Windows.Input.Key.Escape&&Get<Grid>("SteamPane").IsVisible){HideSteam();e.Handled=true;}};
  win.Closing+=(o,e)=>{if(busySteam)e.Cancel=true;};
 }
}
