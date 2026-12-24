using System;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Documents;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Threading;

// Local launcher commands. No hooks, keystroke injection or changes to flight input.
internal sealed class MenuPad {
 Key held=Key.None;
 long repeatAt;
 bool armed;
 internal static Key Decode(int x,int y,uint buttons,uint pov,bool allowStick){
  if((buttons&2)!=0)return Key.Escape;
  if((buttons&1)!=0)return Key.Enter;
  if(pov<36000)return new[]{Key.Up,Key.Right,Key.Down,Key.Left}[(pov+4500)/9000%4];
  x-=64;y-=64;
  if(!allowStick||Math.Max(Math.Abs(x),Math.Abs(y))<34)return Key.None;
  return Math.Abs(x)>Math.Abs(y)?(x<0?Key.Left:Key.Right):(y<0?Key.Up:Key.Down);
 }
 internal void Reset(){armed=false;held=Key.None;}
 internal bool Press(Key key,long ms){
  if(key==Key.None){armed=true;held=Key.None;return false;}
  if(!armed)return false;
  if(key==Key.Enter||key==Key.Escape){
   Reset();return true; // Always wait for release, including across a page change.
  }
  if(key==held&&ms<repeatAt)return false;
  repeatAt=ms+(key==held?145:410);held=key;return true;
 }
 internal static Key Direction(Key key){
  switch(key){
   case Key.OemPlus:return Key.Up;
   case Key.OemMinus:return Key.Down;
   case Key.D5:return Key.Left;
   case Key.D0:return Key.Right;
   default:return key;
  }
 }
}

