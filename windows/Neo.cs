using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Collections.Generic;
using System.Text;
using System.Text.RegularExpressions;
using System.Net.Http;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

// Keep the two engines, their settings and their careers separate.
internal static class Neo {
 internal const string Project="https://github.com/remileonard/libRealSpace";
 internal static readonly string[] Apps={"neosc.exe","neosc_enhanced.exe","neosc_r4.exe"};
 internal static readonly string[] Names={"NeoSC","Enhanced","R4nkine"};
 static string Settings {get{return Path.Combine(Engine.Root,"NeoSC.json");}}
 static JavaScriptSerializer Json {get{return new JavaScriptSerializer();}}
 internal sealed class Copy {
  public string folder,version,tag,digest,source;
  public long asset;
  public int variant;
  public string[] hashes;
  internal string Program {get{return Path.Combine(folder??"",Apps[variant]);}}
  internal bool Ready {get{return !String.IsNullOrEmpty(folder)&&File.Exists(Program)&&File.Exists(Path.Combine(folder,"SC.DAT"));}}
  internal string Label {get{return asset==0?"Local copy":version;}}
 }
 internal static Copy Read(){
  if(!File.Exists(Settings))return new Copy();
  var c=Json.Deserialize<Copy>(File.ReadAllText(Settings));
  if(c==null||c.variant<0||c.variant>=Apps.Length||String.IsNullOrEmpty(c.folder)||!Path.IsPathRooted(c.folder))
    throw new InvalidDataException("Choose the NeoSC folder again.");
  return c;
 }
 internal static void Save(Copy c){
  if(!c.Ready)throw new IOException("Choose a working NeoSC installation.");
  Directory.CreateDirectory(Engine.Root);
  var tmp=Settings+"."+Guid.NewGuid().ToString("N")+".tmp";
  try{
   File.WriteAllText(tmp,Json.Serialize(c));
   if(File.Exists(Settings))File.Replace(tmp,Settings,null);else File.Move(tmp,Settings);
  }finally{if(File.Exists(tmp))File.Delete(tmp);}
 }
 internal sealed class Release {
  public string version,tag,digest,url;
  public long size,asset;
  public bool Same(Copy c){return c.asset==asset&&c.digest==digest&&c.Ready;}
 }
 internal static Release Parse(string text){
  var r=Json.Deserialize<Dictionary<string,object>>(text);
  if(!false.Equals(r["draft"])||!false.Equals(r["prerelease"]))throw new IOException("Choose a stable release.");
  var tag=(string)r["tag_name"];
  if(!Regex.IsMatch(tag,@"\A[\w.-]{1,96}\z")||tag.StartsWith("."))throw new IOException("Unrecognised NeoSC release tag.");
  var matches=new List<Release>();
  foreach(Dictionary<string,object> item in (System.Collections.IEnumerable)r["assets"]){
   var name=item["name"] as string;
   var m=Regex.Match(name??"", @"\ANeoSC[-_]v?(\d{1,5}(?:\.\d{1,5}){1,3})[-_](?:win64|windows[-_]x64)\.zip\z",RegexOptions.IgnoreCase);
   if(!m.Success)continue;
   var p=new Release{tag=tag,version=m.Groups[1].Value,url=(string)item["browser_download_url"],
      digest=item.ContainsKey("digest")?(string)item["digest"]:null,size=Convert.ToInt64(item["size"]),asset=Convert.ToInt64(item["id"])};
   if(p.url!=Project+"/releases/download/"+tag+"/"+name||p.size<1||p.size>320000000||p.asset<=0||
      !Regex.IsMatch(p.digest??"",@"\Asha256:[a-f0-9]{64}\z"))throw new IOException("Cannot verify this package. Use Rémi’s release page.");
   matches.Add(p);
  }
  if(matches.Count!=1)throw new IOException("The Windows package changed. Your copy is safe. Check Rémi’s release notes.");
  return matches[0];
 }
 static HttpClient Client(int seconds){
  var http=new HttpClient(new HttpClientHandler{UseCookies=false,AllowAutoRedirect=false});
  http.DefaultRequestHeaders.UserAgent.ParseAdd("StrikeCommanderFlightDeck/2.1.4-preview.1");
  http.Timeout=TimeSpan.FromSeconds(seconds);http.MaxResponseContentBufferSize=1048576;return http;
 }
 internal static async Task<Release> Latest(){
  using(var http=Client(15)){
   return Parse(await http.GetStringAsync("https://api.github.com/repos/remileonard/libRealSpace/releases/latest").ConfigureAwait(false));
  }
 }
 static async Task Download(Release r,string zip){
  using(var http=Client(40))
  using(var timeout=new System.Threading.CancellationTokenSource(TimeSpan.FromMinutes(4))){
   var uri=new Uri(r.url);
   for(int i=0;i<4;i++){
    if(uri.Scheme!="https"||!uri.IsDefaultPort||!(uri.Host=="github.com"||uri.Host=="release-assets.githubusercontent.com"||uri.Host=="objects.githubusercontent.com"))break;
    using(var reply=await http.GetAsync(uri,HttpCompletionOption.ResponseHeadersRead,timeout.Token).ConfigureAwait(false)){
     if((int)reply.StatusCode>=300&&(int)reply.StatusCode<400&&reply.Headers.Location!=null){uri=new Uri(uri,reply.Headers.Location);continue;}
     reply.EnsureSuccessStatusCode();
     long count=0;var buffer=new byte[81920];int n;
     using(var f=new FileStream(zip,FileMode.CreateNew,FileAccess.Write))
     using(var input=await reply.Content.ReadAsStreamAsync().ConfigureAwait(false)){
      while((n=await input.ReadAsync(buffer,0,buffer.Length,timeout.Token).ConfigureAwait(false))!=0){
       if((count+=n)>r.size)throw new IOException("Unexpected NeoSC download size.");f.Write(buffer,0,n);
      }
     }
     if(count!=r.size)throw new IOException("Incomplete download. Please retry.");return;
    }
   }
   throw new IOException("Unexpected GitHub download location.");
  }
 }
 internal static void Extract(string zip,string dir){
  using(var z=ZipFile.OpenRead(zip)){
   var launch=z.Entries.Where(e=>e.Name.Equals(Apps[0],StringComparison.OrdinalIgnoreCase)).ToArray();
   if(launch.Length!=1||z.Entries.Count>12000)throw new IOException("NeoSC package layout changed.");
   string prefix=launch[0].FullName.Substring(0,launch[0].FullName.Length-launch[0].Name.Length);
   long total=0;
   foreach(var e in z.Entries){
    if(!e.FullName.StartsWith(prefix,StringComparison.Ordinal))throw new IOException("Unexpected archive root.");
    var rel=e.FullName.Substring(prefix.Length);
    if(rel.Length==0)continue;
    if(rel.TrimEnd('/').Split('/').Any(x=>x.Length==0||x.EndsWith(".")||x.EndsWith(" ")||x.IndexOfAny(Path.GetInvalidFileNameChars())>=0||
       Regex.IsMatch(x,@"^(con|prn|nul|aux|com\d|lpt\d)(\.|$)",RegexOptions.IgnoreCase))||
       rel.Equals("SC.DAT",StringComparison.OrdinalIgnoreCase)||(total+=e.Length)>1200000000||e.Length>400000000)
       throw new IOException("Unexpected file in the NeoSC package.");
    string path=Path.GetFullPath(Path.Combine(dir,rel));
    if(!path.StartsWith(Path.GetFullPath(dir)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new IOException("Invalid archive path.");
    if(rel.EndsWith("/"))continue;
    Directory.CreateDirectory(Path.GetDirectoryName(path));
    using(var src=e.Open())using(var dst=new FileStream(path,FileMode.CreateNew,FileAccess.Write)){
     byte[] buf=new byte[65536];int n;
     while((n=src.Read(buf,0,buf.Length))>0){if(dst.Length+n>e.Length)throw new InvalidDataException("Invalid file size.");dst.Write(buf,0,n);}
     if(dst.Length!=e.Length)throw new InvalidDataException("Incomplete file.");
    }
   }
  }
  if(!File.Exists(Path.Combine(dir,Apps[0]))||!Directory.Exists(Path.Combine(dir,"assets"))||!File.Exists(Path.Combine(dir,"SDL2.dll")))
    throw new IOException("The engine layout changed. Use the release page to review it.");
 }
 static string Raw(string game){
  string disc=Engine.DiscPath(game);
  if(disc==null||new FileInfo(disc).Length!=197502144)throw new IOException("Choose an original Steam or GOG CD installation in Settings. NeoSC needs its raw disc image.");
  return disc;
 }
 static string[] Fingerprints(string dir){return Apps.Select(n=>Path.Combine(dir,n)).Select(n=>File.Exists(n)?Engine.Hash(n):null).ToArray();}
 internal static Copy Locate(string dir,string game,int prefer,bool pair){
  dir=Path.GetFullPath(dir);
  var hashes=Fingerprints(dir);
  int variant=hashes[prefer]!=null?prefer:Array.FindIndex(hashes,x=>x!=null);
  if(variant<0||!Directory.Exists(Path.Combine(dir,"assets")))throw new IOException("Select a NeoSC folder containing its executable and assets.");
  string target=Path.Combine(dir,"SC.DAT");
  if(!File.Exists(target)){
   if(!pair)throw new IOException("This copy needs SC.DAT. Pair your game first.");
   var raw=Raw(game);var stage=target+"."+Guid.NewGuid().ToString("N");
   try{File.Copy(raw,stage);if(Engine.Raw!=Engine.Hash(stage))throw new IOException("The source disc changed.");File.Move(stage,target);}
   finally{if(File.Exists(stage))File.Delete(stage);}
  }
  if(new FileInfo(target).Length!=197502144||Engine.Hash(target)!=Engine.Raw)throw new IOException("SC.DAT does not match the supported CD. Kept the existing file.");
  var c=new Copy{folder=dir,variant=variant,hashes=hashes,source="Original CD"};
  var marker=Path.Combine(dir,"FlightDeck-release.json");
  if(File.Exists(marker)){
   var old=Json.Deserialize<Copy>(File.ReadAllText(marker));
   if(old!=null&&old.hashes!=null&&old.hashes.SequenceEqual(hashes)){old.folder=dir;old.variant=variant;return old;}
  }
  return c;
 }
 internal static async Task<Copy> Install(Release r,string parent,string game,Copy before,Action<string> note,string localZip=null){
  if(!Environment.Is64BitOperatingSystem)throw new IOException("This release requires Windows x64.");
  var basePath=Path.GetFullPath(parent);
  Directory.CreateDirectory(basePath);
  var scratch=Path.Combine(basePath,".neo-"+Guid.NewGuid().ToString("N"));
  var final=Path.Combine(basePath,"NeoSC-"+r.version+"-"+r.asset);
  if(Directory.Exists(final))throw new IOException("This version already has a folder here. Use Locate to open it.");
  var zip=Path.Combine(scratch,"release.zip");var dir=Path.Combine(scratch,"game");
  Directory.CreateDirectory(dir);
  try{
   note("Checking your original CD…");var raw=Raw(game);
   if(localZip==null){note("Downloading NeoSC "+r.version+" from Rémi’s GitHub release…");await Download(r,zip).ConfigureAwait(false);}
   else File.Copy(localZip,zip);
   note("Checking the download and preparing a separate copy…");
   if(new FileInfo(zip).Length!=r.size||"sha256:"+Engine.Hash(zip)!=r.digest)throw new IOException("The download did not match GitHub’s checksum.");
   Extract(zip,dir);File.Copy(raw,Path.Combine(dir,"SC.DAT"));
   var cfg=Path.Combine(dir,"assets","config.ini");
   if(!File.Exists(cfg)){
    string template=Path.Combine(dir,"config.ini");
    if(!File.Exists(template))throw new IOException("Configuration layout changed. Review the release first.");
    File.WriteAllText(cfg,Regex.Replace(File.ReadAllText(template),@"(?m)^midi_music\s*=\s*3[ \t]*\r?$","midi_music = 0"),new UTF8Encoding(false));
   }
   var c=Locate(dir,game,before.variant,false);c.version=r.version;c.asset=r.asset;c.tag=r.tag;c.digest=r.digest;
   c.source=File.Exists(Path.Combine(game,"goggame-1207659195.info"))?"GOG":"Steam / CD";
   c.folder=final;
   File.WriteAllText(Path.Combine(dir,"FlightDeck-release.json"),Json.Serialize(c));
   Directory.Move(dir,final);
   return c;
  }finally{if(Directory.Exists(scratch))Directory.Delete(scratch,true);}
 }
 internal static ProcessStartInfo Start(Copy c){
  if(!c.Ready||c.hashes==null||c.hashes.Length!=Apps.Length||Engine.Hash(c.Program)!=c.hashes[c.variant])
    throw new IOException("NeoSC moved or changed. Choose Locate and review the installation again.");
  if(Engine.Hash(Path.Combine(c.folder,"SC.DAT"))!=Engine.Raw)throw new IOException("SC.DAT has changed. Check the original CD.");
  return new ProcessStartInfo(c.Program){WorkingDirectory=c.folder,UseShellExecute=false};
 }
 internal static int Direct(){
  using(var game=Process.Start(Start(Read()))){game.WaitForExit();return game.ExitCode;}
 }
}
