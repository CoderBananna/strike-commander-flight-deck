using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Reflection;
using System.Security.Cryptography;
using Microsoft.Win32;

static class Engine {
 public static string Root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Strike Commander Missile Fix");
 // Preview and stable must never claim each other's non-Steam shortcut.
 // The executable opts in once, before the first SteamIntegration is created.
 internal static bool Preview;
 internal static void UsePreview(){
  if(Preview)return;
  Root=Path.Combine(Root,"Roland Preview 2.1.4");
  Preview=true;
 }
 public static bool Studio;
 public static string Profile {get{return Path.Combine(Root,Studio?"Studio flights":"Flight Deck 1");}}
 public static string Here=AppDomain.CurrentDomain.BaseDirectory;
 public static string Prefs {get{return Path.Combine(Root,"flight-deck-v1.txt");}}
 public const string Stock="883270cd0038fe571376202233b8abf5efb77889e27f4f0caf97dfab7e529cb5";
 public const string Final="a29d8fbcac61436eb4b67b430886122db74cb63568790f99aa4b49d0c05d7c7f";
 internal const string Raw="f917f6b79a906fbf187155eaa906f5cb5818551bab2c50c771f2f3ebf3eeab5e";
 internal const string Cooked="bcdbf5aae1bf1cb29c84434b3fb5fa7f8f6304bc6c2a02293638938ef820852d";
 const string Hard="53ce4b9ad861f50fe16b90a014995f5fba268ea622f29225b1d0c92da34189ec";
 const string Easy="c16e55df4680367579c901d0e39180fa8e0b6dc5763e2a45f6c929e5d8b31365";
 static string Hex(byte[] v){return BitConverter.ToString(v).Replace("-","").ToLowerInvariant();}
 public static string Hash(string path){using(var f=File.OpenRead(path)) using(var h=SHA256.Create())return Hex(h.ComputeHash(f));}
 public static string Hash(byte[] arr){using(var h=SHA256.Create())return Hex(h.ComputeHash(arr));}
 public static Stream Resource(string key){return Assembly.GetExecutingAssembly().GetManifestResourceStream(key);}
 public static string Read(string f){return File.ReadAllText(f,Encoding.Default);}
 static string Unescape(string p){return p.Replace(@"\\",@"\");}
 public static IEnumerable<string> FindSteam(){
  var bases=new List<string>();
  foreach(var key in new[]{"HKEY_CURRENT_USER\\Software\\Valve\\Steam","HKEY_LOCAL_MACHINE\\SOFTWARE\\WOW6432Node\\Valve\\Steam","HKEY_LOCAL_MACHINE\\SOFTWARE\\Valve\\Steam"}){
   try{var s=Registry.GetValue(key,key.Contains("CURRENT_USER")?"SteamPath":"InstallPath","") as string;if(!String.IsNullOrWhiteSpace(s))bases.Add(s.Replace('/','\\'));}catch{}
  }
  bases.Add(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),"Steam"));
  var all=new List<string>(bases);
  foreach(var dir in bases.Distinct(StringComparer.OrdinalIgnoreCase)){
   try{var vdf=File.ReadAllText(Path.Combine(dir,"steamapps","libraryfolders.vdf"));
    foreach(Match m in Regex.Matches(vdf,"\"(?:path|[0-9]+)\"\\s+\"([A-Za-z]:[^\"]+)\"",RegexOptions.IgnoreCase))all.Add(Unescape(m.Groups[1].Value));
   }catch{}
  }
  foreach(var dir in all.Distinct(StringComparer.OrdinalIgnoreCase)){
   string target=null;
   try{
    string apps=Path.Combine(dir,"steamapps"),app=Path.Combine(apps,"appmanifest_3067110.acf"),sub="Strike Commander";
    if(File.Exists(app)){var m=Regex.Match(File.ReadAllText(app),"\"installdir\"\\s+\"([^\"]+)\"",RegexOptions.IgnoreCase);
     if(m.Success && m.Groups[1].Value.IndexOfAny(Path.GetInvalidFileNameChars())<0)sub=m.Groups[1].Value;}
    target=Path.GetFullPath(Path.Combine(apps,"common",sub));
   }catch{}
   if(target!=null&&File.Exists(Path.Combine(target,"STRIKE.EXE")))yield return target;
  }
 }
 public static string[] Settings(){
  try{var lines=File.ReadAllLines(Prefs);if(lines.Length>=2)return lines;}catch{}
  return new[]{"","CD"};
 }
 public static void Save(string path,bool floppy){
  Directory.CreateDirectory(Root);
  var temp=Prefs+"."+Guid.NewGuid().ToString("N");
  File.WriteAllLines(temp,new[]{path,floppy?"Floppy":"CD"});
  if(File.Exists(Prefs))File.Replace(temp,Prefs,null);else File.Move(temp,Prefs);
 }
 public static string[] Books(string path){
  string[] f=new string[4];
  foreach(var dir in new[]{"Extras","","Manuals","Docs","Bonus","Bonus Content"}){
   try{var folder=Path.Combine(path,dir);if(String.IsNullOrEmpty(path)||!Directory.Exists(folder))continue;
    foreach(var p in Directory.GetFiles(folder,"*.pdf").OrderBy(x=>x.Length)){
     if(!Path.GetExtension(p).Equals(".pdf",StringComparison.OrdinalIgnoreCase))continue;
     var nm=Regex.Replace(Path.GetFileNameWithoutExtension(p).ToLowerInvariant(),"[^a-z0-9]","");
     int i=nm.Contains("tactical")||nm.Contains("tomanual")?2:nm.Contains("playtest")?3:nm.Contains("reference")||nm.Contains("refcard")||nm.Contains("quickref")?1:nm.Contains("manual")?0:-1;
     if(i>=0 && f[i]==null)f[i]=p;
    }
   }catch{}
  }
  return f;
 }
 public static string DiscPath(string p){
  foreach(string n in new[]{"SC.dat","SC.iso","game.gog","game.dat","STRIKE.iso","SC.bin"}){
   string a=Path.Combine(p,n); if(!File.Exists(a))continue;
   long len=new FileInfo(a).Length;
   if((len==197502144 && Hash(a)==Raw)||(len==171974656 && Hash(a)==Cooked))return a;
  }
  return null;
 }
 static readonly string[] Files={ "SCCD.EXE","JEMM.OVL","LILTRE.TRE","MENU.EXE","OPTTEST.EXE","TOPTTST1.EXE","SC.CFG","SCTO1.CFG","dosboxSC.conf",@"DOSBOX\DOSBox.exe",@"DOSBOX\SDL.dll",@"DOSBOX\SDL_net.dll"};
 static readonly string[] Optional={"F1.DAT","INSTALL.EXE","MAURITAN.PAK","MKTERR.EXE","OPTDFLT.CFG","OPTIONS.CFG","README.TXT"};
 public static string Check(string p){
  try{
   if(String.IsNullOrWhiteSpace(p)||!Directory.Exists(p))return "Choose your Strike Commander folder or use Import original CD.";
   var exe=Path.Combine(p,"STRIKE.EXE");
   if(!File.Exists(exe))return "Choose the folder containing STRIKE.EXE.";
   if(new FileInfo(exe).Length!=745920 || Hash(exe)!=Stock)return "Unrecognised STRIKE.EXE. Choose an unmodified CD installation or use Import original CD.";
   foreach(var s in Files)if(!File.Exists(Path.Combine(p,s)))return "Missing "+s+". Choose the installed game folder or use Import original CD.";
   if(DiscPath(p)==null)return "Unrecognised game disc. Check your game folder or use Import original CD.";
   if(Inside(Profile,p)||Inside(p,Profile))return "Select the original game folder outside this profile.";
   return null;
  }catch(Exception e){return e.Message;}
 }
 static bool Inside(string x,string y){return (Path.GetFullPath(x).TrimEnd('\\')+"\\").StartsWith(Path.GetFullPath(y).TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase);}
 static int Word(byte[] b,int i){return b[i]+(b[i+1]<<8);}
 static void Put(byte[] b,int i,int val){b[i]=(byte)val;b[i+1]=(byte)(val>>8);}
 static byte[] Build(string folder){
  byte[] b=File.ReadAllBytes(Path.Combine(folder,"STRIKE.EXE"));
  if(Hash(b)!=Stock)throw new InvalidDataException("The game changed during verification.");
  int j=62;
  for(int i=62;i<62+7524*4;i+=4){
   int o=Word(b,i),s=Word(b,i+2),k=0x8200+o+16*s;
   switch(k){case 0x41e54:case 0x46ed8:case 0x48274:case 0x48a82:case 0x48b55:case 0xe27f:continue;}
   Put(b,k,Word(b,k)+160);Put(b,j,o);Put(b,j+2,s+160);j+=4;
  }
  if(j!=0x75b6)throw new InvalidDataException("Unexpected DOS relocation table.");
  using(var r=new BinaryReader(Resource("changes.bin"))){
   while(r.BaseStream.Position<r.BaseStream.Length){
    int begin=r.ReadInt32(),count=r.ReadUInt16();
    for(int i=0;i<count;i++)b[begin+i]^=r.ReadByte();
   }
  }
  if(Hash(b)!=Final)throw new InvalidDataException("Patched executable did not verify.");
  return b;
 }
 static void Saves(string src,string dst,bool state){
  if(!Directory.Exists(src))return;
  foreach(var p in Directory.GetFiles(src)){
   string name=Path.GetFileName(p),ext=Path.GetExtension(p).ToUpperInvariant();
   if(ext==".SAV"||ext==".TO1"||(state&&new[]{"GENSAVE.TMP","TMPSAV.TMP","MISN2OP.IFF","OP2MISN.IFF"}.Contains(name.ToUpperInvariant())))
     File.Copy(p,Path.Combine(dst,name),true);
  }
 }
 internal static void Disc(string p,string where,bool floppy){
  string path=Path.Combine(where,floppy?"FLOPPY.ISO":"CD.ISO"),expected=floppy?Hard:Easy;
  if(File.Exists(path)){
   if(Hash(path)!=expected)throw new InvalidDataException("Profile image changed. Back up your profile before rebuilding it.");
   return;
  }
  var src=DiscPath(p);if(src==null)throw new InvalidDataException("Original disc could not be verified.");
  byte[] data=new byte[171974656];
  using(var f=File.OpenRead(src)){
   if(f.Length==197502144){
    var sector=new byte[2352];
    for(int i=0;i<83972;i++){
     if(f.Read(sector,0,2352)!=2352||sector[15]!=1)throw new InvalidDataException("Disc read failed.");
     Buffer.BlockCopy(sector,16,data,2048*i,2048);
    }
   }else{using(var br=new BinaryReader(f))data=br.ReadBytes(data.Length);}
  }
  if(Hash(data)!=Cooked)throw new InvalidDataException("Unexpected data track.");
  for(int i=0;i<(floppy?9:8);i++){
   int pos=6189103+i*62;
   Buffer.BlockCopy(data,pos,data,pos+8,8);Array.Clear(data,pos,8);
  }
  string tmp=path+"."+Guid.NewGuid().ToString("N");
  try{File.WriteAllBytes(tmp,data);if(Hash(tmp)!=expected)throw new InvalidDataException("Disc verification failed.");File.Move(tmp,path);}
  finally{if(File.Exists(tmp))File.Delete(tmp);}
 }
 public static string Prepare(string source,bool floppy,bool steamGL=false){
  string p=Path.GetFullPath(source);string err=Check(p);
  if(err!=null)throw new InvalidDataException(err);
  Directory.CreateDirectory(Root);
  if(!Directory.Exists(Profile)){
   string stage=Path.Combine(Root,"staging-"+Guid.NewGuid().ToString("N"));
   Directory.CreateDirectory(Path.Combine(stage,"DOSBOX"));
   foreach(string f in Files.Concat(Optional))if(File.Exists(Path.Combine(p,f)))File.Copy(Path.Combine(p,f),Path.Combine(stage,f));
   File.WriteAllBytes(Path.Combine(stage,"STRIKE.EXE"),Build(p));
   if(!Studio){
    Saves(p,stage,true);Saves(Path.Combine(p,"cloud_saves"),stage,false);
    foreach(string mode in new[]{"Late Campaign","Seeker","Sidewinder","Airframes"}){
     string prev=Path.Combine(Root,mode);
     if(Directory.Exists(prev)){Saves(prev,stage,true);break;}
    }
   }
   Disc(p,stage,floppy);
   File.WriteAllText(Path.Combine(stage,"flight-deck.version"),Final);
   Directory.Move(stage,Profile);
  }
  if(!File.Exists(Path.Combine(Profile,"flight-deck.version"))||File.ReadAllText(Path.Combine(Profile,"flight-deck.version"))!=Final||Hash(Path.Combine(Profile,"STRIKE.EXE"))!=Final)
   throw new InvalidDataException("Existing profile is different. Back it up and rename its folder to start a fresh profile.");
  foreach(string file in Files.Where(f=>f.StartsWith("DOSBOX")||f.EndsWith(".EXE")||f.EndsWith(".OVL")||f=="dosboxSC.conf"||f=="LILTRE.TRE"))
   if(Hash(Path.Combine(Profile,file))!=Hash(Path.Combine(p,file)) &&
      !(file=="dosboxSC.conf" && OriginalCD.StandardConfig(Path.Combine(Profile,file)) && OriginalCD.StandardConfig(Path.Combine(p,file))))throw new InvalidDataException("The profile copy of "+file+" differs from the source. Check your installation.");
  Disc(p,Profile,floppy);
  string cfg=Path.Combine(Profile,"Flight.conf");
  // Override only the generated session config. Keep the installed dosboxSC.conf intact.
  string[] display=steamGL?new[]{"[sdl]","output=opengl"}:new string[0];
  string[] boot={"[cpu]","cycles=fixed 26500","[ipx]","ipx=false","[autoexec]","@echo off","mount c \"..\"","imgmount d -t iso -fs iso \"..\\"+(floppy?"FLOPPY":"CD")+".ISO\"","c:","sccd.exe","exit"};
  string[] keys={"[joystick]","joysticktype=none"};
  string[] stick={"[sdl]","mapperfile=analogue.map","[joystick]","joysticktype=2axis","timed=false","autofire=false","swap34=false","buttonwrap=false"};
  File.WriteAllLines(cfg,display.Concat(keys).Concat(boot),Encoding.ASCII);
  cfg=Path.Combine(Profile,"FlightAnalog.conf");
  File.WriteAllLines(cfg,display.Concat(stick).Concat(boot),Encoding.ASCII);
  return Path.Combine(Profile,@"DOSBOX\DOSBox.exe");
 }
}