partial class Flight {
 sealed class PadOutline:Adorner {
  internal PadOutline(UIElement element):base(element){IsHitTestVisible=false;}
  protected override void OnRender(DrawingContext dc){
   var rect=new Rect(AdornedElement.RenderSize);rect.Inflate(2,2);
   dc.DrawRoundedRectangle(null,new Pen(Brushes.Black,5),rect,6,6);
   dc.DrawRoundedRectangle(null,new Pen(Brushes.Aquamarine,3),rect,6,6);
  }
 }
 PadOutline outline;
 AdornerLayer outlineLayer;
 void Highlight(FrameworkElement element){
  if(outline!=null){outlineLayer.Remove(outline);outline=null;}
  if(element==null)return;
  outlineLayer=AdornerLayer.GetAdornerLayer(element);
  if(outlineLayer!=null){outline=new PadOutline(element);outlineLayer.Add(outline);}
 }
 static readonly string[][] homeRows=Rows("CheckUpdates Settings Exit","Launch Pads NeoOpen","Practice SaveLab Designer Campaigns","Archive LibraryPaneOpen Manual Integration");
 static readonly string[][] missionRows=Rows("BaseGame AddOn Back12","Sorties MapFrame","TrialAI TrialCampaign FlyChosen");
 static readonly string[][] saveRows=Rows("PilotSC PilotTO BackSave","BasedOn","ProgressPoint","Original Supply FullKit","OpenPilot Generate");
 static readonly string[][] calibrationRows=Rows("Zone","Measure","Defaults StickCancel StickSave");
 static readonly string[][] steamRows=Rows("OpenGL SteamBack","Account","SteamGrid GetKey","RemoveSteam RepairInput AddSteam");
 static string[][] Rows(params string[] lines){return lines.Select(s=>s.Split(' ')).ToArray();}
 bool Showing(string name){return Get<Grid>(name).IsVisible;}
 static readonly string[][] updateRows=Rows("UpdateRetry ReleaseLink WebsiteLink UpdateBack");
 string[][] ActiveRows(){
  if(Showing("UpdatePane"))return updateRows;
  if(Showing("Panel12"))return missionRows;
  if(Showing("SavePane"))return saveRows;
  if(Showing("SteamPane"))return steamRows;
  if(Showing("StickPane"))return calibrationRows;
  if(sheetName!=null)return sheets[sheetName];
  return homeRows;
 }
 bool Available(string name){
  var item=Get<FrameworkElement>(name);
  return item.IsVisible&&item.IsEnabled&&(name!="MapFrame"||Get<Image>("GuideMap").Source!=null);
 }
 void FocusPad(string name){
  var el=Get<FrameworkElement>(name);
  if(!Available(name))return;
  FocusManager.SetFocusedElement(win,el);
  el.Focus();Highlight(el);
 }
 void ShowMap(){
  var src=Get<Image>("GuideMap").Source;
  if(src==null)return;
  Get<Image>("Enlarged").Source=src;
  var zoom=Get<Grid>("Zoom");zoom.Visibility=Visibility.Visible;zoom.Focusable=true;zoom.Focus();
 }
 static void Step(Selector list,int delta){
  if(list.Items.Count==0)return;
  list.SelectedIndex=Math.Max(0,Math.Min(list.Items.Count-1,list.SelectedIndex+delta));
  var box=list as ListBox;
  if(box!=null)box.ScrollIntoView(box.SelectedItem);
 }
 ComboBox openedCombo;
 int originalSelection;
 bool Navigate(Key key){
  if(listening){if(key==Key.Escape)StopListening();return true;}
  if(working||busySteam)return false;
  if(Showing("Zoom")){
   if(key==Key.Escape||key==Key.Enter){Get<Grid>("Zoom").Visibility=Visibility.Collapsed;FocusPad("MapFrame");}
   return true;
  }
  var rows=ActiveRows();
  var focus=FocusManager.GetFocusedElement(win);
  string name=rows.SelectMany(r=>r).FirstOrDefault(n=>Get<FrameworkElement>(n).IsKeyboardFocusWithin||focus==Get<FrameworkElement>(n));
  var combo=name==null?null:Get<ComboBox>(name);
  if(combo!=null&&combo.IsDropDownOpen){
   if(key==Key.Escape&&name=="MusicChoice")combo.SelectedIndex=MusicIndex;
   else if(key==Key.Escape&&openedCombo==combo)combo.SelectedIndex=originalSelection;
   if(key==Key.Enter||key==Key.Escape)combo.IsDropDownOpen=false;
   else Step(combo,key==Key.Up||key==Key.Left?-1:1);
   return true;
  }
  if(key==Key.Escape){
   if(rows==updateRows)HideUpdates();
   else if(rows==missionRows)HideMenu();
   else if(rows==saveRows)CloseGenerator();
   else if(rows==calibrationRows)HideCalibration();
   else if(rows==steamRows)HideSteam();
   else if(sheetName!=null)CloseSheet();
   else FocusPad("Launch");
   return true;
  }
  if(name==null||!Available(name)){
   FocusPad(sheetName!=null&&rows==sheets[sheetName]?sheetName+"Back":rows==updateRows?"UpdateBack":rows==homeRows?(launch.IsEnabled?"Launch":"Settings"):rows==missionRows?"Sorties":
    rows==saveRows?"BasedOn":rows==calibrationRows?"Zone":"SteamBack");
   return true;
  }
  var element=Get<FrameworkElement>(name);
  if(key==Key.Enter){
   if(name=="MapFrame")ShowMap();
   else if(name=="Sorties")FocusPad("FlyChosen");
   else if(combo!=null){openedCombo=combo;originalSelection=combo.SelectedIndex;combo.IsDropDownOpen=true;}
   else if(element is RadioButton)((RadioButton)element).IsChecked=true;
   else if(element is CheckBox){
    var check=(CheckBox)element;check.IsChecked=check.IsChecked!=true;
    check.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
   }
   else if(element is Button&&element.IsEnabled)element.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
   return true;
  }
  bool vertical=key==Key.Up||key==Key.Down;
  int delta=key==Key.Up||key==Key.Left?-1:1;
  if(name=="Sorties"&&vertical){Step((ListBox)element,delta);return true;}
  if(name=="Sorties"&&key==Key.Left){FocusPad("BaseGame");return true;}
  if(name=="Sorties"&&key==Key.Right&&!Available("MapFrame")){FocusPad("FlyChosen");return true;}
  if(!vertical&&element is Slider){var s=(Slider)element;s.Value+=delta*s.SmallChange;return true;}
  if(!vertical&&combo!=null&&name!="FlightDevice"&&name!="ButtonPreset"&&name!="MusicChoice"){Step(combo,delta);return true;}
  if(rows==homeRows&&key==Key.Up&&(name=="Launch"||name=="Pads")){FocusPad("Settings");return true;}
  if(rows==homeRows&&key==Key.Down&&name=="NeoOpen"&&Available("Campaigns")){FocusPad("Campaigns");return true;}
  int y=Array.FindIndex(rows,r=>r.Contains(name)),x=Array.IndexOf(rows[y],name);
  for(int i=1;i<=(vertical?rows.Length:rows[y].Length);i++){
   if(vertical){
    y=(y+delta+rows.Length)%rows.Length;
    var row=rows[y];
    string target=row.Where(Available).OrderBy(n=>Math.Abs(Array.IndexOf(row,n)-x)).FirstOrDefault();
    if(target!=null){FocusPad(target);break;}
   }else{
    x=(x+delta+rows[y].Length)%rows[y].Length;
    if(Available(rows[y][x])){FocusPad(rows[y][x]);break;}
   }
  }
  return true;
 }

