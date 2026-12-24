using System;
using System.Diagnostics;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Threading;

// Keep the actual opened SDL handle for the whole test. Device indices can
// change as pads come and go. A disconnected handle never follows a new pad.
internal sealed class RumbleLab:IDisposable {
 const string Lib="SDL3.dll";
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern IntPtr LoadLibraryEx(string name,IntPtr ignored,uint flags);
 [DllImport(Lib)] static extern void SDL_SetMainReady();
 [DllImport(Lib)] static extern byte SDL_InitSubSystem(uint flags);
 [DllImport(Lib)] static extern void SDL_QuitSubSystem(uint flags);
 [DllImport(Lib)] static extern void SDL_UpdateJoysticks();
 [DllImport(Lib)] static extern void SDL_PumpEvents();
 [DllImport(Lib)] static extern IntPtr SDL_GetJoysticks(out int count);
 [DllImport(Lib)] static extern void SDL_free(IntPtr data);
 [DllImport(Lib)] static extern IntPtr SDL_GetJoystickNameForID(uint id);
 [DllImport(Lib)] static extern IntPtr SDL_OpenJoystick(uint id);
 [DllImport(Lib)] static extern void SDL_CloseJoystick(IntPtr pad);
 [DllImport(Lib)] static extern uint SDL_GetJoystickProperties(IntPtr pad);
 [DllImport(Lib)] static extern byte SDL_GetBooleanProperty(uint props,string key,byte fallback);
 [DllImport(Lib)] static extern ushort SDL_GetJoystickVendor(IntPtr pad);
 [DllImport(Lib)] static extern ushort SDL_GetJoystickProduct(IntPtr pad);
 [DllImport(Lib)] static extern int SDL_GetJoystickConnectionState(IntPtr pad);
 [DllImport(Lib)] static extern byte SDL_JoystickConnected(IntPtr pad);
 [DllImport(Lib)] static extern int SDL_GetNumJoystickAxes(IntPtr pad);
 [DllImport(Lib)] static extern int SDL_GetNumJoystickButtons(IntPtr pad);
 [DllImport(Lib)] static extern int SDL_GetNumJoystickHats(IntPtr pad);
 [DllImport(Lib)] static extern short SDL_GetJoystickAxis(IntPtr pad,int axis);
 [DllImport(Lib)] static extern byte SDL_GetJoystickButton(IntPtr pad,int button);
 [DllImport(Lib)] static extern byte SDL_GetJoystickHat(IntPtr pad,int hat);
 [DllImport(Lib)] static extern byte SDL_RumbleJoystick(IntPtr pad,ushort low,ushort high,uint ms);

