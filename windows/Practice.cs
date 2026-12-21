using System;
using System.IO;
using System.Linq;
using System.Diagnostics;
using System.Text;

static class Practice {
 public static readonly string[] Codes = {"1A","1B","10C","12B","14B","15A"};
 public static readonly string[] Titles = {"C-130 escort","Ground strike","Rhode Island","Su-27 intercept","MiG-29 encounter","Final sortie"};
 public const string PilotHash="b7735d241116d87e3c46fe539faed4200a28e8f267e93e197db2869da8721cbe";
 static byte[] Asset(string name){using(var f=Engine.Resource(name))using(var m=new MemoryStream()){f.CopyTo(m);return m.ToArray();}}
 static void Write(string p,byte[] data) {
  if(File.Exists(p) && (File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0)throw new IOException("Unexpected link in the practice folder.");
  File.WriteAllBytes(p,data);
 }
 public static byte[] AI(byte[] data) {
  using(var r=new BinaryReader(Engine.Resource("moves.bin"))){
   while(r.BaseStream.Position<r.BaseStream.Length){
    int offset=r.ReadInt32(),size=r.ReadUInt16();
    for(int i=0;i<size;i++)data[offset+i]^=r.ReadByte();
   }
  }
  if(Engine.Hash(data)!=PilotHash)throw new IOException("Manoeuvre test did not verify.");
  return data;
 }
 public static void Manual(bool show){
  string dir=Path.Combine(Engine.Root,"Reference 1.2");
  Directory.CreateDirectory(dir);
  foreach(string name in new[]{"StrikeCommander.png","Manual.html","Controls.html","Campaign comparison.html","Campaign shots.csv"})
   Write(Path.Combine(dir,name),Asset(name));
  if(show)Process.Start(new ProcessStartInfo(Path.Combine(dir,"Manual.html")){UseShellExecute=true});
 }
 public static void Cards(bool print,bool analogue){
  string dir=Path.Combine(Engine.Root,"Reference 1.2");
  Directory.CreateDirectory(dir);
  string file=Path.Combine(dir,(analogue?"Analogue":"Digital")+(print?" print":" controls")+".html");
  string html=Encoding.UTF8.GetString(Asset("Controls.html")).Replace("/*INITIAL*/","$('scheme').value='"+(analogue?"analog":"keys")+"';draw();"+(print?"setTimeout(()=>window.print(),360);":""));
  Write(file,Encoding.UTF8.GetBytes(html));
  Process.Start(new ProcessStartInfo(file){UseShellExecute=true});
 }
 public static string Configure(string code,bool trial,bool analogue){
  string work=Engine.Profile;
  string cfg=Path.Combine(work,analogue?"FlightAnalog.conf":"Flight.conf");
  string boot=File.ReadAllText(cfg);
  if(!boot.Contains("sccd.exe"))throw new IOException("Unexpected startup configuration.");
  string path=Path.Combine(work,"SCCD.EXE");
  if(Engine.Hash(path)!="5dbfe18c528f51b9b1b0c989c1578cb297ba56c64038be7ca9d903dd88e93d01")throw new IOException("This CD loader is unsupported.");
  var loader=File.ReadAllBytes(path);
  string start="sccd.exe";
  if(code!=null){
   if(!Codes.Contains(code))throw new IOException("Unsupported mission.");
   string sub=Path.Combine(work,"DRILL12");
   if(Directory.Exists(sub)&&((File.GetAttributes(sub)&FileAttributes.ReparsePoint)!=0||!File.Exists(Path.Combine(sub,"FD12.TAG"))))throw new IOException("Unexpected DRILL12 directory. Preserve it and use a clean profile.");
   Directory.CreateDirectory(sub);
   Write(Path.Combine(sub,"FD12.TAG"),Encoding.ASCII.GetBytes("Flight Deck practice"));
   foreach(string f in new[]{"SC.CFG","JEMM.OVL","LILTRE.TRE","OPTDFLT.CFG","F1.DAT","SCTO1.CFG"})
     if(File.Exists(Path.Combine(work,f)))Write(Path.Combine(sub,f),File.ReadAllBytes(Path.Combine(work,f)));
   string[] worlds={"MAURITAN","RHODEI","ANDMAL2","TURKEY"};
   int[] offsets={40441856,43720704,4448256,90593280}, sizes={514955,493137,553538,503320};
   using(var r=new BinaryReader(File.OpenRead(Path.Combine(work,boot.Contains("FLOPPY.ISO")?"FLOPPY.ISO":"CD.ISO")))){
    for(int i=0;i<worlds.Length;i++){
     r.BaseStream.Position=offsets[i];var data=r.ReadBytes(sizes[i]);if(data.Length!=sizes[i])throw new IOException("Terrain read failed.");
     Write(Path.Combine(sub,worlds[i]+".PAK"),data);
    }
   }
   var game=File.ReadAllBytes(Path.Combine(work,"STRIKE.EXE"));
   Write(Path.Combine(sub,"STRIKE.EXE"),trial?AI(game):game);
   loader[0x9c8]=0xe9;loader[0x9c9]=0xfd;loader[0x9ca]=0;loader[0xad7]=0xd2;loader[0xad8]=1;
   Write(Path.Combine(sub,"SORTIE.EXE"),loader);
   Write(Path.Combine(sub,"OP2MISN.IFF"),Asset(code+".INV"));
   start="cd DRILL12\r\nsortie.exe";
   Controls();
  } else if(trial){
   // The experimental campaign route is opt-in and uses the existing local pilot.
   Write(Path.Combine(work,"TURN12.EXE"),AI(File.ReadAllBytes(Path.Combine(work,"STRIKE.EXE"))));
   Encoding.ASCII.GetBytes("turn12.exe").CopyTo(loader,0x1096);
   Write(Path.Combine(work,"AI12.EXE"),loader);start="ai12.exe";
  }
  string file=Path.Combine(work,"FD12.conf");
  Write(file,Encoding.ASCII.GetBytes(boot.Replace("sccd.exe",start)));
  return file;
 }
 public static void Controls(){
  foreach(string file in new[]{"OPTIONS.CFG","JOYA.DAT","JOYB.DAT"}){
   string src=Path.Combine(Engine.Profile,file),dst=Path.Combine(Engine.Profile,"DRILL12",file);
   if(File.Exists(src))Write(dst,File.ReadAllBytes(src));
   else if(file=="OPTIONS.CFG")throw new IOException("Missing OPTIONS.CFG");
  }
 }
}
