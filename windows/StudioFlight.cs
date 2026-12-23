using System;
using System.IO;
using System.Text;
using System.Linq;
using System.Collections.Generic;
using System.Web.Script.Serialization;

// The browser can supply positions, loadout choices and a terrain pack.
// Mission scripts, object IDs, filenames and all executable code come from Flight Deck / the verified CD.
internal sealed class StudioFlight {
 internal Action<string,string> Report;
 internal void Notify(string stage,string reason=""){
  if(Report!=null)Report(stage,reason);
 }
 public sealed class Position {public int id{get;set;} public int x{get;set;} public int y{get;set;} public int? z{get;set;} public int? heading{get;set;} public int? speed{get;set;}}
 public sealed class Station {public string weapon{get;set;} public int count{get;set;}}
 public string code{get;set;}
 public Position[] areas{get;set;}
 public Position[] actors{get;set;}
 public Station[] stores{get;set;}
 public string terrain{get;set;}
 public StudioScenario design{get;set;}
 public string callsign{get;set;}
 public bool recordDamage{get;set;}
 string inspectionFile;
 internal bool TrackDamage {get{return recordDamage&&callsign!=null&&design!=null;}}
 internal void ArmInspection(System.Diagnostics.ProcessStartInfo si){
  if(!TrackDamage)return;
  var id=Guid.NewGuid().ToString("N");
  inspectionFile=Path.Combine(si.WorkingDirectory,"FD-"+id+".dmg");
  si.EnvironmentVariables["SC_SORTIE_ID"]=id;
 }
 internal void ClearInspection(){
  try{if(inspectionFile!=null&&File.Exists(inspectionFile)&&(File.GetAttributes(inspectionFile)&FileAttributes.ReparsePoint)==0)File.Delete(inspectionFile);}
  catch(IOException){}catch(UnauthorizedAccessException){}
  inspectionFile=null;
 }
 internal static int[] ReadInspection(byte[] data){
  if(data==null||data.Length!=52||Text(data,0,4)!="FDI1")return null;
  for(int i=0;i<24;i++){
   int capacity=data[4+i];
   if(capacity==0||capacity>100||data[28+i]>capacity)return null;
  }
  return data.Skip(4).Select(x=>(int)x).ToArray();
 }
 int[] Inspection(){
  if(inspectionFile==null)return null;
  try{
   var f=new FileInfo(inspectionFile);
   if(!f.Exists||f.Length!=52||(f.Attributes&FileAttributes.ReparsePoint)!=0)return null;
   return ReadInspection(File.ReadAllBytes(inspectionFile));
  }catch(IOException){return null;}catch(UnauthorizedAccessException){return null;}
  finally{ClearInspection();}
 }
 public int[] stock{get;set;}
 internal object Result;
 static readonly string[] bins={"SWINDERJ","DURANDAL","MK20","MK82","GBU-15G","POD","AGM-65D","SWINDERM","AMRAAM"};
 void Dispatch(){
  Check(new[]{"Echo","Hawk","Lark"}.Contains(callsign)&&stock!=null&&stock.Length==9&&stock.All(n=>n>=0&&n<=65535));
  int id=Find(inventory,0,"CALL")+8,p=Find(inventory,0,"WPNS")+8;
  Check(Big(inventory,id-4)==4&&Big(inventory,p-4)==90);
  Encoding.ASCII.GetBytes(callsign).CopyTo(inventory,id);
  for(int j=0;j<9;j++,p+=10){
   Check(Text(inventory,p+2,8)==bins[j]);BitConverter.GetBytes((ushort)stock[j]).CopyTo(inventory,p);
  }
  int load=Find(inventory,p,"WPNS")+8;
  Check(Big(inventory,load-4)==40);
  for(int j=0;j<3;j++,load+=10){
   int type=Array.IndexOf(bins,Text(inventory,load+2,8));Check(type>=0);
   BitConverter.GetBytes((ushort)Math.Min(stock[type],(int)BitConverter.ToUInt16(inventory,load))).CopyTo(inventory,load);
  }
 }
 byte[] map,inventory,scenario;
 public bool CustomMap{get{return map!=null;}}
 public Mission Template{get{return Practice.All.Single(x=>x.code==code);}}
 public string Summary{get{if(design!=null)return design.Brief();return actors.Length+" actor edits   /   "+areas.Length+" area edits\n"+
  String.Join("   ",stores.Select(s=>s.count+" × "+s.weapon))+(CustomMap?"\nIncludes edited terrain.":"");}}
 static void Check(bool ok){if(!ok)throw new InvalidDataException("Invalid Studio mission or terrain data.");}
 static int Number(byte[] b,int i){return BitConverter.ToInt32(b,i)&0xffffff;}
 static int Big(byte[] b,int i){return (b[i]<<24)|(b[i+1]<<16)|(b[i+2]<<8)|b[i+3];}
 static string Text(byte[] b,int i,int length){return Encoding.ASCII.GetString(b,i,length).Split('\0')[0];}
 static int Find(byte[] b,int start,string tag){
  int pos=Encoding.ASCII.GetString(b).IndexOf(tag,start,StringComparison.Ordinal);Check(pos>=0);return pos;
 }
 static int[] DirectoryOffsets(byte[] b,int start,int end,int count){
  Check(end-start>=4*count+4&&Number(b,start)==end-start&&Number(b,start+4)==4*count+4);
  var offsets=new int[count+1];offsets[count]=end;
  for(int i=count-1;i>=0;i--){
   offsets[i]=start+Number(b,start+4+4*i);
   Check(offsets[i]+4<=offsets[i+1]);
  }
  return offsets;
 }
 void ValidateMap(){
  map=Convert.FromBase64String(terrain);
  Check(map.Length<=1200000&&map.Length>=50000);
  var files=DirectoryOffsets(map,0,map.Length,7);
  Check(files[7]-files[6]==648&&Text(map,80,4)=="ELEV");
  for(int i=1;i<=3;i++){
   var tiles=DirectoryOffsets(map,files[i],files[i+1],324);
   for(int t=0;t<324;t++)Check(BitConverter.ToInt32(map,tiles[t])==(2400>>((i-1)*2)));
  }
 }
 public static StudioFlight Parse(string json){
  var f=new JavaScriptSerializer{RecursionLimit=10}.Deserialize<StudioFlight>(json);
  Check(Practice.Codes.Contains(f.code));
  if(f.design!=null){
   Check(f.code=="1A"&&String.IsNullOrEmpty(f.terrain));
   f.scenario=f.design.Compile();
   // Use the mixed air-to-air and ground loadout. Only use 1A as the DOS entry slot.
   f.inventory=Convert.FromBase64String(Practice.All.Single(m=>m.code=="1B").stores);
   Check(Text(f.inventory,20,8)=="MISN-1B");f.inventory[26]=(byte)'A';
   if(f.callsign!=null||f.stock!=null)f.Dispatch();
   return f;
  }
  foreach(var items in new[]{f.actors,f.areas}){
   Check(items.Length<=512&&items.Select(a=>a.id).Distinct().Count()==items.Length);
   foreach(var pt in items)Check(pt.id>=0&&pt.id<512&&pt.x>=-180000&&pt.x<=180000&&pt.y>=-180000&&pt.y<=180000);
  }
  foreach(var a in f.actors){
   Check(!a.z.HasValue||(a.z>=-12000&&a.z<=24000));
   Check(!a.heading.HasValue||(a.heading>=0&&a.heading<360));
   Check(!a.speed.HasValue||(a.speed>=0&&a.speed<=450));
  }
  if(!String.IsNullOrEmpty(f.terrain))f.ValidateMap();
  f.inventory=Convert.FromBase64String(f.Template.stores);
  int p=Find(f.inventory,Find(f.inventory,0,"PLYR"),"WPNS");
  Check(f.stores.Length*10==Big(f.inventory,p+4)&&f.stores.Select(w=>w.weapon).Distinct().Count()==f.stores.Length);
  var choices=new[]{"SWINDERJ","SWINDERM","AMRAAM","DURANDAL","MK20","MK82","GBU-15G","AGM-65D","POD"};
  int weight=0;
  for(int i=0;i<f.stores.Length;i++){
   var w=f.stores[i];int at=p+8+i*10;
   bool gun=Text(f.inventory,at+2,8)=="20MM";
   Check(w.count>0&&(gun?w.weapon=="20MM"&&w.count<=1000:choices.Contains(w.weapon)&&w.count<=6));
   if(!gun)weight+=w.count;
   Array.Clear(f.inventory,at,10);BitConverter.GetBytes((ushort)w.count).CopyTo(f.inventory,at);
   Encoding.ASCII.GetBytes(w.weapon).CopyTo(f.inventory,at+2);
  }
  Check(weight<=10);
  return f;
 }
 static void Put(byte[] b,int i,Position p){
  for(int k=0;k<3;k++){b[i+k]=(byte)(p.x>>(8*k));b[i+4+k]=(byte)(p.y>>(8*k));}
 }
 // Locate fixed-length records inside the selected mission. Preserve difficulty patches
 // and every other byte, including the fourth byte adjacent to each 24-bit position.
 void Edit(Stream disk){
  int root=Template.page>0?5488640:47003648;
  disk.Position=root;
  using(var r=new BinaryReader(disk,Encoding.ASCII,true)){
   int count=r.ReadInt32();Check(count==(Template.page>0?545:584));
   for(int i=0;i<count;i++){
    disk.Position=root+8+i*74;byte[] ent=r.ReadBytes(74);
    if(!Text(ent,1,65).EndsWith(@"\MISSIONS\MISN-"+code+".IFF",StringComparison.OrdinalIgnoreCase))continue;
    int start=root+BitConverter.ToInt32(ent,66),size=BitConverter.ToInt32(ent,70);
    Check(size>12&&size<1048576);disk.Position=start;var b=r.ReadBytes(size);
    Check(b.Length==size&&Text(b,0,4)=="FORM"&&Text(b,8,4)=="MISN");
    if(scenario!=null){
     Check(size>=scenario.Length);
     disk.Position=start;disk.Write(scenario,0,scenario.Length);
     disk.Position=root+8+i*74+70;
     disk.Write(BitConverter.GetBytes(scenario.Length),0,4);
     return;
    }
    int changed=0;
    for(int j=12;j+8<=b.Length;){
     string tag=Text(b,j,4);int n=Big(b,j+4);j+=8;
     Check(n>=0&&n<=b.Length-j);
     if(tag=="PART"){
      Check(n%62==0);
      foreach(var a in actors){
       Check(a.id<n/62);int k=j+62*a.id;Put(b,k+30,a);
       if(a.z.HasValue)for(int z=0;z<3;z++)b[k+38+z]=(byte)(a.z.Value>>(8*z));
       if(a.heading.HasValue)BitConverter.GetBytes((ushort)a.heading.Value).CopyTo(b,k+41);
       if(a.speed.HasValue)BitConverter.GetBytes((ushort)a.speed.Value).CopyTo(b,k+43);
       changed++;
      }
     }else if(tag=="AREA"){
      int idx=0;
      for(int k=j;k<j+n;idx++){
       int len=b[k]=='S'?49:b[k]=='C'?53:b[k]=='B'?65:0;Check(len>0&&k+len<=j+n);
       var a=areas.SingleOrDefault(q=>q.id==idx);
       if(a!=null){Put(b,k+34,a);changed++;}
       k+=len;
      }
     }
     j+=n+(n&1);
    }
    Check(changed==actors.Length+areas.Length);
    disk.Position=start;disk.Write(b,0,size);return;
   }
  }
  throw new InvalidDataException("The selected mission is missing from the disc.");
 }
 // The 1.7 renderer reads only the high-detail grid and the placed structures
 // at fixed CD offsets. Feed it a private read-only projection, never the
 // variable-length DOS pack. The simulator still receives all three levels.
 string Observer(string folder,string disc,string config){
  string view=Path.Combine(folder,"Observer");
  Directory.CreateDirectory(view);Check((File.GetAttributes(view)&FileAttributes.ReparsePoint)==0);
  foreach(var name in new[]{"LILTRE.TRE","FDVIEW.conf",disc}){
   string path=Path.Combine(view,name);
   if(File.Exists(path)){Check((File.GetAttributes(path)&FileAttributes.ReparsePoint)==0);File.Delete(path);}
  }
  File.Copy(Path.Combine(folder,"LILTRE.TRE"),Path.Combine(view,"LILTRE.TRE"));
  var fixedSize=new byte[Template.length];int at=32;
  BitConverter.GetBytes(Template.length).CopyTo(fixedSize,0);
  for(int k=0;k<7;k++){
   BitConverter.GetBytes(at|(map[7+4*k]<<24)).CopyTo(fixedSize,4+4*k);
   if(k!=0&&k!=1&&k!=5)continue;
   int begin=Number(map,4+4*k),count=Number(map,8+4*k)-begin;
   Check(count<=fixedSize.Length-at);
   Buffer.BlockCopy(map,begin,fixedSize,at,count);at+=count;
  }
  // Structures are resolved through the original BIGTRE directory at 5488640.
  using(var src=File.OpenRead(Path.Combine(folder,disc)))
  using(var output=new FileStream(Path.Combine(view,disc),FileMode.CreateNew,FileAccess.Write)){
   src.Position=output.Position=5488640;
   byte[] data=new byte[1048576];
   for(int left=24574801;left>0;){int n=src.Read(data,0,Math.Min(data.Length,left));Check(n!=0);output.Write(data,0,n);left-=n;}
   output.Position=Template.offset;output.Write(fixedSize,0,fixedSize.Length);
  }
  config=config.Replace("mount c .","mount c ..").Replace("\"CUSTOM.ISO\"","\"..\\CUSTOM.ISO\"");
  File.WriteAllText(Path.Combine(view,"FDVIEW.conf"),config,Encoding.ASCII);
  return view;
 }
 public string Debrief(string folder){
  string stage;
  return Debrief(folder,out stage);
 }
 public string Debrief(string folder,out string stage){
  string file=Path.Combine(folder,"DRILL12","MISN2OP.IFF");
  var bytes=File.Exists(file)&&new FileInfo(file).Length<=65536?File.ReadAllBytes(file):null;
  string reason=ReadReport(bytes,out stage);
  var inspection=Inspection();
  Result=stage=="success"||stage=="failure"?Accounting(bytes,inspection):null;
  return reason;
 }
 // ReadReport has already checked chunk boundaries, alignment, EXIT and outcome.
 internal static object Accounting(byte[] b,int[] inspection=null){
  int jets=0,air=0,ground=0,pay=0;uint score=0;bool killed=false;
  var dead=new List<string>();int[] stock=null;
  for(int i=12;i+8<=b.Length;){
   string tag=Text(b,i,4);int n=Big(b,i+4);i+=8;
   if(tag=="JETS"&&n==2)jets=BitConverter.ToUInt16(b,i);
   if(tag=="EXIT")killed=b[i]==3;
   if(tag=="SCOR"&&n==4)score=BitConverter.ToUInt32(b,i);
   if(tag=="STAT")pay=BitConverter.ToUInt16(b,i+2);
   if(tag=="KILL"&&n%12==0)for(int j=i;j<i+n;j+=12){
    air+=BitConverter.ToUInt16(b,j);ground+=BitConverter.ToUInt16(b,j+2);
   }
   if(tag=="DIED"&&n>0)foreach(var name in Encoding.ASCII.GetString(b,i,n).Split('\0')){
    if(name.Trim().Length>0)dead.Add(name.Trim());
   }
   if(tag=="WPNS"&&n<=90&&n%10==0){
    // A depleted store disappears. Match by name and leave absent bins at zero.
    var counts=new int[9];var seen=new HashSet<int>();bool valid=true;
    for(int j=i;j<i+n;j+=10){
     int k=Array.IndexOf(bins,Text(b,j+2,8));
     if(k<0||!seen.Add(k)){valid=false;break;}
     counts[k]=BitConverter.ToUInt16(b,j);
    }
    if(valid)stock=counts;
   }
   i+=n+(n&1);
  }
  if(jets!=0||killed)inspection=null;
  return new{jets,killed,dead,score,air,ground,pay,stock,inspection};
 }
 internal static string ReadReport(byte[] b,out string stage){
  stage="incomplete";
  const string aborted="No completed result. The test flight ended before the mission reported an outcome.";
  if(b==null||b.Length<12||Text(b,0,4)!="FORM"||Big(b,4)!=b.Length-8||Text(b,8,4)!="INVN")return aborted;
  int stat=-1,exit=-1,i=12,jets=-1;
  while(i+8<=b.Length){
   string tag=Text(b,i,4);int n=Big(b,i+4);i+=8;
   if(n<0||n>b.Length-i)return aborted;
   if(tag=="STAT"){if(n!=16||stat>=0)return aborted;stat=i;}
   if(tag=="EXIT"){if(n!=1||exit>=0)return aborted;exit=b[i];}
   if(tag=="JETS"){if(n!=2||jets>=0)return aborted;jets=BitConverter.ToUInt16(b,i);}
   i+=n+(n&1);
  }
  if(i!=b.Length||exit<1||exit>3)return aborted;
  if(stat<0||BitConverter.ToUInt16(b,stat+12)!=122)return aborted;
  // Verified on the CD simulator with both death-dialog choices and an ejection.
  // Even Abort (4) can return JETS=1. Never charge a sortie on that path.
  if(exit==2||exit==3){
   if(jets!=1)return aborted;
   stage="failure";return exit==3?"Mission failed. Pilot killed and aircraft lost.":"Mission failed. Pilot ejected and aircraft lost.";
  }
  if(BitConverter.ToUInt16(b,stat+14)==1){stage="failure";return "Mission failed. A protected unit was lost.";}
  if(exit==1&&BitConverter.ToUInt16(b,stat)==1){stage="success";return "Mission accomplished. All required objectives completed.";}
  return aborted;
 }
 public string Apply(string folder,bool hard,bool enhanced){
  Check(Engine.Studio&&folder==Engine.Profile);
  string sub=Path.Combine(folder,"DRILL12"),disc=(hard?"FLOPPY":"CD")+".ISO";
  string dest=Path.Combine(folder,"CUSTOM.ISO");
  if(File.Exists(dest))Check((File.GetAttributes(dest)&FileAttributes.ReparsePoint)==0);
  // Replace only the previous Studio output, never the verified images.
  if(File.Exists(dest))File.Delete(dest);
  File.Copy(Path.Combine(folder,disc),dest);
  using(var image=new FileStream(dest,FileMode.Open,FileAccess.ReadWrite,FileShare.None)){
   Edit(image);
   if(design!=null)StudioRadio.Apply(folder,image,design.radio);
  }
  File.WriteAllBytes(Path.Combine(sub,"OP2MISN.IFF"),inventory);
  if(design!=null){
   var region=Practice.All.First(m=>m.pack==design.pack&&m.page>0);
   string local=Path.Combine(sub,region.pack),result=Path.Combine(sub,"MISN2OP.IFF");
   foreach(var p in new[]{local,result})if(File.Exists(p)){
    Check((File.GetAttributes(p)&FileAttributes.ReparsePoint)==0);
    File.Delete(p); // Private scratch copy and old report only.
   }
   using(var input=new BinaryReader(File.OpenRead(Path.Combine(folder,disc)))){
    input.BaseStream.Position=region.offset;var bytes=input.ReadBytes(region.length);
    Check(bytes.Length==region.length);File.WriteAllBytes(local,bytes);
   }
  }
  if(CustomMap)File.WriteAllBytes(Path.Combine(sub,Template.pack),map);
  string cfg=Path.Combine(folder,enhanced?"FDVIEW.conf":"FD12.conf");
  string text=File.ReadAllText(cfg);Check(text.Contains(disc));
  text=text.Replace(disc,"CUSTOM.ISO");
  File.WriteAllText(cfg,text,Encoding.ASCII);
  return enhanced&&CustomMap?Observer(folder,disc,text):folder;
 }
}
