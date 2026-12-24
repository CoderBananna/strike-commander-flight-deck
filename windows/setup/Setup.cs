using System;
using System.IO;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Threading;

[assembly:System.Runtime.Versioning.TargetFramework(".NETFramework,Version=v4.8")]
internal class Setup {
 readonly Window window;
 readonly Button next,cancel;
 readonly CheckBox option,exports,steam;
 string steamUri,steamNote="";
 bool steamAdded;
 string mediaResult="";
 readonly DispatcherTimer timer=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(120)};
 int tick,percent;
 bool working,done;
 T Find<T>(string name)where T:class{return (T)window.FindName(name);}
 void Text(string name,string text){Find<TextBlock>(name).Text=text;}
 void Meter(){
  int fill=percent*36/100;
  Text("Meter","  "+(done?'*':"|/-\\"[tick++%4])+" ["+new string('#',fill)+new string('.',36-fill)+"] "+percent.ToString().PadLeft(3)+"%");
 }
 internal Setup(){
  using(var xml=Kit.Resource("ui"))window=(Window)XamlReader.Load(xml);
  double scale=Math.Min(1,Math.Min((SystemParameters.WorkArea.Width-35)/1000,(SystemParameters.WorkArea.Height-60)/566));
  window.Width=1000*scale;window.Height=516*scale+SystemParameters.CaptionHeight+21;
  Text("Jet",Kit.Read("jet"));
  var logo=Find<TextBlock>("Logo");
  var lines=Kit.Read("logo").Split('\n');
  for(int i=0;i<lines.Length;i++)logo.Inlines.Add(new Run(lines[i]+(i==lines.Length-1?"":"\n")){Foreground=i<6?new SolidColorBrush(Color.FromRgb(255,199,86)):Brushes.White});
  Text("Edition","v"+Kit.DisplayVersion);
  Text("Step","FLIGHT DECK   /   SETUP");
  Find<Button>("Report").Click+=(o,e)=>Fixer.View("Setup",true);
  bool upgrade=Kit.Managed(Kit.Root);
  Text("Title",upgrade?"Update Flight Deck":"Install Flight Deck");
  Text("Lead","You’ll need your own copy of Strike Commander. We’ll add Flight Deck to your Start menu.");
  Text("PathLabel","INSTALL FOLDER   /   THIS ACCOUNT");
  Text("Folder",Kit.Root);
  Find<TextBlock>("Folder").ToolTip=Kit.Root;
  Text("Note",upgrade?"Setup backs up the previous folder. Your saves stay put.":"Setup asks before restarting Steam. Your game and saves stay put.");
  Text("Phase","[ READY ]  "+Kit.Inventory().Count+" files ready to install");
  Text("Current","Offline setup unless you choose exports. No admin rights needed.");
  next=Find<Button>("Next");cancel=Find<Button>("Cancel");option=Find<CheckBox>("Option");
  steam=Find<CheckBox>("Steam");
  exports=Find<CheckBox>("Exports");
  bool ready=ExportTools.Find(Kit.Root).Ready;
  exports.IsEnabled=!ready&&Environment.Is64BitOperatingSystem;
  exports.IsChecked=ready;
  Text("MediaNote",ready?"FFmpeg is ready. No download needed.":exports.IsEnabled?
    "Optional 120 MB FFmpeg download for Asset Studio. You can add it later.":"The optional download needs 64-bit Windows.");
  next.Content=upgrade?"_Update":"_Install";
  next.Click+=Clicked;
  cancel.Click+=(o,e)=>window.Close();
  window.Closing+=(o,e)=>e.Cancel=working;
  window.Closed+=(o,e)=>timer.Stop();
  timer.Tick+=(o,e)=>Meter();
  Meter();timer.Start();
 }
 async void Clicked(object sender,RoutedEventArgs e){
  if(done){
   try{
    if(option.IsChecked==true){
     if(steamUri!=null)Process.Start(new ProcessStartInfo(steamUri){UseShellExecute=true});
     else Process.Start(new ProcessStartInfo(Path.Combine(Kit.Root,Kit.Exe)){WorkingDirectory=Kit.Root});
    }
    window.Close();
   }catch(Exception ex){Fixer.Warn("Setup",ex);}
   return;
  }
  bool addSteam=steam.IsChecked==true;
  steam.Visibility=Visibility.Collapsed;
  bool desktop=option.IsChecked==true;
  bool getTools=exports.IsEnabled&&exports.IsChecked==true;
  exports.Visibility=Visibility.Collapsed;
  Text("MediaNote","");
  Fixer.Stage="copy";
  Fixer.Settings="Desktop "+desktop+" Steam option "+addSteam+" exports "+getTools;
  working=true;
  next.IsEnabled=cancel.IsEnabled=false;
  option.Visibility=Visibility.Collapsed;
  Text("Title","Installing Flight Deck");
  Text("Step","02   /   COPYING FILES");
  Text("Phase","[ BUSY ]  Extracting and checking files");
  Text("Note","Please keep this window open while setup checks the files.");
  try{
   string backup=await Task.Run(()=>Kit.Install(Kit.Root,desktop,(n,file)=>window.Dispatcher.Invoke(new Action(()=>{
    percent=n;Text("Current",file);Meter();
   })),Kit.Register));
   if(getTools){
    Fixer.Stage="FFmpeg";
    Text("Phase","[ MEDIA ]  Checking FFmpeg");
    Text("Step","03   /   OPTIONAL DOWNLOAD");
    Text("Note","If the download fails, you can try again in Asset Studio.");
    try{
     await Task.Run(()=>ExportTools.Install(Kit.Root,n=>window.Dispatcher.Invoke(new Action(()=>{
      Text("Current",n==100?"Verifying FFmpeg and checking encoders":"Downloading FFmpeg   "+n+"%");
     }))));
     mediaResult="MP3 and MP4 exports are ready.";
    }catch(Exception fault){
     Fixer.Record("Setup",fault);
     mediaResult="FFmpeg couldn’t be installed. Try Enable media exports in Asset Studio later.";
    }
   }
   if(addSteam){
    Fixer.Stage="Steam";
    Text("Phase","[ STEAM ]  Connecting your library");
    Text("Step","STEAM   /   CONTROLLER SETUP");
    Text("Current","Files installed. Setting up your Steam shortcut.");
    Text("Lead","Flight Deck is installed. Open it from your Steam library to use the controller layouts.");
    Text("Note","If Steam is running, choose whether to restart it or skip this step.");
    try{
     string uri=null;
     int code=await Task.Run(()=>Kit.SteamStep(false,out uri));
     if(code!=0&&code!=6){Fixer.Stage="Steam exit "+code;Fixer.Record("Setup",null);}
     SteamResult(code,uri);
    }catch(Exception fault){Fixer.Record("Setup",fault);steamNote="Open Steam setup in Flight Deck to add your shortcut later.";}
   }
   Fixer.Stage="done";
   Complete(backup);
  }catch(Exception ex){
   Fixer.Stage+=" "+percent+"%";Fixer.Record("Setup",ex);
   Text("Phase","[ STOP ]  Setup could not finish");
   Text("Title","Check your installation");
   Text("Lead","Choose Report & QR for the error details. You can retry or cancel.");
   Text("Note",ex.Message.Length>145?ex.Message.Substring(0,142)+"…":ex.Message);
   Text("Current","Your game files and pilot saves were left alone.");
   steam.Visibility=Visibility.Visible;
   exports.Visibility=Visibility.Visible;
   Text("MediaNote",exports.IsEnabled?"Optional 120 MB download.":"No download needed.");
   next.Content="_Retry";option.Visibility=Visibility.Visible;
  }finally{working=false;next.IsEnabled=cancel.IsEnabled=true;}
 }
 internal void SteamResult(int code,string uri){
  steamAdded=code==0;
  steamUri=steamAdded?uri:null;
  steamNote=steamAdded?"For controller layouts, open Strike Commander - Flight Deck in your Steam library.":
   code==3?"Steam wasn’t found. Sign in once, then use Steam setup in Flight Deck.":
   code==4?"Several accounts found. Pick yours in Flight Deck’s Steam setup.":
   code==5?"Steam is busy. Finish your game, then use Steam setup in Flight Deck.":
   code==6?"Steam setup skipped. You can add the shortcut later in Flight Deck.":
   "Check your shortcut and controller layout in Flight Deck’s Steam setup.";
 }
 internal void Complete(string backup){
  steam.Visibility=Visibility.Collapsed;
  done=true;percent=100;timer.Stop();Meter();
  Text("Phase","[  OK  ]  All package files verified");
  Text("Current","Flight Deck "+Kit.DisplayVersion+" is ready.");
  exports.Visibility=Visibility.Collapsed;
  Text("MediaNote",mediaResult);
  Text("Title","Ready to fly");
  Text("Step","DONE   /   INSTALLED");
  Text("Lead","Run Strike Commander once if you’ve just installed the game. Then open Flight Deck and check your game folder in Settings.");
  Text("PathLabel","START MENU");
  Text("Folder",Kit.Name);Find<TextBlock>("Folder").ToolTip=Kit.Name;
  option.Visibility=Visibility.Visible;
  option.Content=steamUri!=null?"Open Flight Deck through Steam":steamAdded?"Open Flight Deck without Steam":"Open Flight Deck now";
  option.IsChecked=steamUri!=null||!steamAdded;
  Text("Note",backup==null?"For Steam Input, close Steam and choose Steam setup in Flight Deck.":"Your previous folder is backed up beside the new installation. Refresh Steam setup if your shortcut points elsewhere.");
  if(steamNote!="")Text("Note",steamNote);
  cancel.Visibility=Visibility.Collapsed;next.Content="_Finish";
 }
 internal Window View {get{return window;}}
 [STAThread] static void Main(){
  var app=new Application();
  try{app.Run(new Setup().View);}
  catch(Exception ex){Fixer.Warn("Setup",ex);}
 }
}
