using System;
using System.IO;
using System.Diagnostics;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Threading.Tasks;
using Microsoft.Win32;

// The only install target is a per-user program directory. No elevation,
// executable patches or game detection. Steam and media tools are optional.
internal static class Kit {
#if PREVIEW
 internal const string Name="Strike Commander - Flight Deck Preview";
 const string Channel="Preview";
#else
 internal const string Name="Strike Commander - Flight Deck";
 const string Channel="";
#endif
 internal const string Exe="Flight Deck.exe", RemoveExe="Uninstall Flight Deck.exe";
 const string Uninstall=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\StrikeCommanderFlightDeck"+Channel;
 internal static readonly string Root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs",Name);
 internal static readonly string Desktop=Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
 internal static readonly string Programs=Environment.GetFolderPath(Environment.SpecialFolder.Programs);
 internal static readonly string Version=Assembly.GetExecutingAssembly().GetName().Version.ToString(3);
 internal static readonly string DisplayVersion=Version+(Channel==""?"":" Preview "+Assembly.GetExecutingAssembly().GetName().Version.Revision);
 internal static Stream Resource(string name){return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);}
 internal static string Read(string name){using(var r=new StreamReader(Resource(name)))return r.ReadToEnd();}
 internal static string Digest(Stream s){
  using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(s)).Replace("-","").ToLowerInvariant();
 }
 internal static Dictionary<string,string> Inventory(){
  return Read("files").Split(new[]{'\n'},StringSplitOptions.RemoveEmptyEntries)
      .ToDictionary(l=>l.Substring(65).Replace('/','\\'),l=>l.Substring(0,64),StringComparer.OrdinalIgnoreCase);
 }
 static void Require(bool ok,string text){if(!ok)throw new IOException(text);}
 internal static void Regular(string path){
  if(File.Exists(path)||Directory.Exists(path))
   Require((File.GetAttributes(path)&FileAttributes.ReparsePoint)==0,"Choose a regular folder. A link was found at "+path);
 }
 static string FileIn(string root,string relative){
  string full=Path.GetFullPath(Path.Combine(root,relative));
  Require(full.StartsWith(root+"\\",StringComparison.OrdinalIgnoreCase) && relative.IndexOf(':')<0,"Invalid package path.");
  for(string p=full;p!=root;p=Path.GetDirectoryName(p))Regular(p);
  return full;
 }
 static string Link(string where){return Path.Combine(where,Name+".lnk");}
 internal static bool OwnLink(string where,string root,bool create){
  string filename=Link(where);
  Regular(filename);
  if(!create&&!File.Exists(filename))return false;
  dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
  dynamic link=shell.CreateShortcut(filename);
  string exe=Path.Combine(root,Exe);
  if(File.Exists(filename))return String.Equals((string)link.TargetPath,exe,StringComparison.OrdinalIgnoreCase);
  link.TargetPath=exe;link.WorkingDirectory=root;link.Description=Name;link.IconLocation=exe+",0";link.Save();
  return true;
 }
 internal static void Register(string root,bool desktop){
  bool startNew=!File.Exists(Link(Programs)),deskNew=!File.Exists(Link(Desktop));
  try{
   Directory.CreateDirectory(Programs);
   Require(OwnLink(Programs,root,true),"A Start menu shortcut already points to another copy. Rename it and try again.");
   if(desktop)Require(OwnLink(Desktop,root,true),"Another desktop shortcut has that name. Untick the desktop option or rename it.");
   using(var key=Registry.CurrentUser.CreateSubKey(Uninstall)){
    WriteEntry(key,root);
   }
  }catch{
   if(startNew&&OwnLink(Programs,root,false))File.Delete(Link(Programs));
   if(desktop&&deskNew&&OwnLink(Desktop,root,false))File.Delete(Link(Desktop));
   throw;
  }
 }
 internal static void WriteEntry(RegistryKey key,string root){
    key.SetValue("DisplayName",Name);
    key.SetValue("DisplayVersion",DisplayVersion);
    key.SetValue("Publisher","Flight Deck community");
    key.SetValue("InstallLocation",root);
    key.SetValue("DisplayIcon",Path.Combine(root,Exe));
    key.SetValue("NoModify",1);key.SetValue("NoRepair",1);
    key.SetValue("UninstallString","\""+Path.Combine(root,RemoveExe)+"\"");
 }
 internal static bool Managed(string root){
  return File.Exists(Path.Combine(root,RemoveExe)) && File.Exists(Path.Combine(root,Exe));
 }
 // Only run the exact launcher recorded in this installer's inventory.
 internal static int SteamStep(bool remove,out string uri){
  uri=null;
  string launcher=Path.Combine(Root,Exe);
  if(!File.Exists(launcher))return remove?0:1;
  using(var input=File.OpenRead(launcher))if(Digest(input)!=Inventory()[Exe])return remove?0:1;
  var si=new ProcessStartInfo(launcher,remove?"--remove-steam":"--setup-steam"){WorkingDirectory=Root};
  return RunSteamHelper(si,remove,out uri);
 }
 internal static int RunSteamHelper(ProcessStartInfo si,bool remove,out string uri){
  uri=null;
  si.UseShellExecute=false;
  si.RedirectStandardOutput=!remove;
  using(var p=Process.Start(si)){
   // Removal reports only an exit code. Don't give Steam a pipe to inherit.
   if(remove){p.WaitForExit();return p.ExitCode;}
   var reply=new TaskCompletionSource<string>();
   p.OutputDataReceived+=(sender,e)=>{
    if(e.Data==null)reply.TrySetResult(null);
    else if(System.Text.RegularExpressions.Regex.IsMatch(e.Data,@"\Asteam://rungameid/[0-9]{1,20}\z"))
     reply.TrySetResult(e.Data);
   };
   p.BeginOutputReadLine();
   // A restarted Steam can keep the write end open for hours. On .NET
   // Framework parameterless WaitForExit also waits for async output EOF.
   // Wait only for the helper (including its user prompt), then give its
   // one-line reply a bounded chance to reach the callback.
   while(!p.WaitForExit(60000)){}
   if(p.ExitCode==0&&reply.Task.Wait(1000))uri=reply.Task.Result;
   return p.ExitCode;
  }
 }
 // All file names and digests come from the build, never from the destination.
 // Preserve additions and edited files on removal, including saved projects.
 internal static void RemoveFiles(string root){
  Regular(root);
  ExportTools.Remove(root);
  var dirs=new HashSet<string>();
  foreach(var item in Inventory()){
   string file=FileIn(root,item.Key);
   if(!File.Exists(file))continue;
   using(var input=File.OpenRead(file))if(Digest(input)!=item.Value)continue;
   File.Delete(file);
   for(string dir=Path.GetDirectoryName(file);dir!=root;dir=Path.GetDirectoryName(dir))dirs.Add(dir);
  }
  foreach(string dir in dirs.OrderByDescending(d=>d.Length))
   if(!Directory.EnumerateFileSystemEntries(dir).Any())Directory.Delete(dir);
 }