 const uint Joysticks=0x200;
 static IntPtr library;
 internal static void Init(){
  if(!Environment.Is64BitProcess)throw new PlatformNotSupportedException("Rumble Lab needs 64-bit Windows.");
  if(library==IntPtr.Zero){
   Scenery.Check();
   library=LoadLibraryEx(Path.Combine(Scenery.Folder,Lib),IntPtr.Zero,0x900);
   if(library==IntPtr.Zero)throw new System.ComponentModel.Win32Exception();
  }
  SDL_SetMainReady();
  if(SDL_InitSubSystem(Joysticks)==0)throw new IOException("Couldn’t start SDL controller support. Try reconnecting the controller.");
 }
 internal sealed class Pad {
  internal uint Id;
  internal string Label;
  public override string ToString(){return Label;}
 }
 internal sealed class Burst {
  internal string Key,Title,Device,Status,Rating="unrated";
  internal ushort Low,High;
  internal uint Duration,Id;
  public override string ToString(){return Title;}
  internal string Description {get{return String.Format("{0} {1} {2}/{3} {4}ms",Device,Key,Low,High,Duration);}}
  internal Burst Copy(){return (Burst)MemberwiseClone();}
 }
 readonly Window window;
 readonly ComboBox devices,patterns;
 readonly Slider low,high,length;
 readonly DispatcherTimer timer=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(35)};
 readonly Stopwatch clock=Stopwatch.StartNew();
 readonly List<Burst> results=new List<Burst>();
 readonly string[] marks={"None","Faint","Good","Too"};
 readonly string[] labels={"nothing","faint","good","too much"};
 readonly HashSet<string> inventory=new HashSet<string>();
 IntPtr handle;
 uint id;
 int axes,buttons,hats;
 long next,stopAt;
 bool rumble,active,disposed;
 string info="";
 Burst last,best;
 internal Window View{get{return window;}}
 T Get<T>(string key) where T:class{return (T)window.FindName(key);}
 Button Btn(string key){return Get<Button>(key);}
 void Text(string key,string value){Get<TextBlock>(key).Text=value;}
 internal RumbleLab(){
  using(var stream=Engine.Resource("rumble-ui"))window=(Window)XamlReader.Load(stream);
  window.Width=Math.Min(window.Width,SystemParameters.WorkArea.Width-24);
  window.Height=Math.Min(window.Height,SystemParameters.WorkArea.Height-24);
  devices=Get<ComboBox>("Pads");patterns=Get<ComboBox>("Pattern");
  low=Get<Slider>("Low");high=Get<Slider>("High");length=Get<Slider>("Length");
  patterns.Items.Add(new Burst{Key="mix",Title="Tune your own"});
  using(var s=new StreamReader(Engine.Resource("pulses"))){
   for(string line;(line=s.ReadLine())!=null;){
    var p=line.Split(',');
    patterns.Items.Add(new Burst{Key=p[0],Title=p[1],Low=UInt16.Parse(p[2]),High=UInt16.Parse(p[3]),Duration=UInt32.Parse(p[4])});
   }
  }
  patterns.SelectedIndex=0;
  patterns.SelectionChanged+=(o,e)=>Refresh();
  devices.SelectionChanged+=(o,e)=>Connect(devices.SelectedItem as Pad);
  foreach(var slider in new[]{low,high,length})slider.ValueChanged+=(o,e)=>Refresh();
  Btn("Scan").Click+=(o,e)=>Scan();
  Btn("Pulse").Click+=(o,e)=>Play(Parameters());
  Btn("Replay").Click+=(o,e)=>{if(best!=null&&best.Id==id)Play(best.Copy());};
  Btn("Pin").Click+=(o,e)=>{if(Ratable){best=last;last.Rating="good";Refresh();}};
  for(int n=0;n<marks.Length;n++){
   int i=n;
   Btn(marks[n]).Click+=(o,e)=>{if(Ratable){last.Rating=labels[i];if(last==best&&i!=2)best=null;Refresh();}};
  }
  Btn("Close").Click+=(o,e)=>window.Close();
  Btn("Report").Click+=(o,e)=>{Stop();Fixer.LabReport(Notes());};
  window.PreviewKeyDown+=(o,e)=>{if(e.Key==System.Windows.Input.Key.Escape){window.Close();e.Handled=true;}};
  window.Deactivated+=(o,e)=>Stop();
  timer.Tick+=(o,e)=>Poll();
  Scan();timer.Start();
 }
 internal void Scan(){
  Release();
  devices.Items.Clear();
  SDL_PumpEvents();SDL_UpdateJoysticks();
  int count;
  IntPtr data=SDL_GetJoysticks(out count);
  if(data!=IntPtr.Zero)try{
   for(int n=0;n<count;n++){
    uint item=(uint)Marshal.ReadInt32(data,4*n);
    IntPtr name=SDL_GetJoystickNameForID(item);
    string label="Controller";
    if(name!=IntPtr.Zero){
     int len=0;while(len<120&&Marshal.ReadByte(name,len)!=0)len++;
     byte[] bytes=new byte[len];Marshal.Copy(name,bytes,0,len);
     label=Encoding.UTF8.GetString(bytes);
    }
    // SDL's friendly name stays in this menu. It never goes to the QR.
    devices.Items.Add(new Pad{Id=item,Label=(n+1)+"   /   "+label});
   }
  }finally{SDL_free(data);}
  if(devices.Items.Count==1)devices.SelectedIndex=0;
  else Connect(null);
 }
 void Connect(Pad device){
  Release();last=null;
  if(device!=null){
   handle=SDL_OpenJoystick(device.Id);
   if(handle!=IntPtr.Zero){
    id=device.Id;
    axes=SDL_GetNumJoystickAxes(handle);buttons=SDL_GetNumJoystickButtons(handle);hats=SDL_GetNumJoystickHats(handle);
    rumble=SDL_GetBooleanProperty(SDL_GetJoystickProperties(handle),"SDL.joystick.cap.rumble",0)!=0;
    int connection=SDL_GetJoystickConnectionState(handle);
    string link=connection==1?"wired":connection==2?"wireless":"link unknown";
    info=String.Format("#{0} {1:x4}:{2:x4} {3}",id,SDL_GetJoystickVendor(handle),SDL_GetJoystickProduct(handle),link);
    string caps=String.Format("{0} axes, {1} buttons, {2} {3}",axes,buttons,hats,hats==1?"hat":"hats");
    if(inventory.Count<10)inventory.Add(info+" "+caps+" rumble "+rumble);
    Text("Device",info+"   /   "+caps);
    Text("Live","Move a stick or press a button.");
    Text("Log",rumble?"Try a pulse and tell us how it feels.":"Input only. SDL reports no rumble on this device.");
   }
  }
  if(handle==IntPtr.Zero){
   Text("Device",device!=null?"Couldn’t open that controller. Try Rescan.":devices.Items.Count>0?"Select one controller from the list above.":"Connect a controller and choose Rescan.");
   Text("Live","Waiting for a controller…");
   Text("Log","If you use Steam Input, open Flight Deck through Steam.");
  }
  Refresh();
 }
 internal Burst Parameters(){
  var p=patterns.SelectedItem as Burst;
  if(p.Key!="mix")return p.Copy();
  return new Burst{Key="mix",Title="Custom",Low=(ushort)(((int)low.Value*65535+50)/100),
   High=(ushort)(((int)high.Value*65535+50)/100),Duration=(uint)length.Value};
 }
 bool Ratable{get{return last!=null&&last.Status=="sent"&&id==last.Id;}}
 void Refresh(){
  Burst b=Parameters();
  bool mix=b.Key=="mix",ok=rumble&&clock.ElapsedMilliseconds>=next;
  low.IsEnabled=high.IsEnabled=length.IsEnabled=mix;
  low.Visibility=high.Visibility=length.Visibility=mix?Visibility.Visible:Visibility.Hidden;
  Text("LowOut",Math.Round(b.Low/655.35)+"%");Text("HighOut",Math.Round(b.High/655.35)+"%");Text("LengthOut",b.Duration+" ms");
  Text("Hint",mix?"Set one motor to zero to try the other. Some controllers combine both channels.":"These are the game’s standard values. Select Tune your own to adjust the sliders.");
  Btn("Pulse").IsEnabled=ok&&(b.Low!=0||b.High!=0);
  Btn("Replay").IsEnabled=ok&&best!=null&&best.Id==id;
  Btn("Pin").IsEnabled=Ratable;
  for(int i=0;i<marks.Length;i++){
   var button=Btn(marks[i]);button.IsEnabled=Ratable;
   button.Background=Ratable&&last.Rating==labels[i]?new SolidColorBrush(Color.FromRgb(25,117,112)):new SolidColorBrush(Color.FromRgb(27,52,73));
  }
  Text("Summary",best==null?"The report includes the last 12 pulses. Your game settings stay as they are.":
    String.Format("Favourite   /   SDL #{0}   ·   {1}   ·   Low {2}%   High {3}%   ·   {4} ms",best.Id,best.Title,Math.Round(best.Low/655.35),Math.Round(best.High/655.35),best.Duration));
 }
 internal void Play(Burst b){
  if(handle==IntPtr.Zero||!rumble||clock.ElapsedMilliseconds<next||b.Duration<40||b.Duration>400||
     (b.Low==0&&b.High==0)||(b.Id!=0&&b.Id!=id))return;
  SDL_UpdateJoysticks();
  b.Device=info;b.Id=id;b.Rating="unrated";
  active=SDL_JoystickConnected(handle)!=0&&SDL_RumbleJoystick(handle,b.Low,b.High,b.Duration)!=0;
  b.Status=active?"sent":"rejected";
  next=clock.ElapsedMilliseconds+700;stopAt=clock.ElapsedMilliseconds+b.Duration;
  last=b;results.Add(b);if(results.Count>12)results.RemoveAt(0);
  Text("Log",active?b.Title+" sent. How did it feel?":"The controller rejected the pulse. Try Rescan.");
  Refresh();
 }
 void Stop(){
  if(active&&handle!=IntPtr.Zero){
   SDL_RumbleJoystick(handle,0,0,0);active=false;
  }
 }
 internal void Poll(){
  if(handle==IntPtr.Zero)return;
  SDL_UpdateJoysticks();
  if(SDL_JoystickConnected(handle)==0){
   Release();Text("Device","Controller disconnected. Choose Rescan.");Text("Live","No input");Text("Log","Select a controller to continue.");Refresh();return;
  }
  if(active&&clock.ElapsedMilliseconds>=stopAt)Stop();
  if(next>0&&clock.ElapsedMilliseconds>=next){next=0;Refresh();}
  if(!window.IsActive)return;
  Text("Live",ReadLiveValues());
 }
 internal string ReadLiveValues(){
  var values=Enumerable.Range(0,Math.Max(0,Math.Min(8,axes))).Select(i=>(i+1)+"="+Math.Round(SDL_GetJoystickAxis(handle,i)/327.68)+"%");
  var down=Enumerable.Range(0,Math.Max(0,Math.Min(128,buttons))).Where(i=>SDL_GetJoystickButton(handle,i)!=0).Select(i=>(i+1).ToString()).ToArray();
  int hat=hats>0?SDL_GetJoystickHat(handle,0):0;
  string direction=((hat&1)!=0?"Up ":(hat&4)!=0?"Down ":"")+((hat&2)!=0?"Right":(hat&8)!=0?"Left":"");
  return "Axes   "+String.Join("  ",values)+"\nButtons   "+(down.Length==0?"–":String.Join(" ",down))+"    Hat   "+(direction==""?"–":direction);
 }
 internal string Notes(){
  return "SDL3 / Rumble Lab\n"+String.Join("\n",inventory)+"\nFavourite "+(best==null?"none":best.Description)+
   "\n"+String.Join("\n",results.Select(r=>r.Description+" "+r.Status+" "+r.Rating));
 }
 void Release(){
  Stop();
  if(handle!=IntPtr.Zero)SDL_CloseJoystick(handle);
  handle=IntPtr.Zero;id=0;rumble=false;
 }
 public void Dispose(){
  if(disposed)return;disposed=true;timer.Stop();Release();
 }
 internal static void Show(Window owner){
  Init();
  try{
   using(var lab=new RumbleLab()){
    if(owner!=null){lab.window.Owner=owner;lab.window.WindowStartupLocation=WindowStartupLocation.CenterOwner;}
    lab.window.ShowDialog();
   }
  }finally{SDL_QuitSubSystem(Joysticks);}
 }
}
