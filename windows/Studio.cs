using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using System.Text;
using System.Linq;
using System.Collections.Generic;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;
using System.Web.Script.Serialization;

// A loopback-only bridge. No filesystem paths, arbitrary URLs or commands from the browser.
internal sealed partial class StudioServer : IDisposable {
 const int block=1048576;
 readonly TcpListener socket=new TcpListener(IPAddress.Loopback,0);
 readonly string token="/"+Guid.NewGuid().ToString("N")+"/";
 readonly string disc,tree,host;
 readonly Action<StudioFlight> request;
 // Keep only a small result per launch. The browser owns the scripts and narration.
 readonly Dictionary<string,byte[]> reports=new Dictionary<string,byte[]>();
 readonly Queue<string> recent=new Queue<string>();
 string Track(StudioFlight f){
  if(f.design==null)return null;
  string id=Guid.NewGuid().ToString("N");
  lock(reports){
   if(recent.Count>=16)reports.Remove(recent.Dequeue());
   recent.Enqueue(id);reports[id]=null;
  }
  f.Report=(stage,reason)=>{
   var bytes=Encoding.UTF8.GetBytes(new JavaScriptSerializer().Serialize(new{stage,reason,report=f.Result}));
   lock(reports){if(reports.ContainsKey(id))reports[id]=bytes;}
  };
  f.Notify("confirming");return id;
 }
 readonly SemaphoreSlim workers=new SemaphoreSlim(10);
 volatile bool closed;
 public string Url {get{return "http://"+host+token;}}
 public StudioServer(string game,Action<StudioFlight> launch){
  disc=Engine.DiscPath(game);tree=Path.Combine(game,"LILTRE.TRE");request=launch;
  if(disc==null||new FileInfo(tree).Length!=8034056)throw new InvalidDataException("Select the supported CD edition in Flight Deck first.");
  socket.Start(12);host="127.0.0.1:"+((IPEndPoint)socket.LocalEndpoint).Port;
  new Thread(Accept){IsBackground=true}.Start();
 }
 public void Dispose(){closed=true;socket.Stop();ClearFilm();}
 void Accept(){
  try{
   while(!closed){
    var c=socket.AcceptTcpClient();
    if(!workers.Wait(0)){c.Close();continue;}
    ThreadPool.QueueUserWorkItem(_=>{
     try{using(c){c.ReceiveTimeout=c.SendTimeout=8000;Serve(c.GetStream());}}
     catch(Exception){}finally{workers.Release();}
    });
   }
  }catch(SocketException){}catch(ObjectDisposedException){}
 }
 static byte[] Read(Stream s,int length){
  var data=new byte[length];
  for(int i=0;i<length;){int n=s.Read(data,i,length-i);if(n==0)throw new EndOfStreamException();i+=n;}
  return data;
 }
 byte[] Chunk(string[] route){
  int index;
  if(route.Length!=2||!Int32.TryParse(route[1],out index)||index<0||index>164)return null;
  bool iso=route[0]=="iso";int size=iso?171974656:8034056,offset=block*index;
  if(offset>=size)return null;
  int len=Math.Min(block,size-offset);
  using(var s=File.OpenRead(iso?disc:tree)){
   if(!iso||s.Length==size){s.Position=offset;return Read(s,len);}
   s.Position=offset/2048*2352;
   var raw=Read(s,len/2048*2352);var data=new byte[len];
   for(int i=0;i<len/2048;i++)Buffer.BlockCopy(raw,i*2352+16,data,i*2048,2048);
   return data;
  }
 }
 static void Send(Stream s,int code,string type="text/plain",byte[] data=null){
  data=data??new byte[0];
  string headers="HTTP/1.1 "+code+(code==200?" OK":" Error")+"\r\nConnection: close\r\nCache-Control: no-store\r\n"+
   "X-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\nCross-Origin-Resource-Policy: same-origin\r\n"+
   "Content-Security-Policy: default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; media-src 'self' blob: data:; worker-src 'self' blob:\r\n"+
   "Content-Type: "+type+"\r\nContent-Length: "+data.Length+"\r\n\r\n";
  var b=Encoding.ASCII.GetBytes(headers);s.Write(b,0,b.Length);s.Write(data,0,data.Length);
 }
 void Serve(Stream s){
  var buf=new List<byte>();
  while(buf.Count<16384){
   int c=s.ReadByte();if(c<0)return;buf.Add((byte)c);int n=buf.Count;
   if(n>=4&&c==10&&buf[n-2]==13&&buf[n-3]==10&&buf[n-4]==13)break;
  }
  if(buf.Count>=16384){Send(s,400);return;}
  var lines=Encoding.ASCII.GetString(buf.ToArray()).Split(new[]{"\r\n"},StringSplitOptions.RemoveEmptyEntries);
  var h=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
  foreach(string line in lines.Skip(1)){
   int i=line.IndexOf(':');if(i<1)return;
   var name=line.Substring(0,i);if(h.ContainsKey(name))return;h[name]=line.Substring(i+1).Trim();
  }
  string[] parts=lines[0].Split(' ');
  if(parts.Length!=3||!parts[1].StartsWith(token,StringComparison.Ordinal)||!h.ContainsKey("Host")||h["Host"]!=host||closed){Send(s,404);return;}
  string file=parts[1].Substring(token.Length);
  if(parts[0]=="POST"&&file=="sortie"&&request!=null){
   int n;
   if(!h.ContainsKey("Origin")||h["Origin"]!="http://"+host||!h.ContainsKey("Content-Type")||h["Content-Type"]!="application/json"||
    h.ContainsKey("Transfer-Encoding")||!h.ContainsKey("Content-Length")||!Int32.TryParse(h["Content-Length"],out n)||n<2||n>1800000){Send(s,403);return;}
   string id;
   try{
    var flight=StudioFlight.Parse(Encoding.UTF8.GetString(Read(s,n)));if(closed)return;
    id=Track(flight);
    request(flight);
   }catch(Exception){Send(s,400);return;}
   Send(s,200,"application/json",Encoding.UTF8.GetBytes(new JavaScriptSerializer().Serialize(new{requested=true,id})));return;
  }
  if(parts[0]=="POST"){
   int n;
   if(!h.ContainsKey("Origin")||h["Origin"]!="http://"+host||
      !h.ContainsKey("Content-Type")||h["Content-Type"]!="application/octet-stream"||
      h.ContainsKey("Transfer-Encoding")||!h.ContainsKey("Content-Length")||
      !Int32.TryParse(h["Content-Length"],out n)||n<0||n>(file=="roms"?33555000:file=="mp3"?80000000:0)){
    Send(s,403);return;
   }
   ServeMedia(s,file,n);return;
  }
  if(parts[0]!="GET"){Send(s,405);return;}
  if(file=="")file="index.html";
  byte[] data=null;string mime="application/octet-stream";
  if(file.StartsWith("flight/")&&file.Length==39){
   mime="application/json";
   lock(reports){reports.TryGetValue(file.Substring(7),out data);}
  }else if(file=="media.json"){
   mime="application/json";data=Encoding.UTF8.GetBytes(new JavaScriptSerializer().Serialize(new{encoder=Encoder()!=null}));
  }else if(file=="synth.json"){
   mime="application/json";data=Encoding.UTF8.GetBytes(Roland.Info());
  }else if(file.StartsWith("synth/")){
   data=Roland.ReadPart(file);
  }else if(file.StartsWith("iso/")||file.StartsWith("tre/"))data=Chunk(file.Split('/'));
  else if(file=="info.json"||file=="missions.json"){
   mime="application/json";
   data=Encoding.UTF8.GetBytes(file=="missions.json"?new JavaScriptSerializer().Serialize(Practice.All):
     new JavaScriptSerializer().Serialize(new{canFly=request!=null}));
  }else if(file.Length<100){
   using(var f=typeof(StudioServer).Assembly.GetManifestResourceStream("Studio/"+file)){
    if(f!=null){
     data=Read(f,(int)f.Length);
     switch(Path.GetExtension(file)){
      case ".woff2":mime="font/woff2";break;
      case ".js":mime="text/javascript; charset=utf-8";break;
      case ".css":mime="text/css; charset=utf-8";break;
      case ".html":mime="text/html; charset=utf-8";break;
      case ".json":mime="application/json";break;
      case ".wasm":mime="application/wasm";break;
      case ".svg":mime="image/svg+xml";break;
     }
    }
   }
  }
  Send(s,data==null?404:200,mime,data);
 }
}

