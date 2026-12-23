using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text;

// The Windows launcher accepts only design choices. It assembles the native
// mission itself and never runs a browser-supplied program or a downloaded IFF.
internal sealed class StudioScenario {
 public class Trigger {
  public string @event{get;set;} public int? index{get;set;}
 }
 public sealed class RadioCall : Trigger {
  public string text{get;set;} public string pcm{get;set;}
 }
 public RadioCall[] radio{get;set;}
 public sealed class Item {
  public Trigger arrival{get;set;}
  public string model{get;set;} public string team{get;set;} public string goal{get;set;}
  public string name{get;set;} public int radius{get;set;}
  public int x{get;set;} public int y{get;set;} public int z{get;set;}
  public int speed{get;set;} public int heading{get;set;}
 }
 public string format{get;set;} public int version{get;set;}
 public string title{get;set;} public string pack{get;set;}
 public Item player{get;set;} public Item[] actors{get;set;} public Item[] points{get;set;}
 static readonly Dictionary<string,Item> regions=new Dictionary<string,Item>{
  {"MAURITAN.PAK",new Item{x=-70000,y=130400,z=2580}},
  {"ALASKA.PAK",new Item{x=-134000,y=-58000,z=455}},
  {"CANYON.PAK",new Item{x=-128000,y=126000,z=2080}},
  {"SANFRAN.PAK",new Item{x=74520,y=3550,z=160}},
  {"EGYPT.PAK",new Item{x=25720,y=57505,z=1720}},
  {"EUROPE.PAK",new Item{x=-99600,y=-102000,z=2200}},
  {"ANDMAL1.PAK",new Item{x=-36390,y=-157500,z=1652}},
  {"ANDMAL2.PAK",new Item{x=-118860,y=121111,z=3970}},
  {"QUEBEC.PAK",new Item{x=121600,y=-75257,z=1050}},
  {"RHODEI.PAK",new Item{x=-128523,y=147400,z=1620}},
  {"TURKEY.PAK",new Item{x=99750,y=-146000,z=1845}}
 };
 static readonly Dictionary<string,string> types=new Dictionary<string,string>{
  {"MIG21","MIG-21R|GUNLOAD|"},{"MIG29","TWPGOONA|M29LOADA|"},
  {"MIRAGE","MIRAGER|MIRLOADA|"},{"F-16GRAY","F-16|F16LOADA|"},
  {"F-15","F-15|F15LOADA|"},{"F-18","F-18A|F18LOADA|"},
  {"A-10","A-10A|A10LOAD|"},{"C130DES","C-130||"},
  {"HANGAR3","NULL||HANGAR3D"},{"HANGB22","NULL||HANGB22D"},
  {"RDRSTL2","NULL||DRADARST"},{"TOWA24","NULL||TOWA24D"},
  {"DRUMD24","NULL||DRUM1D"},{"MILA10","NULL||MILA12D"},
  {"MILC20","NULL||MILC22D"},{"OILA8","NULL||OILA8D"}
 };
 const string Effects="FLARE CHAFF FUELEXP1 FUELEXP2 EXPLODE1 EXPLODE2 GUNSPARK GENDEB1 GENDEB2 GENDEB3 GENDEB4 GENDEB5 GENDEB6 GENDEB7 GENDEB8 GENDEB9 F16DDEB2 F16GDEB3 F16GDEB4 EJECSEAT EJGUY CHUTE DCHUTE SMOKEGEN DEBGRAY DEBDES";
 static bool Air(Item a){return !types[a.model].StartsWith("NULL|",StringComparison.Ordinal);}
 static bool Label(string s,int n){return !String.IsNullOrWhiteSpace(s)&&s.Length<=n&&s.All(c=>c>=32&&c<=126);}
 static void Check(bool ok){if(!ok)throw new InvalidDataException("Invalid custom mission.");}
 static void ValidatePosition(Item q){Check(q.x>=-175000&&q.x<=175000&&q.y>=-175000&&q.y<=175000);}
 Item Source(Item unit){
  Trigger t=unit.arrival;
  if(t==null)return null;
  Check(t.index.HasValue&&t.index.Value>=0);
  int i=t.index.Value;
  if(t.@event=="enter"){Check(i<points.Length);return points[i];}
  Check(t.@event=="destroy"&&i<actors.Length&&actors[i].team=="enemy"&&actors[i].goal=="destroy");
  return actors[i];
 }
 void Validate(){
  Check(format=="flight-deck-mission"&&version>=1&&version<=3&&regions.ContainsKey(pack)&&Label(title,40));
  Check(actors.Length<=10&&points.Length<=4&&(points.Length>0||actors.Any(a=>a.goal=="destroy")));
  foreach(var a in actors){
   Check(types.ContainsKey(a.model)&&(a.team=="friendly"||a.team=="enemy"));
   Check(a.goal=="none"||a.goal=="destroy"||a.goal=="protect");
  }
  foreach(var a in actors.Concat(new[]{player})){
   ValidatePosition(a);
   bool air=a==player||Air(a);
   Check(a.z>=(air?0:-12000)&&a.z<=12000&&a.heading>=0&&a.heading<360);
   Check(air?a.speed>=100&&a.speed<=450:a.speed==0);
  }
  foreach(var p in points){ValidatePosition(p);Check(p.radius>=250&&p.radius<=30000&&Label(p.name,24));}
  Check(player.arrival==null&&points.All(p=>p.arrival==null));
  foreach(var a in actors.Where(u=>u.arrival!=null)){
   Check(version>=2&&Air(a));
   var seen=new HashSet<Item>();
   for(Item cursor=a;cursor!=null;cursor=Source(cursor))Check(seen.Add(cursor));
  }
  if(radio!=null){
   Check(version==3&&radio.Length<=4);
   var used=new HashSet<Item>();
   foreach(var call in radio){
    Check(call!=null&&used.Add(Source(new Item{arrival=call}))&&Label(call.text,40));
    Check(call.pcm!=null&&call.pcm.Length<=74076);
    var audio=Convert.FromBase64String(call.pcm);
    Check(audio.Length>=2222&&audio.Length<=55555&&Convert.ToBase64String(audio)==call.pcm);
   }
  }
 }
 static byte[] Join(params object[] seq){
  var outp=new List<byte>();
  foreach(object x in seq){
   if(x is int)outp.Add(unchecked((byte)(int)x));
   else if(x is string)outp.AddRange(Encoding.ASCII.GetBytes((string)x));
   else if(x is IEnumerable<byte[]>)foreach(var u in (IEnumerable<byte[]>)x)outp.AddRange(u);
   else outp.AddRange((IEnumerable<byte>)x);
  }
  return outp.ToArray();
 }
 static byte[] Field(string name,int n){return Join(name.Substring(0,Math.Min(name.Length,n)).PadRight(n,'\0'));}
 static byte[] Word(int n){return BitConverter.GetBytes((short)n);}
 static byte[] Fixed(int n){return BitConverter.GetBytes(n*256);}
 static byte[] XYZ(int x,int y,int z){return Join(Fixed(x),Fixed(y),Fixed(z));}
 static byte[] Chunk(string name,params object[] seq){
  byte[] bytes=Join(seq);Check(bytes.Length<=65535);
  return Join(name,0,0,bytes.Length>>8,bytes.Length,bytes,new byte[bytes.Length&1]);
 }
 static byte[] Scene(int zone,int enter,int tick,int leave,byte[] entries){
  return Chunk("SCNE",1,Word(zone),Word(enter),Word(tick),Word(leave),0,Word(180),new byte[12],entries);
 }
 readonly List<byte[]> roles=new List<byte[]>(),rows=new List<byte[]>(),scripts=new List<byte[]>(),
  areas=new List<byte[]>(),spots=new List<byte[]>(),names=new List<byte[]>(),scenes=new List<byte[]>();
 readonly List<byte> nav=new List<byte>();
 int Program(params byte[] data){
  Check((data.Length&1)==0);
  scripts.Add(Join(data,0,0));return scripts.Count-1;
 }
 void Part(Item a,string role,string model,string load,string wreck,int team,int on=-1,int step=-1,int dead=-1,int init=-1){
  var row=Join(Word(rows.Count),Field(model,8),Field(wreck,8),Field(load,8),Word(-1),0,XYZ(a.x,a.y,a.z),
    Word(a.heading),Word(a.speed),team,Word(-1),new byte[6],Word(on),Word(step),Word(dead),Word(init));
  Check(row.Length==62);roles.Add(Field(role,9));rows.Add(row);
 }
 void Waypoint(Item a,string label){
  byte i=(byte)spots.Count;spots.Add(Join(Word(-1),XYZ(a.x,a.y,Math.Max(3500,a.z))));
  names.Add(Join(label,0));nav.AddRange(new byte[]{0xa5,i,0xab,i});
 }
 readonly Dictionary<Item,byte> goalFlags=new Dictionary<Item,byte>();
 int Complete(Item source,byte flag){
  goalFlags.Add(source,flag);
  var spawn=new List<byte>();
  for(int i=0;i<actors.Length;i++)
   if(Source(actors[i])==source)spawn.AddRange(new byte[]{0x90,(byte)(i+2)});
  if(spawn.Count==0)return Program(0x52,flag);
  return Program(Join(0x45,(int)flag,0x48,65,0x52,(int)flag,spawn,0x08,65));
 }
 public byte[] Compile(){
  Validate();
  var home=regions[pack];byte flag=3;
  foreach(var a in points){
   areas.Add(Join("C",Field(a.name,32),XYZ(a.x,a.y,-1000),Fixed(20000),Fixed(a.radius)));
   scenes.Add(Scene(areas.Count-1,Complete(a,flag++),-1,-1,new byte[0]));Waypoint(a,a.name);
  }
  foreach(var a in actors)if(a.goal=="destroy")Waypoint(a,"Strike "+a.model);
  if(areas.Count==0)areas.Add(Join("S",Field("Base",32),XYZ(home.x,home.y,home.z),Fixed(2000)));
  Part(player,"PLAYER","F-16DES","","",1,-1,-1,-1,Program(nav.ToArray()));
  int radioProgram=Program(0x45,2,0x48,78,0x45,1,0x49,65,0xab,21,0x52,2,0x08,65,0x45,0,0x49,78,0xab,20,0x52,2,0x08,78);
  Part(home,"STRIBASE","STRIBASE","","",1,-1,radioProgram);
  int escort=Array.FindIndex(actors,a=>a.arrival==null&&a.team=="friendly"&&a.goal=="protect"&&Air(a));
  int primary=Array.FindIndex(actors,a=>a.arrival==null&&a.team=="enemy"&&Air(a));
  bool initial=actors.Any(a=>a.arrival==null&&a.team=="enemy"&&Air(a)&&a.model!="C130DES");
  bool assigned=false;
  foreach(var a in actors){
   var type=types[a.model].Split('|');bool friendly=a.team=="friendly";
   int show=Air(a)?Program(0xb6,255):-1,action=-1;
   if(Air(a)&&a.model!="C130DES"){
    if(!friendly){
     bool first=!assigned&&(a.arrival==null||!initial);
     action=Program(0xa7,(byte)(first&&escort>=0?escort+2:0));
     if(first)assigned=true;
    }
    else if(primary>=0)action=Program(0xa7,(byte)(primary+2));
   }
   int dead=a.goal=="destroy"?Complete(a,flag++):a.goal=="protect"?Program(0x52,1,0x53,0):-1;
   Part(a,type[0],a.model,type[1],type[2],friendly?1:255,show,action,dead);
  }
  // FLAGS 0/1 are success/loss, 2 gates radio, 3 onwards latch individual goals.
  var code=new List<byte>{0x45,1,0x48,70};
  for(byte i=3;i<flag;i++)code.AddRange(new byte[]{0x45,i,0x49,78});
  if(radio!=null){
   var calls=new List<byte>();
   for(int i=0;i<radio.Length;i++){
    byte goal=goalFlags[Source(new Item{arrival=radio[i]})],sent=flag++,next=(byte)(66+i);
    calls.AddRange(new byte[]{0x45,goal,0x49,next,0x45,sent,0x48,next,0x52,sent,0xab,(byte)(28+i),0x4e,78,0x08,next});
   }
   scripts[radioProgram]=Join(calls,scripts[radioProgram]);
  }
  code.AddRange(new byte[]{0x52,0,0x08,70,0xa0,5,0x46,78,0x0f,1,0x08,78});
  int tick=Program(code.ToArray()),end=Program(0x11,0,0x14,0,0x11,1,0x14,7,0x10,122,0x14,6);
  var start=Enumerable.Range(0,rows.Count).Where(i=>i<2||actors[i-2].arrival==null);
  scenes.Insert(0,Scene(-1,-1,tick,end,Join(start.Select(Word))));
  // NAME with 15 characters plus NUL halts the CD loader (9018-FFFF). INFO retains the full title.
  var b=Chunk("FORM","MISN",Chunk("VERS",Word(1280)),Chunk("INFO",title,0),Chunk("TUNE",1),
   Chunk("NAME",title.Substring(0,Math.Min(title.Length,14)),0),Chunk("FORM","WRLD",Chunk("FILE",Field(pack.Split('.')[0],8))),
   Chunk("AREA",areas),Chunk("SPOT",spots),Chunk("NUMS"),Chunk("MSGS",names),Chunk("FLAG",new byte[flag*2]),
   Chunk("CAST",roles),Chunk("PROG",scripts),Chunk("PART",rows),Chunk("TEAM",Word(0)),
   Chunk("FORM","PLAY",scenes),Chunk("LOAD",Effects.Split(' ').Select(s=>Field(s,9))),Chunk("CACH"));
  Check(b.Length<=2540);return b;
 }
 public string Brief(){
  return title+"\n"+pack.Split('.')[0]+"   /   F-16   /   "+actors.Length+" placed units\n\n"+
   String.Join("\n",points.Select(a=>"Fly through "+a.name+" ("+a.radius+" m)")
     .Concat(actors.Where(a=>a.goal!="none"&&a.arrival==null).Select(a=>(a.goal=="protect"?"Protect ":"Destroy ")+a.model+" at "+a.x+", "+a.y))
     .Concat(actors.Where(a=>a.arrival!=null).GroupBy(Source).Select(g=>
       "After "+(g.Key.name??(g.Key.model+" destroyed"))+" → "+
       String.Join(", ",g.GroupBy(a=>new {a.team,a.model,a.goal}).Select(f=>
        (f.Key.goal=="destroy"?"destroy ":f.Key.goal=="protect"?"protect ":f.Key.team+" ")+f.Count()+" × "+f.Key.model)))));
 }
}
