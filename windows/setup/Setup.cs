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

internal class Setup {
 readonly Window window;
 readonly Button next,cancel;
 readonly CheckBox option;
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
  Text("Edition","v"+Kit.Version);
  Text("Step","01   /   WINDOWS SETUP");
  bool upgrade=Kit.Managed(Kit.Root);
  Text("Title",upgrade?"Update Flight Deck":"Install Flight Deck");
  Text("Lead","You’ll need your own copy of Strike Commander on Steam, GOG or CD. Setup adds Flight Deck to your Start menu.");
  Text("PathLabel","INSTALL FOLDER   /   THIS ACCOUNT");
  Text("Folder",Kit.Root);
  Find<TextBlock>("Folder").ToolTip=Kit.Root;
  Text("Note",upgrade?"Setup keeps a dated copy of the previous folder. Your saves stay in place.":"The original game and your saves stay where they are. You can add Flight Deck to Steam from the launcher.");
  Text("Phase","[ READY ]  "+Kit.Inventory().Count+" files ready to install");
  Text("Current","Setup runs offline. No administrator rights needed.");
  next=Find<Button>("Next");cancel=Find<Button>("Cancel");option=Find<CheckBox>("Option");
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
    if(option.IsChecked==true)Process.Start(new ProcessStartInfo(Path.Combine(Kit.Root,Kit.Exe)){WorkingDirectory=Kit.Root});
    window.Close();
   }catch(Exception ex){MessageBox.Show(window,ex.Message,Kit.Name);}
   return;
  }
  bool desktop=option.IsChecked==true;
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
   Complete(backup);
  }catch(Exception ex){
   Text("Phase","[ STOP ]  Setup could not finish");
   Text("Title","Check your installation");
   Text("Lead","Close Flight Deck if it’s still open. You can try again or cancel setup.");
   Text("Note",ex.Message.Length>145?ex.Message.Substring(0,142)+"…":ex.Message);
   Text("Current","Your game files and pilot saves were left alone.");
   next.Content="_Retry";option.Visibility=Visibility.Visible;
  }finally{working=false;next.IsEnabled=cancel.IsEnabled=true;}
 }
 internal void Complete(string backup){
  done=true;percent=100;timer.Stop();Meter();
  Text("Phase","[  OK  ]  All package files verified");
  Text("Current","Flight Deck "+Kit.Version+" is ready.");
  Text("Title","Ready to fly");
  Text("Step","03   /   INSTALLED");
  Text("Lead","Run Strike Commander once if you’ve just installed the game. Then open Flight Deck and check your game folder in Settings.");
  Text("PathLabel","START MENU");
  Text("Folder",Kit.Name);
  option.Visibility=Visibility.Visible;option.Content="Open Flight Deck now";option.IsChecked=true;
  Text("Note",backup==null?"For Steam Input, close Steam and choose Steam setup in Flight Deck.":"Your previous folder is backed up beside the new installation. Refresh Steam setup if your shortcut points elsewhere.");
  cancel.Visibility=Visibility.Collapsed;next.Content="_Finish";
 }
 internal Window View {get{return window;}}
 [STAThread] static void Main(){
  var app=new Application();
  try{app.Run(new Setup().View);}
  catch(Exception ex){MessageBox.Show(ex.Message,Kit.Name);}
 }
}