partial class Flight {
 StudioServer studio;
 string studioFolder;
 bool confirming;
 void WireStudio(){
  win.Closed+=(o,e)=>{if(studio!=null)studio.Dispose();};
  StudioLink("Studio","objects");StudioLink("Designer","designer");StudioLink("Campaigns","campaigns");
  StudioLink("Maps","maps");StudioLink("Cinema","cinema");StudioLink("Music","music");StudioLink("Workshop","workshop");
 }
 void StudioLink(string control,string section){
  var button=Get<Button>(control);
  button.Click+=async (o,e)=>{
   if(working||trusted==""||trusted!=Folder){Status("Choose a verified game folder before opening Asset Studio.",false);return;}
   string src=trusted;button.IsEnabled=false;
   try{
    if(studio==null||src!=studioFolder){
     if(studio!=null){studio.Dispose();studio=null;}
     var service=await System.Threading.Tasks.Task.Run(()=>new StudioServer(src,f=>win.Dispatcher.BeginInvoke(new Action(()=>FlyStudio(src,f)))));
     if(!win.IsVisible||src!=trusted){service.Dispose();return;}
     studio=service;studioFolder=src;
    }
    Process.Start(new ProcessStartInfo(studio.Url+"#"+section){UseShellExecute=true});
    Status("Asset Studio open in your browser. Keep Flight Deck running.",true);
   }catch(Exception ex){Error(ex);}finally{button.IsEnabled=!working;}
  };
 }
 void FlyStudio(string src,StudioFlight f){
  if(working||confirming||src!=trusted||trusted!=Folder||!win.IsVisible){f.Notify("cancelled","Flight Deck is busy or the game folder changed.");return;}
  confirming=true;
  try{
   win.WindowState=WindowState.Normal;win.Activate();
   string crew=f.callsign==null?"":"\n\nPilot   /   "+f.callsign+"      AIM-9J   "+Math.Min(2,f.stock[0])+"      AGM-65D   "+Math.Min(4,f.stock[6])+"      Mk 82   "+Math.Min(4,f.stock[3]);
   string prompt=f.design==null?"Fly "+f.code+"   /   "+f.Template.title+"?":"Fly this original mission?";
   if(f.TrackDamage)crew+=Scenery.Available?"\nAutomatic inspection uses the Flight Deck host with "+(Enhanced?"enhanced":"original")+" graphics.":"\nRecorder unavailable. Inspect your jet manually after landing.";
   if(!SteamLaunch())crew+="\n\nOutside Steam, some controller buttons and rumble may not work. Use Steam setup, then launch Flight Deck from Steam for the matching layout.";
   if(MessageBox.Show(win,prompt+"\n\n"+f.Summary+crew+
    "\n\nStudio uses a separate profile and the current input layout. Your original pilot and game saves are untouched.",
    "Flight Deck   /   Test mission",MessageBoxButton.YesNo,MessageBoxImage.Question,MessageBoxResult.No)==MessageBoxResult.Yes)
    Play(f.code,false,f);
   else f.Notify("cancelled","Test flight cancelled.");
  }finally{confirming=false;}
 }
}
