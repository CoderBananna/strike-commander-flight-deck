using System;
using System.IO;
using System.Text;
using System.Linq;
using System.Collections.Generic;

// Steam's binary KeyValues. Keep foreign fields and the order of each record.
internal sealed class SteamShortcuts {
 internal const string Stable="Strike Commander - Flight Deck";
 internal static string Legacy {get{return Engine.Preview?Stable+" - The Fixer Upper":Stable;}}
 internal static string LegacyAnalog {get{return Legacy+" Analogue";}}
 internal static string Title {get{return Legacy+" (Keyboard)";}}
 internal static string Other {get{return Legacy+" (Joystick)";}}
 static readonly Encoding Text=new UTF8Encoding(false,true);
 sealed class Item {
  internal byte Kind;
  internal string Key;
  internal byte[] Value;
  internal List<Item> Children;
  internal Item(string key){Key=key;Children=new List<Item>();}
  internal Item Field(string key){return Children.SingleOrDefault(x=>x.Key.Equals(key,StringComparison.OrdinalIgnoreCase));}
  internal string Get(string key){
   var q=Field(key);
   if(q==null)return "";
   if(q.Kind!=1)throw new InvalidDataException("Invalid Steam shortcut field.");
   return Text.GetString(q.Value);
  }
  internal void Put(string key,object value){
   var q=Field(key);
   if(q==null){q=new Item(key);Children.Add(q);}
   q.Kind=(byte)(value is string?1:2);
   q.Value=value is string?Text.GetBytes((string)value):BitConverter.GetBytes(Convert.ToUInt32(value));
  }
  internal uint Id {
   get{Item x=Field("appid");return x==null?0:BitConverter.ToUInt32(x.Value,0);}
  }
  internal byte[] Bytes(){
   using(var s=new MemoryStream()){
    foreach(Item q in Children){
     s.WriteByte(q.Kind);var key=Text.GetBytes(q.Key);s.Write(key,0,key.Length);s.WriteByte(0);
     byte[] payload=q.Kind==0?q.Bytes():q.Value;
     s.Write(payload,0,payload.Length);if(q.Kind==1)s.WriteByte(0);
    }
    s.WriteByte(8);return s.ToArray();
   }
  }
 }
 static byte[] Z(BinaryReader b){
  var data=new List<byte>();byte next;
  while((next=b.ReadByte())!=0)data.Add(next);
  return data.ToArray();
 }
 static void Load(BinaryReader r,Item parent,int depth){
  if(depth>16)throw new InvalidDataException("Unexpected nested shortcut data.");
  for(;;){
   byte t=r.ReadByte();if(t==8)return;
   var q=new Item(Text.GetString(Z(r))){Kind=t};parent.Children.Add(q);
   switch(t){
    case 0: Load(r,q,depth+1);break;
    case 1: q.Value=Z(r);break;
    case 2: case 3: case 4: case 6: q.Value=r.ReadBytes(4);break;
    case 7: case 10: q.Value=r.ReadBytes(8);break;
    default:throw new InvalidDataException("Unsupported Steam shortcut data. Kept your original file.");
   }
  }
 }
 static Item Parse(byte[] bytes){
  var x=new Item("");
  using(var reader=new BinaryReader(new MemoryStream(bytes))){
   Load(reader,x,0);
   if(!x.Bytes().SequenceEqual(bytes))throw new InvalidDataException("Unexpected trailing data in Steam shortcuts.");
  }
  return x;
 }
 readonly Item root;
 readonly List<Item> rows;
 internal SteamShortcuts(byte[] bytes){
  root=bytes==null?new Item(""):Parse(bytes);
  if(bytes==null)root.Children.Add(new Item("shortcuts"));
  Item list=root.Field("shortcuts");
  if(list==null||list.Kind!=0)throw new InvalidDataException("Unrecognised Steam shortcuts file.");
  rows=list.Children;
  if(rows.Any(i=>i.Kind!=0)||rows.Select(i=>i.Key).Distinct().Count()!=rows.Count)
   throw new InvalidDataException("Unrecognised Steam shortcut list.");
 }
 static uint MakeId(string exe,string title){
  uint crc=0xffffffff;
  foreach(byte b in Text.GetBytes(exe+title)){
   crc^=b;
   for(int i=0;i<8;i++)crc=(crc>>1)^((crc&1)==0?0u:0xedb88320u);
  }
  return (~crc)|0x80000000u;
 }
 static bool Same(string a,string b){return String.Equals(a,b,StringComparison.OrdinalIgnoreCase);}
 internal bool Has(string name){return rows.Any(x=>Same(x.Get("appname"),name));}
 internal bool Matches(Entry entry,string app){
  string title=Legacy,options="--steam";
  if(entry==null||entry.id==0||!Same(entry.exe,app)||entry.title!=title||entry.options!=options)return false;
  var found=rows.Where(x=>x.Id==entry.id||Same(x.Get("appname"),title)).ToArray();
  if(found.Length!=1)return false;
  var row=found[0];
  return row.Id==entry.id&&Same(row.Get("appname"),title)&&Same(row.Get("exe").Trim('"'),app)&&row.Get("LaunchOptions")==options;
 }
 internal bool Empty {get{return rows.Count==0;}}
 internal byte[] Encode(){var data=root.Bytes();Parse(data);return data;}
 public sealed class Entry {
  public uint id;
  public string title,original,exe,options,previousTitle;
 }
 // Retire only shortcuts covered by a verified installation record.
 internal void Retire(Entry e,bool keep){
  var row=rows.SingleOrDefault(x=>x.Id==e.id);
  if(row==null){
   if(Has(e.title))throw new IOException("The shortcut ID changed. Check your Steam shortcuts.");
   return;
  }
  if(!Same(row.Get("appname"),e.title)||!Same(row.Get("Exe").Trim('"'),e.exe)||row.Get("LaunchOptions")!=e.options)
   throw new IOException("A managed shortcut was customised. Kept your changes.");
  if(keep){
   if(e.title!=Legacy&&Has(Legacy))throw new IOException("The new shortcut name is already in use.");
   row.Put("AppName",Legacy);e.title=Legacy;e.previousTitle=null;
  }else{
   rows.Remove(row);
   for(int i=0;i<rows.Count;i++)rows[i].Key=i.ToString();
  }
 }
 internal void Restore(Entry entry){
  if(entry.original==null)return;
  var prior=Parse(Convert.FromBase64String(entry.original));
  if(prior.Id!=entry.id||rows.Any(x=>x.Id==entry.id)||Has(prior.Get("appname")))
    throw new IOException("A previous Steam shortcut already exists. Kept your settings.");
  prior.Key=(rows.Select(x=>int.Parse(x.Key)).DefaultIfEmpty(-1).Max()+1).ToString();
  rows.Add(prior);
 }
 internal Entry Add(string title,string app,string options,Entry prior){
  string exe="\""+app+"\"";
  Item row=rows.SingleOrDefault(x=>Same(x.Get("appname"),title));
  if(prior!=null&&rows.Any(x=>x.Id==prior.id&&x!=row))throw new IOException("A Flight Deck shortcut was renamed. Restore its original name before updating it.");
  var record=prior??new Entry{title=title};
  if(row==null){
   uint id=prior==null?MakeId(exe,title):prior.id;
   if(rows.Any(x=>x.Id==id))throw new IOException("Steam shortcut ID conflict. Your shortcuts have not changed.");
   var key=(rows.Select(x=>int.Parse(x.Key)).DefaultIfEmpty(-1).Max()+1).ToString();
   row=new Item(key);rows.Add(row);
   row.Put("appid",id);row.Put("AppName",title);row.Put("Exe",exe);
   row.Put("StartDir",Path.GetDirectoryName(app));row.Put("icon",app);
   row.Put("ShortcutPath","");row.Put("LaunchOptions",options);
   row.Put("IsHidden",0);row.Put("AllowDesktopConfig",1);row.Put("AllowOverlay",1);
   row.Put("openvr",0);row.Put("Devkit",0);row.Put("DevkitGameID","");
   row.Put("DevkitOverrideAppID",0);row.Put("LastPlayTime",0);row.Put("FlatpakAppID","");
   row.Children.Add(new Item("tags"));
  }else{
   string old=row.Get("Exe").Trim('"');
   string file=Path.GetFileName(old);
   if(row.Id==0||rows.Count(x=>x.Id==row.Id)!=1||
      !(Same(file,"Flight Deck.exe")||Same(file,"Flight Deck Analogue.exe"))||
      (prior!=null&&(row.Id!=prior.id||!Same(old,prior.exe)))||
      (row.Get("LaunchOptions")!="" && row.Get("LaunchOptions")!=options && (prior==null||row.Get("LaunchOptions")!=prior.options)))
    throw new IOException("Another or customised shortcut uses "+title+". Kept it unchanged. Rename that entry to continue.");
   if(prior==null)record.original=Convert.ToBase64String(row.Bytes());
   if(Same(row.Get("icon").Trim('"'),old))row.Put("icon",app);
   row.Put("Exe",exe);row.Put("StartDir",Path.GetDirectoryName(app));row.Put("LaunchOptions",options);
  }
  record.id=row.Id;record.exe=app;record.options=options;
  return record;
 }
 internal bool Undo(Entry info){
  var row=rows.SingleOrDefault(x=>x.Id==info.id);
  if(row==null)return true;
  if(!Same(row.Get("appname"),info.title)||!Same(row.Get("exe").Trim('"'),info.exe)||row.Get("LaunchOptions")!=info.options)return false;
  if(info.original==null){
   rows.Remove(row);
   for(int i=0;i<rows.Count;i++)rows[i].Key=i.ToString();
  }else{
   var original=Parse(Convert.FromBase64String(info.original));
   if(!Same(row.Get("AppName"),original.Get("AppName"))){
    if(Has(original.Get("AppName")))throw new IOException("A shortcut already uses the previous name. Kept current entries.");
    row.Put("AppName",original.Get("AppName"));
   }
   foreach(string field in new[]{"Exe","StartDir","LaunchOptions","icon"}){
    var before=original.Field(field);var now=row.Field(field);
    if(field=="icon"&&!Same(row.Get("icon").Trim('"'),info.exe))continue;
    if(field=="StartDir"&&!Same(row.Get(field).Trim('"'),Path.GetDirectoryName(info.exe)))continue;
    if(before!=null)row.Put(field,original.Get(field));else if(now!=null)row.Children.Remove(now);
   }
  }
  return true;
 }
}