 void WireNavigation(){
  Get<Border>("MapFrame").Focusable=true;
  win.GotKeyboardFocus+=(o,e)=>{
   var item=e.NewFocus as FrameworkElement;
   if(item is ListBoxItem)item=Get<ListBox>("Sorties");
   Highlight(item is Control||item==Get<Border>("MapFrame")?item:null);
  };
  win.PreviewKeyDown+=(o,e)=>{
   if(e.Handled||working||busySteam||Keyboard.Modifiers!=ModifierKeys.None)return;
   bool editing=e.OriginalSource is TextBoxBase||e.OriginalSource is PasswordBox;
   if(editing&&e.Key!=Key.Escape)return;
   Key key=MenuPad.Direction(e.Key);
   if(key!=Key.Enter&&key!=Key.Escape&&key!=Key.Up&&key!=Key.Down&&key!=Key.Left&&key!=Key.Right)return;
   if(e.IsRepeat&&(key==Key.Enter||key==Key.Escape)){e.Handled=true;return;}
   e.Handled=Navigate(key);
  };
  Get<Grid>("SteamPane").IsVisibleChanged+=(o,e)=>{if(Showing("SteamPane"))FocusPad("SteamBack");};
  Get<Grid>("Zoom").IsVisibleChanged+=(o,e)=>{if(!Showing("Zoom")&&Showing("Panel12"))FocusPad("MapFrame");};
  if(test)return;
  var pad=new MenuPad();
  var clock=System.Diagnostics.Stopwatch.StartNew();
  var timer=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(45)};
  // A Steam shortcut already sends Enter, Esc and the four throttle keys.
  // Use only the proportional axes there, avoiding duplicate actions from the physical pad.
  bool mapped=cliMode!=null||!String.IsNullOrEmpty(Environment.GetEnvironmentVariable("SteamAppId"));
  bool discover=true;
  long nextProbe=0;
  timer.Tick+=(o,e)=>{
   if(!win.IsActive||working||busySteam||!win.IsEnabled||win.WindowState==WindowState.Minimized){
    pad.Reset();return;
   }
   if((Keyboard.FocusedElement==null||Keyboard.FocusedElement==win)&&ActiveRows()==homeRows&&launch.IsEnabled)FocusPad("Launch");
   long now=clock.ElapsedMilliseconds;
   if(IdentifyInput()){pad.Reset();return;}
   if((mapped&&cliMode=="--digital")||(!discover&&now<nextProbe))return;
   int x,y;uint buttons,pov;
   try{discover=Gameport.Read(out x,out y,out buttons,out pov)!=null;}
   catch(System.Runtime.InteropServices.ExternalException){discover=false;pad.Reset();nextProbe=now+1000;return;}
   if(!discover){pad.Reset();nextProbe=now+1000;return;}
   bool rawButtons=!mapped||(NativeProfile!=0&&Gameport.MenuId==active.id);
   Key key=MenuPad.Decode(x,y,rawButtons?buttons:0,rawButtons?pov:65535,!Showing("StickPane"));
   if(pad.Press(key,now))Navigate(key);
  };
  win.Loaded+=(o,e)=>timer.Start();
  win.Deactivated+=(o,e)=>pad.Reset();
  win.Closed+=(o,e)=>timer.Stop();
 }
}
