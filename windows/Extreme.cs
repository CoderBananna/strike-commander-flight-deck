using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Windows.Threading;

internal sealed class Extreme : IDisposable {
 [DllImport("winmm.dll")] static extern uint joyGetPosEx(uint id,[In,Out] uint[] info);
 [DllImport("winmm.dll",ExactSpelling=true)] static extern uint joyGetDevCapsA(UIntPtr id,[Out] byte[] caps,uint size);
 [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint id);
 [DllImport("user32.dll")] static extern uint MapVirtualKey(uint key,uint mode);
 [DllImport("user32.dll",EntryPoint="PostMessageW")] static extern bool PostMessage(IntPtr hwnd,uint message,IntPtr key,IntPtr detail);
 internal static int Find(){
  var caps=new byte[404];
  for(uint i=0;i<16;i++){
   var state=new uint[13];state[0]=52;state[1]=255;
   if(joyGetPosEx(i,state)!=0)continue;
   if(joyGetDevCapsA(new UIntPtr(i),caps,404)==0 && BitConverter.ToUInt16(caps,0)==0x046d && BitConverter.ToUInt16(caps,2)==0xc215)return (int)i;
   continue;
  }
  return -1;
 }
 internal static bool Present {get{return Find()>=0;}}
 internal static int[] Normal={32,'G','W','T','K','Y','0','B',222,186,'L'};
 internal static int[] Shift={32,'R','Q','N',219,221,'5','F','C','D','A'};
 internal static int[] Views={112,113,115,121,116,117,114,118};
 internal class Mapping {
  int power=-1,view=-1;
  uint previous;
  bool ready;
  readonly int[] pressed=new int[11];
  internal void Sample(uint mask,uint pov,uint z,uint twist,Action<int,bool> send,Action<int> pulse){
   int amount=65535-(int)z;
   int band=Math.Min(9,amount*10/65536);
   if(!ready){power=band;previous=mask;ready=true;return;}
   for(int i=0;i<11;i++){
    uint bit=1u<<i;
    if((mask&bit)!=0 && (previous&bit)==0){
     pressed[i]=((mask&2048)!=0?Shift:Normal)[i];
     send(pressed[i],true);
    }else if((mask&bit)==0 && pressed[i]!=0){send(pressed[i],false);pressed[i]=0;}
   }
   previous=mask;
   int direction=pov>=36000?-1:(int)((pov+2250)/4500)%8;
   if(direction!=view){view=direction;pulse(view<0?112:Views[view]);}
   send(188,twist<24576);send(190,twist>40960);
   if(band!=power && (amount<(power*65536/10)-700 || amount>((power+1)*65536/10)+700)){
    power=band;pulse(power==9?'0':'1'+power);
   }
  }
 }
 internal static void Configure(ProcessStartInfo si,bool enhanced){
  if(enhanced){
   si.EnvironmentVariables["SDL_GAMECONTROLLERCONFIG"]="0300ed156d04000015c2000000000000,Logitech Extreme 3D Pro,leftx:a0,lefty:a1,platform:Windows,";
   return;
  }
  // Keep analogue X/Y. Suppress the original joystick buttons so thumb does not pan.
  string file=Path.Combine(Engine.Profile,"extreme.map");
  using(var src=Engine.Resource("Extreme.map")){
   if(File.Exists(file)&&(File.GetAttributes(file)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected joystick mapping link.");
   using(var dest=File.Create(file))src.CopyTo(dest);
  }
  si.EnvironmentVariables["SDL_VIDEODRIVER"]="windib";
  string extra=Path.Combine(Engine.Profile,"Extreme.conf");
  if(File.Exists(extra)&&(File.GetAttributes(extra)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected joystick configuration link.");
  File.WriteAllLines(extra,new[]{"[sdl]","mapperfile=extreme.map","usescancodes=true"},Encoding.ASCII);
  si.Arguments+=@" -conf ..\Extreme.conf";
 }
 readonly int pid,port;
 IntPtr window;
 readonly DispatcherTimer timer=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(12)};
 readonly HashSet<int> held=new HashSet<int>();
 readonly Dictionary<int,long> pulses=new Dictionary<int,long>();
 readonly Stopwatch clock=Stopwatch.StartNew();
 Mapping map=new Mapping();
 readonly uint[] state=new uint[13];
 internal Extreme(Process process,int device){
  pid=process.Id;port=device;
  timer.Tick+=(o,e)=>Tick();timer.Start();
 }
 void Send(int key,bool down){
  if(down?!held.Add(key):!held.Remove(key))return;
  uint scan=MapVirtualKey((uint)key,0);
  uint bits=1u|(scan<<16)|(down?0u:0xc0000000u);
  PostMessage(window,down?256u:257u,(IntPtr)key,new IntPtr(unchecked((int)bits)));
 }
 void Pulse(int key){
  if(key>=48 && key<=57 && (state[8]&64)!=0)return;
  foreach(int before in new List<int>(pulses.Keys)){
   if((before>=112)==(key>=112)){pulses.Remove(before);Send(before,false);}
  }
  Send(key,true);pulses[key]=clock.ElapsedMilliseconds+65;
 }
 void Release(){
  uint owner;
  if(window!=IntPtr.Zero && GetWindowThreadProcessId(window,out owner)!=0 && owner==pid)
   foreach(int key in new List<int>(held))Send(key,false);
  held.Clear();pulses.Clear();map=new Mapping();window=IntPtr.Zero;
 }
 void Tick(){
  IntPtr current=GetForegroundWindow();uint id;
  if(current!=window && window!=IntPtr.Zero)Release();
  if(current==IntPtr.Zero||GetWindowThreadProcessId(current,out id)==0||id!=pid)return;
  state[0]=52;state[1]=255;
  if(joyGetPosEx((uint)port,state)!=0){Dispose();return;}
  window=current;
  if(pulses.Count>0)foreach(int key in new List<int>(pulses.Keys))if(clock.ElapsedMilliseconds>=pulses[key]){
   pulses.Remove(key);Send(key,false);
  }
  map.Sample(state[8],state[10],state[4],state[5],Send,Pulse);
 }
 public void Dispose(){timer.Stop();Release();}
}
