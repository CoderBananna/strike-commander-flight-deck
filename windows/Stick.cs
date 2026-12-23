using System;
using System.Linq;
using System.Text;
using System.Runtime.InteropServices;

// 0..127 are DOSBox 0.74 gameport counts with timed=false. Keep the two
// neutral counts at full range and the original two counts per flight step.
internal sealed class Stick {
 internal int left=0,top=0,x=64,y=64,right=127,bottom=127,halfPercent=25;
 internal bool Valid {
  get{return left>=0&&top>=0&&right<=127&&bottom<=127&&x>=40&&x<=87&&y>=40&&y<=87&&
    x-left>=36&&right-x>=36&&y-top>=36&&bottom-y>=36&&halfPercent>=0&&halfPercent<=70;}
 }
 int Width(int distance){return Math.Max(1,(distance*halfPercent+100)/200);}
 internal int Xmin {get{return x-Width(x-left);}}
 internal int Xmax {get{return x+Width(right-x)-1;}}
 internal int Ymin {get{return y-Width(y-top);}}
 internal int Ymax {get{return y+Width(bottom-y)-1;}}
 internal byte[] Encode(bool assisted=false){
  if(!Valid)throw new InvalidOperationException("Measure the full stick travel or restore the recommended defaults.");
  int peak=Math.Max(right,bottom);
  // The assisted runtime handles the measured pitch deadzone and remaps
  // its remaining travel. Leave only the two neutral counts on that axis.
  int[] data={left,top,x,y,right,bottom,32,32,2,2,2,2,Xmax,assisted?y:Ymax,Xmin,assisted?y-1:Ymin,peak+peak/10};
  return data.SelectMany(v=>BitConverter.GetBytes((short)v)).ToArray();
 }
 internal Stick Copy(){return (Stick)MemberwiseClone();}
 internal string Save(){return String.Join(",",left,top,x,y,right,bottom,halfPercent);}
 internal static Stick Read(string[] lines){
  if(lines.Length>3){
   var fields=lines[3].Split(',');
   int[] v=new int[7];
   if(fields.Length==7&&Enumerable.Range(0,7).All(i=>int.TryParse(fields[i],out v[i]))){
    var s=new Stick{left=v[0],top=v[1],x=v[2],y=v[3],right=v[4],bottom=v[5],halfPercent=v[6]};
    if(s.Valid)return s;
   }
   return new Stick();
  }
  return new Stick{halfPercent=lines.Length>1&&lines[1]=="full"?0:25};
 }
}

internal sealed class Measurement {
 int count,sumX,sumY;
 internal int centreX=64,centreY=64,left=127,top=127,right,bottom;
 internal bool Centred {get{return count>=25;}}
 internal bool Complete {get;private set;}
 internal bool Range {get{return centreX-left>=36&&right-centreX>=36&&centreY-top>=36&&bottom-centreY>=36;}}
 int neutral;
 internal void Sample(int x,int y){
  if(!Centred){
   if(x<40||x>87||y<40||y>87||count>0&&(Math.Abs(x-sumX/count)>3||Math.Abs(y-sumY/count)>3)){
    count=sumX=sumY=0;return;
   }
   count++;sumX+=x;sumY+=y;
   centreX=(sumX+count/2)/count;centreY=(sumY+count/2)/count;return;
  }
  left=Math.Min(left,x);right=Math.Max(right,x);top=Math.Min(top,y);bottom=Math.Max(bottom,y);
  neutral=Range&&Math.Abs(x-centreX)<=5&&Math.Abs(y-centreY)<=5?neutral+1:0;
  Complete=neutral>=8;
 }
 internal Stick Result(int zone){
  if(!Complete)throw new InvalidOperationException("Finish measuring the stick first.");
  return new Stick{left=left,top=top,x=centreX,y=centreY,right=right,bottom=bottom,halfPercent=zone};
 }
}

// Match WinMM slots used by both flight runtimes.
internal static class Gameport {
 internal static FlightPort Active;
 internal static int MenuId=-1;
 internal static System.Collections.Generic.List<FlightPort> Ports(){
  var ports=new System.Collections.Generic.List<FlightPort>();
  for(uint i=0;i<Math.Min(16u,joyGetNumDevs());i++){
   var s=new uint[13];s[0]=52;s[1]=255;
   var caps=new byte[404];
   if(joyGetPosEx(i,s)!=0||joyGetDevCapsA(new UIntPtr(i),caps,404)!=0||
      BitConverter.ToUInt32(caps,36)>=BitConverter.ToUInt32(caps,40)||
      BitConverter.ToUInt32(caps,44)>=BitConverter.ToUInt32(caps,48))continue;
   int vid=BitConverter.ToUInt16(caps,0),pid=BitConverter.ToUInt16(caps,2);
   ports.Add(new FlightPort{id=(int)i,vid=vid,pid=pid,name=FlightPort.Product(i,caps),
    ordinal=ports.Count(p=>p.vid==vid&&p.pid==pid)});
  }
  return ports;
 }
 internal static uint Buttons(int id){
  var s=new uint[13];s[0]=52;s[1]=128;
  return joyGetPosEx((uint)id,s)==0?s[8]:0;
 }
 [DllImport("winmm.dll")] static extern uint joyGetNumDevs();
 [DllImport("winmm.dll")] static extern uint joyGetPosEx(uint id,[In,Out] uint[] info);
 [DllImport("winmm.dll",ExactSpelling=true)] static extern uint joyGetDevCapsA(UIntPtr id,[Out] byte[] caps,uint size);
 static int Scale(uint pos,uint min,uint max){
  return (int)Math.Max(0,Math.Min(127,Math.Floor(128.0*((double)pos-min)/(max-min+1.0))));
 }
 internal static string Read(out int x,out int y){
  uint buttons,pov;
  return Read(out x,out y,out buttons,out pov,false);
 }
 internal static string Read(out int x,out int y,out uint buttons,out uint pov,bool menu=true){
  x=y=64;buttons=0;pov=65535;
  bool available=false;
  if(menu)MenuId=-1;
  uint n=Math.Min(16u,joyGetNumDevs());
  for(uint k=0;k<n;k++){
   uint id=menu&&Active!=null?(uint)(k==0?(uint)Active.id:k<=Active.id?k-1:k):k;
   if(!menu && Active!=null && Active.id!=id)continue;
   var info=new uint[13];info[0]=52;info[1]=menu?195u:3u;info[10]=65535;
   if(joyGetPosEx(id,info)!=0)continue;
   var caps=new byte[404];
   if(joyGetDevCapsA(new UIntPtr(id),caps,(uint)caps.Length)!=0)continue;
   uint l=BitConverter.ToUInt32(caps,36),r=BitConverter.ToUInt32(caps,40),
        t=BitConverter.ToUInt32(caps,44),b=BitConverter.ToUInt32(caps,48);
   if(l>=r||t>=b)continue;
   available=true;buttons=info[8];pov=65535;
   if((BitConverter.ToUInt32(caps,96)&16)!=0)pov=info[10];
   x=Scale(info[2],l,r);y=Scale(info[3],t,b);
   if(menu&&Active!=null && !(menu && id==Active.id && n==1) && x>42 && x<86 && y>42 && y<86 && buttons==0 && pov>=36000)continue;
   if(menu)MenuId=(int)id;
   return "Joystick "+(id+1)+"   /   "+Encoding.Default.GetString(caps,4,32).Split('\0')[0];
  }
  if(available&&menu){x=y=64;buttons=0;pov=65535;return "Idle";}
  return null;
 }
}
