using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

internal static class RumbleChecks {
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
 delegate byte Rumble(IntPtr user,ushort low,ushort high);
 // SDL 3.4, x64 virtual joystick descriptor. Run only with the verified DLL.
 [StructLayout(LayoutKind.Explicit,Size=136)]
 struct Virtual {
  [FieldOffset(0)]public uint size;
  [FieldOffset(4)]public ushort type;
  [FieldOffset(8)]public ushort vid;
  [FieldOffset(10)]public ushort pid;
  [FieldOffset(12)]public ushort axes;
  [FieldOffset(14)]public ushort buttons;
  [FieldOffset(18)]public ushort hats;
  [FieldOffset(40)]public IntPtr name;
  [FieldOffset(88)]public IntPtr rumble;
 }
 [DllImport("SDL3.dll")] static extern uint SDL_AttachVirtualJoystick(ref Virtual data);
 [DllImport("SDL3.dll")] static extern byte SDL_DetachVirtualJoystick(uint id);
 [DllImport("SDL3.dll")] static extern IntPtr SDL_GetJoystickFromID(uint id);
 [DllImport("SDL3.dll")] static extern byte SDL_SetJoystickVirtualAxis(IntPtr pad,int axis,short value);
 [DllImport("SDL3.dll")] static extern byte SDL_SetJoystickVirtualButton(IntPtr pad,int button,byte value);
 static void Expect(bool value,string note){if(!value)throw new Exception(note);}
 static T Pick<T>(Window w,string key)where T:class{return (T)w.FindName(key);}
 static void Click(Window w,string key){
  var button=Pick<Button>(w,key);
  Expect(button.IsEnabled,"disabled "+key);
  button.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
 }
 static void Capture(Window w,string dest){
  var v=(FrameworkElement)w.Content;
  v.Measure(new Size(1000,630));v.Arrange(new Rect(0,0,1000,630));v.UpdateLayout();
  var bitmap=new RenderTargetBitmap(1000,630,96,96,PixelFormats.Pbgra32);
  bitmap.Render(v);
  var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(bitmap));
  using(var f=File.Create(dest))enc.Save(f);
 }
 [STAThread] public static int Main(){
  try{
   new Application();RumbleLab.Init();
   int low=-1,high=-1,n=0;
   Rumble output=(u,l,h)=>{low=l;high=h;n++;return 1;};
   var virtualPad=new Virtual{size=136,type=1,vid=0xf00d,pid=0x0123,axes=6,buttons=12,hats=1,
    rumble=Marshal.GetFunctionPointerForDelegate(output),name=Marshal.StringToHGlobalAnsi("Test gamepad A")};
   uint pad=SDL_AttachVirtualJoystick(ref virtualPad);
   virtualPad.pid=0x0124;virtualPad.rumble=IntPtr.Zero;
   virtualPad.name=Marshal.StringToHGlobalAnsi("Test flight stick B");
   uint stick=SDL_AttachVirtualJoystick(ref virtualPad);
   Expect(pad!=0&&stick!=0,"attach");
   using(var lab=new RumbleLab()){
    Window w=lab.View;
    var list=Pick<ComboBox>(w,"Pads");
    Expect(list.Items.Count>=2&&list.SelectedIndex==-1,"must select");
    list.SelectedItem=list.Items.Cast<RumbleLab.Pad>().Single(item=>item.Id==pad);
    Expect(Pick<Button>(w,"Pulse").IsEnabled&&lab.Parameters().Low==29491,"connected with rumble");
    var handle=SDL_GetJoystickFromID(pad);
    Expect(SDL_SetJoystickVirtualAxis(handle,0,16384)!=0&&SDL_SetJoystickVirtualButton(handle,2,1)!=0,"set virtual input");
    RumbleLab.Burst pulse=lab.Parameters();
    Pick<Slider>(w,"High").Value=0;
    Click(w,"Pulse");
    Expect(low==29491&&high==0,"low channel");
    Click(w,"Pin");
    Thread.Sleep(240);lab.Poll();
    Expect(low==0&&high==0,"pulse stopped");
    var input=lab.ReadLiveValues();
    Expect(input.Contains("1=50%")&&input.Contains("Buttons   3"),"axis and button status: "+input);
    Pick<TextBlock>(w,"Live").Text=input;
    Thread.Sleep(475);lab.Poll();
    Capture(w,Path.Combine(Engine.Here,"lab.png"));
    Click(w,"Replay");Expect(low==29491&&high==0,"replay");
    Pick<ComboBox>(w,"Pattern").SelectedIndex=1;
    Expect(lab.Parameters().Low==5500&&lab.Parameters().High==23500&&lab.Parameters().Duration==85,"preset");
    list.SelectedItem=list.Items.Cast<RumbleLab.Pad>().Single(item=>item.Id==stick);
    Expect(low==0&&high==0,"switch stopped");
    Thread.Sleep(725);lab.Poll();
    Expect(!Pick<Button>(w,"Pulse").IsEnabled&&!Pick<Button>(w,"Replay").IsEnabled,"input only");
    int before=n;
    lab.Play(pulse);
    Expect(n==before,"wrong device");
    Expect(SDL_DetachVirtualJoystick(stick)!=0,"detach");
    lab.Poll();
    Expect(Pick<TextBlock>(w,"Device").Text.Contains("disconnected"),"removed");
    Expect(!lab.Notes().Contains("Test gamepad")&&!lab.Notes().Contains("Test flight")&&lab.Notes().Contains("f00d:0123"),"private report");
    string text=Fixer.Collect("Rumble Lab",null)+lab.Notes();
    Fixer.Write(Path.Combine(Engine.Here,"lab-report"),text);
   }
   SDL_DetachVirtualJoystick(pad);
   GC.KeepAlive(output);
   Console.WriteLine("Passed SDL controller selection, levels, preset, stop, replay, disconnect, input-only and report privacy.");
   return 0;
  }catch(Exception e){Console.Error.WriteLine(e.ToString());return 1;}
 }
}