#if REMOVE
 [STAThread] static void Main(){
  if(!String.Equals(Assembly.GetExecutingAssembly().Location,Path.Combine(Root,RemoveExe),StringComparison.OrdinalIgnoreCase))return;
  if(System.Windows.MessageBox.Show("Remove Flight Deck "+DisplayVersion+" from this account?\n\nYour game, pilot saves and projects stay on this PC. If you added this copy to Steam, you’ll be asked about its shortcut next.","Remove Flight Deck",System.Windows.MessageBoxButton.OKCancel,System.Windows.MessageBoxImage.Question)!=System.Windows.MessageBoxResult.OK)return;
  try{
   CheckClosed(Root);
   string ignored;
   int steam=SteamStep(true,out ignored);
   if(steam==6)return;
   if(steam!=0)throw new IOException("Close Flight Deck and any Steam games, then try again. You can also remove the shortcut from Steam setup first.");
   RemoveFiles(Root);
   foreach(string dir in new[]{Desktop,Programs})if(OwnLink(dir,Root,false))File.Delete(Link(dir));
   Registry.CurrentUser.DeleteSubKey(Uninstall,false);
   // Windows locks a running EXE. Move just this small helper out of the
   // program folder and let normal temporary-file cleanup reclaim it.
   File.Move(Path.Combine(Root,RemoveExe),Path.Combine(Path.GetTempPath(),"FlightDeck-"+Guid.NewGuid().ToString("N")+".tmp"));
   if(!Directory.EnumerateFileSystemEntries(Root).Any())Directory.Delete(Root);
   System.Windows.MessageBox.Show("Flight Deck was removed. Your pilot saves are intact.",Name);
  }catch(Exception e){System.Windows.MessageBox.Show(e.Message,Name);}
 }
