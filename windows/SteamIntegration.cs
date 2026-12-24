using System;
using System.Linq;
using System.IO;
using System.Diagnostics;
using System.Collections.Generic;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using Microsoft.Win32;

internal sealed class SteamIntegration {
 public sealed class State {
  public List<SteamShortcuts.Entry> entries=new List<SteamShortcuts.Entry>();
  public Dictionary<string,string> files=new Dictionary<string,string>();
  public List<string> bindings=new List<string>();
  public Dictionary<string,string> previous=new Dictionary<string,string>();
  public bool created;
  public List<SteamShortcuts.Entry> retired=new List<SteamShortcuts.Entry>();
 }
 static readonly string[] Devices={"triton","neptune","steamcontroller_gordon","xboxone","xbox360","ps4","ps5","switch_pro"};
 static readonly Encoding Utf8=new UTF8Encoding(false,true);
 static string Layout(string device,bool analog){return "SC_Flight_"+(analog?"Joystick":"Keyboard")+"_controller_"+device+".vdf";}
 static string Config(string device){return "configset_controller_"+device+".vdf";}
 internal static string Find(){
  var steam=Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam","SteamPath","") as string;
  if(String.IsNullOrEmpty(steam))steam=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),"Steam");
  return Path.GetFullPath(steam);
 }
 internal static string LastLogin(string data,string auto){
  string recent=null;
  foreach(Match row in Regex.Matches(data,@"""(\d{17})""\s*\{([^{}]*)\}")){
   long id=long.Parse(row.Groups[1].Value)-76561197960265728L;
   if(id<=0||id>uint.MaxValue)continue;
   string fields=row.Groups[2].Value;
   var name=Regex.Match(fields,@"""AccountName""\s*""([^""]*)""",RegexOptions.IgnoreCase);
   if(!String.IsNullOrWhiteSpace(auto)&&name.Success&&String.Equals(auto,name.Groups[1].Value,StringComparison.OrdinalIgnoreCase))return id.ToString();
   if(Regex.IsMatch(fields,@"""MostRecent""\s*""1""",RegexOptions.IgnoreCase))recent=id.ToString();
  }
  return recent;
 }
 internal static string PreferredUser(string steam){
  string active=Convert.ToString(Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam\ActiveProcess","ActiveUser",0));
  if(active!="0"&&!String.IsNullOrEmpty(active))return active;
  var login=Path.Combine(steam,"config","loginusers.vdf");
  var auto=Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam","AutoLoginUser","") as string;
  return File.Exists(login)?LastLogin(File.ReadAllText(login),auto):null;
 }
 internal static string[] Users(string steam){
  string path=Path.Combine(steam,"userdata");
  if(!Directory.Exists(path))return new string[0];
  var active=PreferredUser(steam);
  return Directory.GetDirectories(path).Where(x=>Directory.Exists(Path.Combine(x,"config"))).Select(x=>Path.GetFileName(x))
   .Where(x=>Regex.IsMatch(x,@"^[1-9][0-9]{0,9}$")).OrderByDescending(x=>x==active).ThenBy(x=>x).ToArray();
 }
 internal static bool Running(){return Process.GetProcessesByName("steam").Length>0;}
 internal readonly string Steam,User;
 readonly string Short,Grid,Settings,Templates,Root,Record,App;
 readonly Func<bool> IsRunning;
 readonly JavaScriptSerializer Json=new JavaScriptSerializer();
 readonly Dictionary<string,byte[]> Pre=new Dictionary<string,byte[]>(StringComparer.OrdinalIgnoreCase);
 readonly Dictionary<string,byte[]> After=new Dictionary<string,byte[]>(StringComparer.OrdinalIgnoreCase);
 internal SteamIntegration(string steam,string user,string app,Func<bool> running=null){
  if(!Regex.IsMatch(user,@"^[1-9][0-9]{0,9}$"))throw new IOException("Select your Steam account.");
  Steam=Path.GetFullPath(steam);User=user;App=Path.GetFullPath(app);IsRunning=running??Running;
  string config=Path.Combine(Steam,"userdata",User,"config");
  if(!Directory.Exists(config)||!File.Exists(Path.Combine(Steam,"steam.exe")))throw new IOException("Steam client or account not found.");
  Short=Path.Combine(config,"shortcuts.vdf");Grid=Path.Combine(config,"grid");
  Templates=Path.Combine(Steam,"controller_base","templates");
  Settings=Path.Combine(Steam,@"steamapps\common\Steam Controller Configs",User,"config");
  Root=Path.Combine(Engine.Root,"Steam integration",User);
  Record=Path.Combine(Root,"installed.json");
 }
 // Setup and removal share the launcher's existing transactional writer.
 // Only a record that actually points at this installation belongs to it.
 internal bool OwnsLauncher(){
  if(!Installed)return false;
  var state=Json.Deserialize<State>(Utf8.GetString(Read(Record)));
  return state!=null&&state.entries.Count==1&&
   String.Equals(state.entries[0].exe,App,StringComparison.OrdinalIgnoreCase);
 }
 internal string ConfigureSetup(bool remove,string preferences){
  if(remove){
   if(OwnsLauncher())Apply(true,null);
   return "";
  }
  // Match an existing controller choice. For a new pilot use Joystick
  // and initialise only the first line. The launcher supplies the defaults.
  bool fresh=!File.Exists(preferences);
  bool analog=fresh||File.ReadLines(preferences).FirstOrDefault()=="analogue";
  Apply(false,SteamArt.Prepare(Steam,""),analog);
  if(fresh){
   Directory.CreateDirectory(Path.GetDirectoryName(preferences));
   using(var file=File.Open(preferences,FileMode.CreateNew,FileAccess.Write))
   using(var writer=new StreamWriter(file))writer.WriteLine("analogue");
  }
  uint id;
  if(CheckProfile(analog,out id,true)!=null)return null;
  return Transfer.GameUri(id);
 }
 internal bool Installed {get{return File.Exists(Record);}}
 static byte[] Read(string file){return File.Exists(file)?File.ReadAllBytes(file):null;}
 static bool Match(byte[] a,byte[] b){return a==null?b==null:b!=null&&a.SequenceEqual(b);}
 static void CheckPath(string file){
  for(string p=file;!String.IsNullOrEmpty(p);p=Path.GetDirectoryName(p)){
   if((Directory.Exists(p)||File.Exists(p))&&(File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0)
     throw new IOException("Steam integration will not write through a link. Check "+p);
  }
 }
 byte[] Before(string file){
  if(!Pre.ContainsKey(file)){CheckPath(file);Pre[file]=Read(file);}
  return Pre[file];
 }
 void Change(string file,byte[] later){
  if(!Match(Before(file),later))After[file]=later;else After.Remove(file);
 }
 static void Write(string path,byte[] previous,byte[] bytes){
  CheckPath(path);
  if(!Match(Read(path),previous))throw new IOException("Steam data changed during setup. Exit Steam and retry.");
  if(bytes==null){File.Delete(path);return;}
  Directory.CreateDirectory(Path.GetDirectoryName(path));
  string tmp=path+"."+Guid.NewGuid().ToString("N")+".tmp";
  try{
   using(var fs=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
    fs.Write(bytes,0,bytes.Length);fs.Flush(true);
   }
   if(!Match(Read(path),previous))throw new IOException("Steam data changed before it could be saved.");
   if(previous==null)File.Move(tmp,path);else File.Replace(tmp,path,null);
  }finally{if(File.Exists(tmp))File.Delete(tmp);}
 }
 void Offline(){if(IsRunning())throw new IOException("Exit Steam from its Steam menu and wait for it to close. Then try again.");}
 internal Action<int> TestStep {get;set;}
 void Commit(){
  Offline();
  if(After.Count==0)return;
  string backup=Path.Combine(Root,"Backups",DateTime.UtcNow.ToString("yyyyMMdd-HHmmss-fffffff"));
  CheckPath(backup);Directory.CreateDirectory(backup);
  var done=new List<string>();var index=new List<string>();
  var order=After.Keys.OrderBy(p=>p==Record?2:p==Short?1:0).ToList();
  foreach(var file in order){
   string name=index.Count.ToString("00")+"-"+Path.GetFileName(file);
   if(Pre[file]!=null)File.WriteAllBytes(Path.Combine(backup,name),Pre[file]);
   index.Add((Pre[file]!=null?name:"[absent]")+"\t"+file);
  }
  File.WriteAllLines(Path.Combine(backup,"Files.txt"),index);
  try{
   foreach(var file in order){
    Offline();Write(file,Pre[file],After[file]);done.Add(file);
    if(TestStep!=null)TestStep(done.Count);
    if(!Match(Read(file),After[file]))throw new IOException("Steam settings did not verify.");
   }
  }catch{
   bool ok=true;
   done.Reverse();
   foreach(string file in done)try{Write(file,After[file],Pre[file]);}catch{ok=false;}
   if(!ok)throw new IOException("Steam data changed during rollback. Check the backup at "+backup);
   throw;
  }
 }
 static byte[] Data(string name){
  using(var f=Engine.Resource(name))using(var ms=new MemoryStream()){f.CopyTo(ms);return ms.ToArray();}
 }
 static bool EqualText(byte[] a,byte[] b){
  return a!=null&&b!=null&&Utf8.GetString(a).Replace("\r","")==Utf8.GetString(b).Replace("\r","");
 }
 string Template(State state,string device,bool analog){
  string name=Layout(device,analog);var desired=Data(name);
  for(int i=0;i<2;i++){
   string f=Path.Combine(Templates,name);var orig=Before(f);
   if(orig==null){Change(f,desired);state.files[name]=Engine.Hash(desired);return name;}
   if(EqualText(orig,desired))return name;
   // Refresh only our own unchanged copy. Preserve user-edited layouts.
   string owned;
   if(state.files.TryGetValue(name,out owned)&&Engine.Hash(orig)==owned){
    Change(f,desired);state.files[name]=Engine.Hash(desired);return name;
   }
   name="FD14_"+name;
  }
  throw new IOException("Both template names already have different contents. Kept your layouts.");
 }
 static string Binding(string title,string name,string newline){
  return "\t\""+title.ToLowerInvariant()+"\""+newline+"\t{"+newline+"\t\t\"template\"\t\t\""+name+"\""+newline+"\t}"+newline;
 }
 static void Validate(string text){
  if(!Regex.IsMatch(text,@"^\uFEFF?\s*""controller_config""\s*\{",RegexOptions.IgnoreCase)||!text.TrimEnd().EndsWith("}"))
    throw new IOException("Unrecognised Steam controller file. Kept your layouts.");
  int depth=0;bool quote=false,esc=false,closed=false;
  foreach(char c in text){
   if(esc){esc=false;continue;}
   if(quote&&c=='\\'){esc=true;continue;}
   if(c=='"')quote=!quote;
   if(quote)continue;
   if(c=='{'){if(closed)throw new InvalidDataException("Multiple Steam configuration roots.");depth++;}
   if(c=='}'){if(--depth<0)throw new InvalidDataException("Unexpected controller file.");if(depth==0)closed=true;}
  }
  if(depth!=0||quote)throw new InvalidDataException("Incomplete Steam controller file.");
 }
 static string Label(string device,string title){return device+"|"+title;}
 // Reading bindings is safe while the Steam client is active. Never edit a live configset.
 internal string CheckProfile(bool analog,out uint id,bool launching=false){
  id=0;
  string title=SteamShortcuts.Legacy;
  string mode=analog?"Joystick":"Keyboard";
  if(!Installed)return "Steam integration is missing.";
  var state=Json.Deserialize<State>(Utf8.GetString(Read(Record)));
  var entry=state.entries.SingleOrDefault(e=>e.title==title);
  if(!new SteamShortcuts(Read(Short)).Matches(entry,App))
   return "Refresh integration with Steam closed to install the single Flight Deck shortcut.";
  foreach(string device in Devices){
   // Existing players can fly with their original 2.0 layout until they
   // refresh Steam setup. Check / repair always checks all templates.
   if(launching&&(device=="ps4"||device=="ps5"||device=="switch_pro")&&
      !state.files.Keys.Any(k=>k.EndsWith("_controller_"+device+".vdf",StringComparison.OrdinalIgnoreCase))&&
      !state.previous.Keys.Any(k=>k.StartsWith(device+"|"))&&
      !File.Exists(Path.Combine(Templates,Layout(device,analog))))continue;
   string file=Path.Combine(Settings,Config(device));
   var bytes=Read(file);
   if(bytes==null)return "The "+mode+" layout is missing for "+device+".";
   string data=Utf8.GetString(bytes);Validate(data);
   var rows=Regex.Matches(data,"(?i)\""+Regex.Escape(title)+"\"\\s*\\{");
   if(rows.Count!=1)return "Expected one "+mode+" layout for "+device+".";
   var hit=Regex.Match(data.Substring(rows[0].Index),"(?i)^\""+Regex.Escape(title)+"\"\\s*\\{\\s*\"template\"\\s*\"([^\"]+)\"\\s*\\}");
   string name=Layout(device,analog&&device!="steamcontroller_gordon");
   string bound=hit.Groups[1].Value;
   if(!hit.Success||!(bound==name||bound=="FD14_"+name))
    return "Steam has a different "+mode+" layout for "+device+".";
   if(!EqualText(Read(Path.Combine(Templates,bound)),Data(name)))
    return "The "+mode+" template for "+device+" is missing or modified.";
  }
  id=entry.id;return null;
 }
 internal string RepairProfile(bool analog){
  if(!Installed)throw new IOException("Apply Steam integration before repairing a profile.");
  Apply(false,null,analog,true);
  uint id;var error=CheckProfile(analog,out id);
  if(error!=null)throw new IOException(error);
  return (analog?"Joystick":"Keyboard")+" profile verified. Start Steam again to load the layout.";
 }
 int custom;
 void Controller(State state,List<SteamShortcuts.Entry> entries,string device,bool remove,bool repair=false,bool joystick=false){
  string file=Path.Combine(Settings,Config(device));
  var raw=After.ContainsKey(file)?After[file]:Before(file);if(raw==null&&remove)return;
  string data=raw==null?"\"controller_config\"\r\n{\r\n}\r\n":Utf8.GetString(raw);
  Validate(data);
  string nl=data.Contains("\r\n")?"\r\n":"\n";
  if(raw==null)state.files[Config(device)]="created";
  foreach(var entry in entries){
   string label=Label(device,entry.title),title=Regex.Escape(entry.title);
   string section="(?i)\""+title+"\"\\s*\\{";
   var key=state.bindings.FirstOrDefault(x=>x.StartsWith(label+"|",StringComparison.Ordinal));
   bool analog=joystick&&device!="steamcontroller_gordon";
   string name=remove?null:Template(state,device,analog);
   if(!remove&&device!="steamcontroller_gordon")Template(state,device,!analog);
   if(!remove){
    var matches=Regex.Matches(data,section);
    if(matches.Count>0){
     bool correct=Regex.IsMatch(data,section+"\\s*\"template\"\\s*\""+Regex.Escape(name)+"\"\\s*\\}");
     bool owned=key!=null&&Regex.IsMatch(data,section+@"\s*""template""\s*"""+Regex.Escape(key.Substring(label.Length+1))+@"""\s*\}");
     // Early releases predate binding records for some pads. Save the exact
     // former block for uninstall, just as for a confirmed profile repair.
     bool legacy=state.retired.Any(e=>e.previousTitle==SteamShortcuts.Legacy)&&
       Regex.IsMatch(data,section+@"\s*""template""\s*""SC_Flight_10_controller_"+device+@"\.vdf""\s*\}");
     if(!repair&&!owned&&!legacy){if(!correct)custom++;continue;}
     if(matches.Count!=1)throw new IOException("Duplicate controller bindings. Check Steam Input.");
     if(correct)continue;
     // Only replace a single flat binding. Never consume nested or neighbouring entries.
     var old=Regex.Match(data.Substring(matches[0].Index),"^"+section+"(?:\\s*\"[^\"{}]*\"\\s*\"[^\"{}]*\")*\\s*\\}");
     if(!old.Success)throw new IOException("Complex custom binding detected. Keep your layout or change it in Steam Input.");
     if(!owned)state.previous[label]=old.Value;
     data=data.Remove(matches[0].Index,old.Length).Insert(matches[0].Index,Binding(entry.title,name,nl).Trim());
    }else data=data.Insert(data.LastIndexOf('}'),Binding(entry.title,name,nl));
    if(key!=null)state.bindings.Remove(key);
    state.bindings.Add(label+"|"+name);
   }else if(key!=null){
    name=key.Substring(label.Length+1);
    string block="(?im)^[ \\t]*\""+title+"\"\\s*\\{\\s*\"template\"\\s*\""+Regex.Escape(name)+"\"\\s*\\}[ \\t]*\\r?\\n?";
    if(state.previous.ContainsKey(label)){
     string managed=section+"\\s*\"template\"\\s*\""+Regex.Escape(name)+"\"\\s*\\}";
     if(Regex.Matches(data,managed).Count==1)data=Regex.Replace(data,managed,m=>state.previous[label]);
     else custom++;
    }else if(Regex.IsMatch(data,block))data=Regex.Replace(data,block,"");
    else if(Regex.IsMatch(data,section))custom++;
   }
  }
  Validate(data);
  bool empty=remove&&state.files.ContainsKey(Config(device))&&Regex.IsMatch(data,"^\\s*\"controller_config\"\\s*\\{\\s*\\}\\s*$");
  Change(file,empty?null:Utf8.GetBytes(data));
 }
 int installedArt,keptArt;
 void Artwork(State state,uint id,SteamArt art){
  if(art==null)return;
  for(int n=0;n<4;n++){
   var img=art.images[n];if(img==null)continue;
   string stem=id+SteamArt.Suffix[n], name=stem+img.ext;
   string[] found={".png",".jpg",".jpeg",".webp",".gif"};
   var existing=found.Select(ext=>stem+ext).Where(x=>File.Exists(Path.Combine(Grid,x))).ToArray();
   if(existing.Any(x=>!state.files.ContainsKey(x)||Engine.Hash(Before(Path.Combine(Grid,x)))!=state.files[x])){
    keptArt++;continue;
   }
   if(existing.Length>0&&!img.gridDB){
    // Replace only our previous stock fallback, never a user's SteamGridDB selection.
    bool stock=existing.All(x=>SteamArt.Stock(Steam,n,state.files[x]));
    if(!stock){keptArt++;continue;}
   }
   foreach(string prev in existing.Where(x=>x!=name)){Change(Path.Combine(Grid,prev),null);state.files.Remove(prev);}
   Change(Path.Combine(Grid,name),img.data);state.files[name]=Engine.Hash(img.data);installedArt++;
  }
 }
 // Never remove a template still selected by another Steam game or account.
 bool Used(string name){
  string dir=Path.GetDirectoryName(Path.GetDirectoryName(Settings));
  if(!Directory.Exists(dir))return false;
  foreach(var user in Directory.GetDirectories(dir)){
   var config=Path.Combine(user,"config");if(!Directory.Exists(config))continue;
   foreach(var f in Directory.GetFiles(config,"configset*.vdf")){
    var bytes=After.ContainsKey(f)?After[f]:File.ReadAllBytes(f);
    if(bytes!=null&&Encoding.UTF8.GetString(bytes).IndexOf("\""+name+"\"",StringComparison.OrdinalIgnoreCase)>=0)return true;
   }
  }
  return false;
 }
 void RemoveAssets(State state,List<SteamShortcuts.Entry> entries){
  foreach(var pair in state.files){
   string name=pair.Key;
   bool grid=entries.Any(entry=>SteamArt.Suffix.Any(s=>name==entry.id+s+".png"||name==entry.id+s+".jpg"));
   bool template=entries.Any(e=>e.title==NeoTitle)&&Devices.Any(d=>new[]{"Neo_","FD14_Neo_"}.Any(prefix=>name==prefix+Layout(d,d!="steamcontroller_gordon")));
   template=template||Devices.Any(dev=>new[]{true,false}.Any(a=>name==Layout(dev,a)||name=="FD13_"+Layout(dev,a)||name=="FD14_"+Layout(dev,a)));
   template=template||Devices.Any(dev=>new[]{"SC_Flight_10_controller_","SC_Flight_Analogue_controller_"}.Any(
    prefix=>name==prefix+dev+".vdf"||name=="FD13_"+prefix+dev+".vdf"));
   if(!grid&&!template)continue;
   var path=Path.Combine(grid?Grid:Templates,name);
   var data=Before(path);
   if(data==null)continue;
   if(Engine.Hash(data)!=pair.Value||template&&Used(name)){custom++;continue;}
   Change(path,null);
  }
 }
 internal const string NeoTitle="Strike Commander - NeoSC";
 // One Steam application. Templates can be changed offline without
 // replacing the shortcut, losing its artwork or changing its ID.
 internal string Apply(bool remove,SteamArt art,bool analog=true,bool repair=false){
  Offline();Pre.Clear();After.Clear();custom=installedArt=keptArt=0;
  var raw=Before(Short);var sc=new SteamShortcuts(raw);var saved=Before(Record);
  var neoFile=Path.Combine(Root,"neosc.json");var neoData=Before(neoFile);
  if(remove&&saved==null&&neoData==null)return "No managed Steam integration for this account.";
  var state=saved==null?new State{created=raw==null}:Json.Deserialize<State>(Utf8.GetString(saved));
  var known=new[]{SteamShortcuts.Title,SteamShortcuts.Other,SteamShortcuts.Legacy,SteamShortcuts.LegacyAnalog};
  if(Engine.Preview)known=known.Concat(new[]{SteamShortcuts.Stable+" Preview 2",SteamShortcuts.Stable+" Preview 3",SteamShortcuts.Stable+" Preview 4",SteamShortcuts.Stable+" Preview 5",SteamShortcuts.Stable+" Preview 6",SteamShortcuts.Stable+" Preview 7",SteamShortcuts.Stable+" Preview 8",SteamShortcuts.Stable+" Preview 9",SteamShortcuts.Stable+" Preview 10"}).ToArray();
  if(state==null||state.entries.Any(x=>!known.Contains(x.title)||x.id==0)||
     state.entries.Select(e=>e.id).Distinct().Count()!=state.entries.Count)
   throw new InvalidDataException("Unrecognised integration record.");
  if(neoData!=null){
   var neo=Json.Deserialize<State>(Utf8.GetString(neoData));var e=neo.entries.Single();
   if(e.title!=NeoTitle||e.options!="--neosc"||!sc.Undo(e))throw new IOException("The old NeoSC shortcut was customised. No changes made.");
   foreach(var d in Devices)Controller(neo,neo.entries,d,true);
   RemoveAssets(neo,neo.entries);Change(neoFile,null);
  }
  var active=state.entries.FirstOrDefault(e=>e.title==SteamShortcuts.Legacy)??
    state.entries.FirstOrDefault(e=>e.title==(analog?SteamShortcuts.Other:SteamShortcuts.Title))??state.entries.FirstOrDefault();
  var retiring=state.entries.Where(e=>remove||e!=active||e.title!=SteamShortcuts.Legacy).ToList();
  var labels=retiring.Select(e=>e.title).Concat(retiring.Select(e=>e.previousTitle).Where(t=>known.Contains(t))).Distinct().ToList();
  var old=labels.Select(t=>new SteamShortcuts.Entry{title=t}).ToList();
  if(old.Count>0){
   foreach(var d in Devices)Controller(state,old,d,true);
   foreach(var d in Devices)foreach(var title in labels){
    string label=Label(d,title);
    state.previous.Remove(label);state.bindings.RemoveAll(k=>k.StartsWith(label+"|",StringComparison.Ordinal));
   }
  }
  if(remove){
   foreach(var item in state.entries)if(!sc.Undo(item))throw new IOException("A managed shortcut was customised. No changes made.");
   foreach(var e in state.retired)sc.Restore(e);
   RemoveAssets(state,state.entries.Concat(state.retired).ToList());
  }else{
   if(!File.Exists(App))throw new IOException("The launcher has moved.");
   foreach(var item in state.entries.Where(e=>e!=active)){
    sc.Retire(item,false);state.retired.Add(item);
   }
   if(active!=null&&active.title!=SteamShortcuts.Legacy){
    sc.Retire(active,true);active.title=SteamShortcuts.Legacy;active.previousTitle=null;
   }
   var single=sc.Add(SteamShortcuts.Legacy,App,"--steam",active);
   state.entries=new List<SteamShortcuts.Entry>{single};
   foreach(var d in Devices)Controller(state,state.entries,d,false,repair,analog);
   Artwork(state,single.id,art);
  }
  Change(Short,remove&&sc.Empty&&state.created?null:sc.Encode());
  Change(Record,remove?null:Utf8.GetBytes(Json.Serialize(state)));
  Commit();
  return (remove?"Steam changes removed. Prior shortcuts restored.":"Ready. One Flight Deck shortcut with the "+(analog?"Joystick":"Keyboard")+" layout. ")+
   (custom>0?"Personal or shared items kept. ":"")+"Restart Steam to refresh your library.";
 }
}
