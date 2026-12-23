using System;
using System.IO;
using System.Collections.Generic;
using System.IO.Compression;
using System.Linq;
using Microsoft.Win32;

static class Bonus {
 static readonly string[] Archives={"strike_commander_strat_guide.zip","strike_commander_bibliography.zip"};
 static readonly string[] Papers={"Strike Commander - Strategy Guide.pdf","Strike Commander Chris Roberts - Bibliography.PDF"};
 static readonly long[] Sizes={113592221,20871};
 static readonly string[] Sha={"0c4e29330a9970bb1a412e32d68cc9ed9a2567f781e510205b6e041db29250a7","8ee4457bcf892f105a6f631ba452f86d357af8707462f1c5df0381cf6a160ab2"};
 const string GameId="1207659195";
 internal static string ReadGamePath(Func<string,string,string> read){
  // Inno 5.6.2 build 52095603012859874: PATH and per-game GOG product key.
  // Try both views explicitly, even when Flight Deck runs with a 32-bit CLR.
  foreach(var item in new[]{
    new[]{@"GOG.com\Games\"+GameId,"path"},
    new[]{@"Microsoft\Windows\CurrentVersion\Uninstall\"+GameId+"_is1","InstallLocation"},
    new[]{@"Microsoft\Windows\CurrentVersion\Uninstall\"+GameId,"InstallLocation"}}){
   try{
    var raw=read(item[0],item[1]);if(String.IsNullOrWhiteSpace(raw))continue;
    var path=Environment.ExpandEnvironmentVariables(raw.Trim().Trim('"'));
    if(path.Length<3||path[1]!=':'||(path[2]!='\\'&&path[2]!='/')||!Char.IsLetter(path[0]))continue;
    if(File.Exists(Path.Combine(path,"STRIKE.EXE")))return Path.GetFullPath(path);
   }catch(ArgumentException){}catch(NotSupportedException){}catch(IOException){}
  }
  return "";
 }
 public static string Gog(){
  foreach(var hive in new[]{RegistryHive.LocalMachine,RegistryHive.CurrentUser})
   foreach(var view in new[]{RegistryView.Registry32,RegistryView.Registry64}){
    if(view==RegistryView.Registry64&&!Environment.Is64BitOperatingSystem)continue;
    try{
     using(var root=RegistryKey.OpenBaseKey(hive,view)){
      var found=ReadGamePath((k,v)=>{using(var key=root.OpenSubKey(@"SOFTWARE\"+k))return key==null?null:key.GetValue(v) as string;});
      if(found.Length>0)return found;
     }
    }catch(System.Security.SecurityException){}catch(UnauthorizedAccessException){}catch(IOException){}
   }
  foreach(var root in new[]{@"C:\GOG Games",Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),@"GOG Galaxy\Games")})
   foreach(var sub in new[]{"Strike Commander","Strike Commander CD-ROM Edition"}){
    var path=Path.Combine(root,sub);
    if(File.Exists(Path.Combine(path,"STRIKE.EXE")))return path;
   }
  return "";
 }
 static string Downloads(){
  try{
   string d=Registry.GetValue(@"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders","{374DE290-123F-4565-9164-39C4925E467B}",null) as string;
   if(!String.IsNullOrWhiteSpace(d))return Environment.ExpandEnvironmentVariables(d);
  }catch{}
  return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),"Downloads");
 }
 public static string[] Find(string game){
  var matches=new string[2];
  foreach(var root in new[]{game,Gog(),Downloads(),Path.Combine(Engine.Root,"Bonus books")}.Distinct(StringComparer.OrdinalIgnoreCase)){
   if(String.IsNullOrEmpty(root)||!Directory.Exists(root))continue;
   foreach(string sub in new[]{"","Extras","Bonus","Bonus Content","Docs","Manuals","strike_commander_strategy_guide","strike_commander_bibliography"}){
    var dir=Path.Combine(root,sub);if(!Directory.Exists(dir))continue;
    for(int i=0;i<2;i++)if(matches[i]==null){
     foreach(string name in new[]{Papers[i],Archives[i]}){
      var file=Path.Combine(dir,name);if(File.Exists(file)){matches[i]=file;break;}
     }
    }
   }
  }
  return matches;
 }
 public static string Extract(string file,int index){
  if(String.Equals(Path.GetExtension(file),".pdf",StringComparison.OrdinalIgnoreCase))return file;
  string folder=Path.Combine(Engine.Root,"Bonus books");Directory.CreateDirectory(folder);
  string target=Path.Combine(folder,Papers[index]);
  if(File.Exists(target)&&Engine.Hash(target).Equals(Sha[index],StringComparison.OrdinalIgnoreCase))return target;
  string temp=Path.Combine(folder,Guid.NewGuid().ToString("N")+".tmp");
  try{
   using(var archive=ZipFile.OpenRead(file)){
    var entry=archive.Entries.SingleOrDefault(e=>String.Equals(e.Name,Papers[index],StringComparison.OrdinalIgnoreCase));
    if(entry==null||entry.Length!=Sizes[index])throw new InvalidDataException("Unexpected bonus archive. Extract your PDF manually into Extras.");
    using(var input=entry.Open())using(var output=File.Open(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
     byte[] data=new byte[65536];int n;
     while((n=input.Read(data,0,data.Length))>0){
      if(output.Length+n>Sizes[index])throw new InvalidDataException("Bonus document too large.");
      output.Write(data,0,n);
     }
    }
   }
   if(!Engine.Hash(temp).Equals(Sha[index],StringComparison.OrdinalIgnoreCase))throw new InvalidDataException("This bonus PDF differs from the verified GOG download. Extract it manually into Extras.");
   if(File.Exists(target))throw new IOException("A different bonus book already exists. Open your extracted PDF directly.");
   File.Move(temp,target);return target;
  }finally{if(File.Exists(temp))File.Delete(temp);}
 }
}