#endif
 static void CheckClosed(string root){
  if(File.Exists(Path.Combine(root,Exe))){
   try{using(File.Open(Path.Combine(root,Exe),FileMode.Open,FileAccess.ReadWrite,FileShare.None)){}}
   catch(IOException){throw new IOException("Close Flight Deck and finish any running flights, then try again.");}
  }
 }
#if !REMOVE
 internal static string Install(string root,bool desktop,Action<int,string> progress,Action<string,bool> register){
  Regular(root);
  bool updating=Directory.Exists(root);
  if(updating){
   Require(Managed(root),"There is already a folder here. Move it somewhere safe before installing.");
   CheckClosed(root);
  }
  var files=Inventory();
  string parent=Path.GetDirectoryName(root);
  Directory.CreateDirectory(parent);
  string work=Path.Combine(parent,".fd-"+Guid.NewGuid().ToString("N"));
  string backup=updating?root+" backup "+DateTime.Now.ToString("yyyyMMdd-HHmmss"):null;
  Directory.CreateDirectory(work);
  try{
   using(var stream=Resource("kit")){
    progress(1,"Checking the Windows package");
    Require(Digest(stream)==Read("sha"),"The setup file is incomplete. Download it again.");
    stream.Position=0;
    using(var zip=new ZipArchive(stream,ZipArchiveMode.Read)){
     int i=0,total=files.Count;
     foreach(var entry in zip.Entries){
      string prefix=Read("prefix");
      Require(entry.FullName.StartsWith(prefix,StringComparison.Ordinal),"Unexpected ZIP folder.");
      string name=entry.FullName.Substring(prefix.Length).Replace('/','\\');
      Require(files.ContainsKey(name),"Unexpected ZIP entry.");
      string path=FileIn(work,name);
      Directory.CreateDirectory(Path.GetDirectoryName(path));
      using(var output=new FileStream(path,FileMode.CreateNew,FileAccess.Write))
      using(var input=entry.Open())input.CopyTo(output);
      using(var input=File.OpenRead(path))Require(Digest(input)==files[name],"File check failed for "+name);
      files.Remove(name);
      progress(5+(++i*90)/total,name);
     }
    }
   }
   Require(files.Count==0,"Missing files in package.");
   using(var output=new FileStream(Path.Combine(work,RemoveExe),FileMode.CreateNew,FileAccess.Write))
   using(var input=Resource("uninstall"))input.CopyTo(output);
   if(updating)ExportTools.Preserve(root,work);
   progress(96,"Creating shortcuts for this Windows account");
   if(updating)Directory.Move(root,backup);
   try{
    Directory.Move(work,root);
    try{register(root,desktop);}
    catch{Directory.Move(root,work);throw;}
   }catch{if(updating&&!Directory.Exists(root))Directory.Move(backup,root);throw;}
   return backup;
  }finally{
   // Only the fresh, private staging directory created by this call.
   if(Directory.Exists(work))Directory.Delete(work,true);
  }
 }
#endif
}
