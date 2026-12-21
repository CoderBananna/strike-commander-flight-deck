using System;
using System.Linq;
using System.IO;
using System.Text;
using System.Collections.Generic;

class IntegrationTests {
 static void Check(bool b,string message){if(!b)throw new Exception(message);}
 static Dictionary<string,string> Files(string folder){
  return Directory.GetFiles(folder,"*",SearchOption.AllDirectories).ToDictionary(f=>f,f=>Engine.Hash(f));
 }
 static void Equal(Dictionary<string,string> a,Dictionary<string,string> b){
  Check(a.Count==b.Count&&a.All(x=>b.ContainsKey(x.Key)&&b[x.Key]==x.Value),"Steam file set changed.");
 }
 static void MainTest(){
  string login="\"76561197960265729\" { \"MostRecent\" \"1\" } \"76561197960265730\" { \"AccountName\" \"Pilot\" }";
  Check(SteamIntegration.LastLogin(login,"pilot")=="2","Offline login selection failed.");
  Check(SteamIntegration.LastLogin(login,null)=="1","Most recent login selection failed.");
  Check(SteamIntegration.LastLogin(login.Replace("MostRecent","Other"),"")==null,"Guessed an inactive account.");
  string root=Path.Combine(Path.GetTempPath(),"FlightDeck-"+Guid.NewGuid().ToString("N"));
  Directory.CreateDirectory(root);
  string app=Path.Combine(root,"Test pilot","Flight Deck.exe");
  Directory.CreateDirectory(Path.GetDirectoryName(app));File.WriteAllText(app,"fixture");
  string steam=Path.Combine(root,"Steam");string user="1234";
  string config=Path.Combine(steam,"userdata",user,"config");
  string settings=Path.Combine(steam,@"steamapps\common\Steam Controller Configs",user,"config");
  string shortFile=Path.Combine(config,"shortcuts.vdf");
  string cfg=Path.Combine(settings,"configset_controller_triton.vdf");
  string tmp=Path.Combine(steam,@"controller_base\templates");
  Engine.Root=Path.Combine(root,"state");
  Directory.CreateDirectory(config);Directory.CreateDirectory(settings);Directory.CreateDirectory(tmp);
  File.WriteAllText(Path.Combine(steam,"steam.exe"),"fixture");
  var start=Files(steam);
  bool running=true;
  var manager=new SteamIntegration(steam,user,app,()=>running);
  try{manager.Apply(false,null);throw new Exception("Ignored Steam process.");}catch(IOException){}
  Equal(start,Files(steam));running=false;
  manager.TestStep=n=>{if(n==5)throw new IOException("Simulated interruption");};
  try{manager.Apply(false,null);throw new Exception("Fault injection failed.");}catch(IOException){}
  Equal(start,Files(steam));manager.TestStep=null;
  manager.Apply(false,null,false,true);
  var test=new SteamShortcuts(File.ReadAllBytes(shortFile));
  Check(test.Has(SteamShortcuts.Other)&&!test.Has(SteamShortcuts.Title),"Individual shortcut choice");
  manager.Apply(false,null);
  Check(File.ReadAllText(cfg).Contains("SC_Flight_Analogue_controller_triton.vdf"),"Missing analogue layout");
  Check(File.ReadAllText(cfg).Contains("SC_Flight_10_controller_triton.vdf"),"Missing digital layout");
  var installed=Files(steam);manager.Apply(false,null);Equal(installed,Files(steam));
  manager.Apply(true,null);Equal(start,Files(steam));
  Console.WriteLine("OK  Fresh install, one then both presets, offline check, idempotence, rollback, removal");
  var file=new SteamShortcuts(null);
  file.Add("My other game",app,"",null);
  var legacy=file.Add(SteamShortcuts.Title,Path.Combine(root,"older","Flight Deck.exe"),"",null);
  file.Add(SteamShortcuts.Other,Path.Combine(root,"older","Flight Deck Analogue.exe"),"",null);
  File.WriteAllBytes(shortFile,file.Encode());
  File.WriteAllText(cfg,"\"controller_config\"\n{\n\t\"strike commander - flight deck\"\n\t{\n\t\t\"template\" \"my_custom.vdf\"\n\t}\n}\n");
  Directory.CreateDirectory(Path.Combine(config,"grid"));
  var savedGrid=Path.Combine(config,"grid",legacy.id+"p.jpg");
  File.WriteAllText(savedGrid,"hand chosen");
  var template=Path.Combine(tmp,"SC_Flight_Analogue_controller_triton.vdf");
  File.WriteAllText(template,"modified template");
  var orig=Files(steam);
  var art=SteamArt.Prepare(steam,"dummy",(i,key)=>{throw new IOException("no connection");});
  Check(art.images[3]!=null&&art.status.Contains("unavailable"),"Offline fallback");
  var mock=SteamArt.Prepare(steam,"dummy",(i,key)=>new SteamArt.Image{gridDB=true,data=art.images[3].data,ext=".png"});
  manager.Apply(false,mock);
  Check(File.ReadAllText(cfg).Contains("my_custom.vdf")&&File.ReadAllText(template)=="modified template","Modified control settings");
  Check(File.ReadAllText(savedGrid)=="hand chosen"&&!File.Exists(Path.ChangeExtension(savedGrid,"png")),"Custom grid art");
  var first=Files(steam);manager.Apply(false,mock);Equal(first,Files(steam));
  manager.Apply(true,null);Equal(orig,Files(steam));
  Console.WriteLine("OK  Upgrade and reverse, foreign shortcut, custom artwork, template collision, offline fallback and simulated remote art");
  var other=new SteamShortcuts(null);other.Add(SteamShortcuts.Title,Path.Combine(root,"other.exe"),"",null);
  File.WriteAllBytes(shortFile,other.Encode());
  try{manager.Apply(false,null);throw new Exception("Allowed shortcut conflict");}catch(IOException){}
  File.WriteAllBytes(shortFile,new byte[]{0,1,2});
  try{manager.Apply(false,null);throw new Exception("Allowed invalid file");}catch(EndOfStreamException){}
  Check(File.ReadAllBytes(shortFile).Length==3,"Invalid file lost");
  Console.WriteLine("OK  Malformed and conflicting Steam entries left in place");
  Flight.TestStartup();
  // Only the unique synthetic fixture created by this test.
  foreach(var path in Directory.GetFiles(root,"*",SearchOption.AllDirectories))File.Delete(path);
  foreach(var path in Directory.GetDirectories(root,"*",SearchOption.AllDirectories).OrderByDescending(f=>f.Length))Directory.Delete(path,false);
  Directory.Delete(root,false);
 }
 [STAThread] public static int Main(){
  try{MainTest();return 0;}catch(Exception e){Console.Error.WriteLine(e);return 1;}
 }
}

partial class Flight {
 internal static void TestStartup(){
  // An empty test profile means no DOSBox or physical controller is required.
  var app=new System.Windows.Application();
  var f=new Flight(false,"--analogue");
  if(!f.IsAnalog||f.stickProbe!=1)throw new Exception("Controller check started before the window loaded.");
  if(!f.win.Title.Contains("\u2022"))throw new Exception("Launcher title encoding is incorrect.");
  f.win.Opacity=0;f.win.ShowActivated=false;f.win.ShowInTaskbar=false;
  var poll=new System.Windows.Threading.DispatcherTimer();
  poll.Interval=TimeSpan.FromMilliseconds(40);
  bool ready=false;
  int ticks=0;
  poll.Tick+=(o,e)=>{
   if(f.stick.Contains("Connect your controller")){
    ready=true;poll.Stop();f.win.Close();
   }else if(++ticks>=200){poll.Stop();f.win.Close();}
  };
  poll.Start();app.Run(f.win);
  if(!ready)throw new Exception("Controller status did not update.");
  Console.WriteLine("OK  Analogue startup and controller probe on the WPF dispatcher");
 }
}
