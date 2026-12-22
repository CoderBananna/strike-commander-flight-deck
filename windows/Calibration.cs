using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Shapes;
using System.Windows.Threading;

partial class Flight {
 Stick stickSettings,draft;
 Measurement measurement;
 string joystick,hint;
 readonly DispatcherTimer live=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(40)};
 void InitCalibration(){
  live.Tick+=(o,e)=>ReadStick();
  win.Closed+=(o,e)=>live.Stop();
  Get<Button>("Calibrate").Click+=(o,e)=>{
   if(working)return;
   try{
    if(!IsAnalog)Get<RadioButton>("Analog").IsChecked=true;
    if(ReadyForInput(true,null,false))ShowCalibration();
   }catch(Exception ex){Error(ex);}
  };
  Get<Button>("Measure").Click+=(o,e)=>{
   measurement=new Measurement();hint="";ReadStick();
  };
  Get<Button>("Defaults").Click+=(o,e)=>{
   SetDraft(new Stick());
   hint="Recommended centre, full stick travel and a 12.5% deadzone. Choose Save calibration to keep these settings.";
   ReadStick();
  };
  Get<Slider>("Zone").ValueChanged+=(o,e)=>{
   if(draft==null)return;
   draft.halfPercent=(int)Math.Round(e.NewValue*2);
   hint="";PaintRange();
  };
  Get<Button>("StickCancel").Click+=(o,e)=>HideCalibration();
  Get<Button>("StickSave").Click+=(o,e)=>{
   if(measurement!=null||draft==null)return;
   try{
    SaveControls(draft);stickSettings=draft;HideCalibration();
    Status("Calibration saved. Flight Deck will apply it at launch.",true);
   }catch(Exception ex){Error(ex);}
  };
  win.PreviewKeyDown+=(o,e)=>{
   if(e.Key==System.Windows.Input.Key.Escape&&Get<Grid>("StickPane").IsVisible){e.Handled=true;HideCalibration();}
  };
 }
 void SetDraft(Stick s){
  measurement=null;draft=s;
  Get<Slider>("Zone").Value=s.halfPercent/2.0;PaintRange();
 }
 void ShowCalibration(){
  SetDraft(stickSettings.Copy());
  joystick=null;hint="";
  Get<Grid>("StickPane").Visibility=Visibility.Visible;
  ReadStick();if(!test)live.Start();
  Get<Slider>("Zone").Focus();
 }
 void HideCalibration(){
  live.Stop();draft=null;measurement=null;
  Get<Grid>("StickPane").Visibility=Visibility.Collapsed;
  Get<Button>("Calibrate").Focus();
 }
 void PaintRange(){
  Get<TextBlock>("ZoneValue").Text=(draft.halfPercent/2.0).ToString("0.#")+"%";
  var bx=Get<Rectangle>("BandX");var by=Get<Rectangle>("BandY");
  Canvas.SetLeft(bx,draft.Xmin*2);bx.Width=(draft.Xmax-draft.Xmin+1)*2;
  Canvas.SetTop(by,draft.Ymin*2);by.Height=(draft.Ymax-draft.Ymin+1)*2;
  bool tracking=measurement!=null&&measurement.Centred&&measurement.left<=measurement.right;
  int l=tracking?measurement.left:draft.left,r=tracking?measurement.right:draft.right,
      t=tracking?measurement.top:draft.top,b=tracking?measurement.bottom:draft.bottom;
  var box=Get<Rectangle>("Travel");
  Canvas.SetLeft(box,l*2);Canvas.SetTop(box,t*2);box.Width=(r-l+1)*2;box.Height=(b-t+1)*2;
  Get<TextBlock>("StickRange").Text=String.Format("Roll    {0,3}   /   {1,3}   /   {2,3}\nPitch   {3,3}   /   {4,3}   /   {5,3}",
    l,tracking?measurement.centreX:draft.x,r,t,tracking?measurement.centreY:draft.y,b);
 }
 void ReadStick(){
  if(draft==null)return;
  int x=64,y=64;
  string name=test?"Joystick 1   /   Preview":Gameport.Read(out x,out y);
  if(joystick!=name&&measurement!=null){measurement=null;hint="The controller changed. Measure again before saving a new range.";PaintRange();}
  joystick=name;
  bool online=name!=null;
  var label=Get<TextBlock>("StickDevice");
  label.Text=name??"No joystick detected";label.ToolTip=label.Text;
  var dot=Get<Ellipse>("LiveDot");dot.Visibility=online?Visibility.Visible:Visibility.Hidden;
  Canvas.SetLeft(dot,x*2-6);Canvas.SetTop(dot,y*2-6);
  Get<TextBlock>("StickLive").Text=online?String.Format("X  {0,3}     /     Y  {1,3}",x,y):"Waiting for a stick";
  if(measurement!=null){
   measurement.Sample(x,y);
   if(measurement.Complete){
    SetDraft(measurement.Result(draft.halfPercent));
    hint="Stick measured. Check that the dot returns to the shaded centre, then save the calibration.";
   }else PaintRange();
  }
  Get<Button>("Measure").IsEnabled=online;
  Get<Button>("Measure").Content=measurement==null?"Measure stick":"Restart measurement";
  Get<Button>("StickSave").IsEnabled=measurement==null;
  var note=Get<TextBlock>("StickNote");
  note.Text=measurement!=null?(!measurement.Centred?"1 / 3    Let the stick rest in the centre for one second.":
     !measurement.Range?"2 / 3    Move the stick all the way left, right, up and down. Trace the full outer edge.":
     "3 / 3    Release the stick and let it return to the centre."):
     hint!=""?hint:online?"Move the left stick to check the dot. Measure stick sets the centre and travel. The game uses these settings at launch.":
     "Connect a joystick or Xbox controller, or open the Joystick shortcut in Steam. You can still save the recommended settings.";
 }
}
