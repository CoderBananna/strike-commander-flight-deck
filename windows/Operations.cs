using System.Threading.Tasks;
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Management;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Text.RegularExpressions;

internal sealed class Waypoint {
 public string name {get;set;} public int x {get;set;} public int y {get;set;}
}
internal sealed class Checkpoint {
 public byte stage {get;set;} public byte after {get;set;} public byte room {get;set;}
 public byte days {get;set;} public int[] flags {get;set;} public int[] wins {get;set;}
}
internal sealed class Mission {
 public Checkpoint checkpoint {get;set;}
 public string code {get;set;} public string title {get;set;} public string world {get;set;}
 public string brief {get;set;} public string pay {get;set;} public string jet {get;set;}
 public string stores {get;set;} public string contact {get;set;} public string pack {get;set;}
 public int offset {get;set;} public int length {get;set;} public int page {get;set;}
 public int[] scan {get;set;} public string load {get;set;} public Waypoint[] nav {get;set;}
 public string Summary {get{return code+"   "+world+"   "+jet;}}
}
internal static class ConnectedPad {
 internal static string Identify(string ids){
  ids=ids.ToUpperInvariant();
  if(Regex.IsMatch(ids,@"VID_28DE&PID_(130[0-9A-F]|12D[0-9A-F])|TRITON"))return "triton";
  if(Regex.IsMatch(ids,@"VID_28DE&PID_(1102|1106|1142)|GORDON"))return "steamcontroller_gordon";
  if(Regex.IsMatch(ids,@"VID_045E&PID_(028E|028F|0719)|XBOX 360"))return "xbox360";
  if(Regex.IsMatch(ids,@"VID_045E&PID_(02D1|02DD|02E[03A]|02F[DF]|0B[012][0-9A-F])|XBOX|XINPUT"))return "xboxone";
  if(Regex.IsMatch(ids,@"VID_28DE&PID_120[5-9]|NEPTUNE|STEAM DECK"))return "neptune";
  return "triton";
 }
 internal static string Detect(){
  try{
   var ids=new StringBuilder();
   using(var search=new ManagementObjectSearcher("SELECT Name,PNPDeviceID FROM Win32_PnPEntity WHERE ConfigManagerErrorCode=0"))
   using(var items=search.Get()){
    foreach(ManagementObject item in items)using(item)ids.AppendLine(item["PNPDeviceID"]+" "+item["Name"]);
   }
   return Identify(ids.ToString());
  }catch{return "triton";}
 }
}

internal static class PilotFile {
 internal static readonly int[] Slots={367,373,375,377,379,381,369,371,383};
 internal static readonly string[] Stores={"AIM-9J","Durandal","Mk 20","Mk 82","GBU-15","Pods","AIM-9M","AGM-65D","AMRAAM"};
 internal static byte[] Start(){
  var b=new byte[597];
  Encoding.ASCII.GetBytes("SCB1.22").CopyTo(b,0);
  b[8]=1;b[9]=255;b[10]=20;b[386]=1;b[388]=1;b[390]=1;b[391]=4;b[392]=1;b[393]=22;b[394]=13;
  b[397]=220;b[398]=5;
  byte[] squad={1,0,30,0,6,0,1,0,11,0,27,0,1,0,12,0,18,0,1,0,22,0,13,0,1,0,16,0,17,0,1,0,19,0,16,0,1,0,33,0,48,0,1,0};
  squad.CopyTo(b,413);
  for(int i=580;i<587;i++)b[i]=1;b[592]=1;
  return Customize(b,"Alex","West","Echo",new int[]{44,16,36,44,2,10});
 }
 internal static byte[] NewPilot(bool expansion){
  if(!expansion)return Start();
  // TO1 has one more status byte, different pilot records and its own initial stores.
  var b=new byte[598];
  Encoding.ASCII.GetBytes("SCB1.22").CopyTo(b,0);
  b[7]=255;b[9]=1;b[10]=14;
  for(int i=385;i<=391;i+=2)b[i]=255;
  BitConverter.GetBytes(23000).CopyTo(b,393);
  BitConverter.GetBytes(2000).CopyTo(b,397);
  byte[] squad={1,0,3,0,0,0,1,0,0,0,2,0,1,0,1,0,1,0,1,0,1,0,6,0,1,0,3,0,0,0,1};
  squad.CopyTo(b,413);
  for(int i=580;i<=587;i++)b[i]=1;
  b[593]=2;
  return Customize(b,"Alex","West","Echo",new int[]{48,6,22,48,4,12,20,18,12});
 }
 internal static bool Supported(byte[] b){return (b.Length==597||b.Length==598)&&Encoding.ASCII.GetString(b,0,7)=="SCB1.22";}
 internal static string Dollars(byte[] b){
  return (1000L*BitConverter.ToInt32(b,393)).ToString("N0",System.Globalization.CultureInfo.InvariantCulture);
 }
 internal static int Cash(byte[] template,string value){
  string s=value.Trim().TrimStart('$').Trim();
  if(s==Dollars(template))return BitConverter.ToInt32(template,393);
  int amount;
  if(!Regex.IsMatch(s,@"\A(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)\z")||
      !Int32.TryParse(s.Replace(",",""),out amount)||amount>999999000||amount%1000!=0)
    throw new InvalidDataException("Enter $0 to $999,999,000 in steps of $1,000.");
  return amount/1000;
 }
 internal static byte[] Progress(byte[] template,Mission mission,string dollars){
  if(!Supported(template))throw new InvalidDataException("Choose a supported CD save.");
  bool to=template.Length==598;
  int cash=Cash(template,dollars);
  var b=(byte[])template.Clone();
  if(mission!=null){
   Checkpoint p=mission.checkpoint;
   if(p==null||to!=(mission.page==0))throw new InvalidDataException("Choose a checkpoint in this campaign.");
   // Start with compatible story and roster data. Never carry plot flags across branches.
   b=NewPilot(to);
   Buffer.BlockCopy(template,457,b,457,60);
   Buffer.BlockCopy(template,367,b,367,18);
   b[7]=255;b[8]=p.stage;b[9]=p.after;b[10]=p.room;
   foreach(int f in p.flags)b[11+f]=1;
   foreach(int w in p.wins)b[267+w]=1;
   b[to?593:592]=p.days;
  }
  BitConverter.GetBytes(cash).CopyTo(b,393);
  return b;
 }
 internal static string Read(byte[] b,int i){return Encoding.ASCII.GetString(b,i,20).Split('\0')[0];}
 internal static byte[] Customize(byte[] input,string first,string last,string call,int[] counts){
  if(!Supported(input)||(counts.Length!=6&&counts.Length!=9))throw new InvalidDataException("Choose a supported CD save.");
  var b=(byte[])input.Clone();
  string[] names={last.Trim(),first.Trim(),call.Trim()};
  for(int i=0;i<3;i++){
   if(!Regex.IsMatch(names[i],@"\A[ A-Za-z0-9.'_-]{1,19}\z"))throw new InvalidDataException("Use 1 to 19 English letters, numbers or simple punctuation for each pilot field.");
   Array.Clear(b,457+20*i,20);Encoding.ASCII.GetBytes(names[i]).CopyTo(b,457+20*i);
  }
  for(int i=0;i<counts.Length;i++){
   if(counts[i]<0||counts[i]>999)throw new InvalidDataException("Each inventory count must be between 0 and 999.");
   BitConverter.GetBytes((ushort)counts[i]).CopyTo(b,Slots[i]);
  }
  return b;
 }
 internal static string Alias(string folder,string label,bool to=false){
  string s=Regex.Replace(label.ToUpperInvariant(),"[^A-Z0-9_-]","");
  if(s==""||Regex.IsMatch(s,"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$"))s="PILOT";
  for(int i=0;i<10000;i++){
   string suffix=i==0?"":i.ToString(),n=s.Substring(0,Math.Min(s.Length,8-suffix.Length))+suffix+(to?".TO1":".SAV");
   if(!File.Exists(Path.Combine(folder,Path.ChangeExtension(n,to?".SAV":".TO1")))&&!File.Exists(Path.Combine(folder,Path.ChangeExtension(n,".fdname")))&&!File.Exists(Path.Combine(folder,n))&&!Directory.Exists(Path.Combine(folder,n)))return n;
  }
  throw new IOException("No free save slot. Back up and archive older saves.");
 }
 internal static string Create(string folder,string label,string expected,byte[] data){
  if(!Supported(data)||String.IsNullOrWhiteSpace(label))throw new InvalidDataException("Enter a save name.");
  string name=Alias(folder,label,data.Length==598);
  if(name!=expected)throw new IOException("The available slot changed. Check the new filename and try again.");
  string path=Path.Combine(folder,name);
  using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None)){f.Write(data,0,data.Length);f.Flush(true);}
  if(!File.ReadAllBytes(path).SequenceEqual(data))throw new IOException("Save verification failed.");
  return name;
 }
}
partial class Flight{
 bool tactical,saveExpansion;
 Mission current;
 string guideFile;
 const string BookHash="bed059d0dceaa96af0d9a7fa62417f49d6cb5193061a42d630bd35fac7b3cf62";
 void OpenMissions(){
  guideFile=null;
  try{if(docs[3]!=null&&Engine.Hash(docs[3]).Equals(BookHash,StringComparison.OrdinalIgnoreCase))guideFile=docs[3];}catch(IOException){}
  Get<Grid>("Panel12").Visibility=Visibility.Visible;
  Get<TextBox>("FindSortie").Text="";
  RefreshList();Get<ListBox>("Sorties").Focus();
 }
 void RefreshList(){
  var box=Get<ListBox>("Sorties");
  string term=Get<TextBox>("FindSortie").Text.Trim();
  Get<TextBlock>("SearchHint").Visibility=term.Length>0?Visibility.Hidden:Visibility.Visible;
  Get<Button>("BaseGame").Background=Tint(tactical?"#172B3B":"#20625F");
  Get<Button>("AddOn").Background=Tint(!tactical?"#172B3B":"#20625F");
  box.Items.Clear();
  foreach(var m in Practice.All.Where(m=>(m.page==0)==tactical&&(m.Summary+" "+m.title+" "+m.brief).IndexOf(term,StringComparison.OrdinalIgnoreCase)>=0)){
   var panel=new StackPanel();
   panel.Children.Add(new TextBlock{Text=m.Summary.ToUpperInvariant(),FontFamily=new FontFamily("Consolas"),FontSize=13,Foreground=Tint("#7CDBD3")});
   panel.Children.Add(new TextBlock{Text=m.title,FontSize=15,Margin=new Thickness(0,3,0,0),TextTrimming=TextTrimming.CharacterEllipsis,Foreground=Brushes.White});
   var item=new ListBoxItem{Tag=m,Content=panel};
   System.Windows.Automation.AutomationProperties.SetName(item,m.Summary+" "+m.title);
   box.Items.Add(item);
  }
  Get<Button>("FlyChosen").IsEnabled=box.Items.Count>0;
  if(box.Items.Count>0){box.SelectedIndex=0;box.ScrollIntoView(box.Items[0]);}
  else {
   current=null;Get<Image>("GuideMap").Source=null;Get<Canvas>("NavMap").Children.Clear();
   foreach(string id in new[]{"AreaTag","Jet","Munitions","Pay","Intel","TaskText","MapLabel"})Get<TextBlock>(id).Text="";
   Get<TextBlock>("BriefTitle").Text="No match. Try another search.";
   Get<Button>("FlyChosen").Content="Fly mission";
  }
 }
 void SelectMission(Mission m){
  current=m;
  Get<TextBlock>("AreaTag").Text=(m.code+"   /   "+m.world+"   /   "+(m.page==0?"Tactical Operations":"Strike Commander")).ToUpperInvariant();
  Get<TextBlock>("BriefTitle").Text=m.title;
  Get<TextBlock>("TaskText").Text=m.brief;
  Get<TextBlock>("Munitions").Text=m.load.Replace(" 9J"," AIM-9J").Replace(" 9M"," AIM-9M");
  Get<TextBlock>("Intel").Text=m.contact;
  Get<TextBlock>("Jet").Text=m.jet;
  Get<TextBlock>("Pay").Text=m.page==0?"Not listed":m.pay;
  Get<Button>("FlyChosen").Content="Fly mission "+m.code+"   ›";
  var picture=Get<Image>("GuideMap");picture.Source=null;
  var canvas=Get<Canvas>("NavMap");canvas.Children.Clear();
  var frame=Get<Border>("MapFrame");frame.Cursor=Cursors.Arrow;frame.ToolTip=null;
  if(guideFile!=null&&m.scan.Length==6){
   try{
    var a=m.scan;
    using(var file=File.OpenRead(guideFile)){
     file.Position=a[0];
     using(var stream=new MemoryStream(new BinaryReader(file).ReadBytes(a[1]))){
      var raw=BitmapFrame.Create(stream,BitmapCreateOptions.PreservePixelFormat,BitmapCacheOption.OnLoad);
      var img=new CroppedBitmap(raw,new Int32Rect(a[2]*raw.PixelWidth/1000,a[3]*raw.PixelHeight/1000,(a[4]-a[2])*raw.PixelWidth/1000,(a[5]-a[3])*raw.PixelHeight/1000));
      img.Freeze();picture.Source=img;
     }
    }
    Get<TextBlock>("MapLabel").Text="Playtesters’ Guide   /   PDF "+m.page+"    ·    Click to enlarge";
    frame.Cursor=Cursors.Hand;frame.ToolTip="Enlarge mission map";return;
   }catch(Exception){picture.Source=null;}
  }
  Get<TextBlock>("MapLabel").Text=m.page==0?"Navigation points   /   Tactical Operations":m.scan.Length==0?"Base location   /   No guide map for this flight":"Map requires the Steam Playtesters’ Guide · PDF "+m.page;
  Plot(m,canvas);
 }
 void Plot(Mission m,Canvas canvas){
  for(int i=0;i<11;i++)canvas.Children.Add(new System.Windows.Shapes.Line{X1=35*i,X2=35*i,Y1=0,Y2=206,Stroke=Tint("#18313F")});
  for(int i=0;i<6;i++)canvas.Children.Add(new System.Windows.Shapes.Line{X1=0,X2=360,Y1=i*36,Y2=i*36,Stroke=Tint("#18313F")});
  if(m.nav.Length==0){var text=new TextBlock{Text="Open the guide at PDF page "+m.page,Foreground=Tint("#8BB6C6")};Canvas.SetLeft(text,65);Canvas.SetTop(text,91);canvas.Children.Add(text);return;}
  int xmin=m.nav.Min(v=>v.x),xmax=m.nav.Max(v=>v.x),ymin=m.nav.Min(v=>v.y),ymax=m.nav.Max(v=>v.y);
  double scale=Math.Min(238.0/Math.Max(xmax-xmin,1),150.0/Math.Max(ymax-ymin,1));
  var used=new List<Rect>();
  foreach(var p in m.nav){
   double x=175+(p.x-(xmin+xmax)/2.0)*scale,y=102-(p.y-(ymin+ymax)/2.0)*scale;
   var dot=new System.Windows.Shapes.Ellipse{Width=10,Height=10,Stroke=Tint("#FFBD69"),StrokeThickness=2,ToolTip=p.name};
   Canvas.SetLeft(dot,x-5);Canvas.SetTop(dot,y-5);canvas.Children.Add(dot);
   var label=new TextBlock{Text=p.name,Foreground=Tint("#9CE7DB"),FontSize=13,Background=Tint("#09151E")};
   label.Measure(new Size(360,206));double w=label.DesiredSize.Width;
   double u=Math.Max(3,Math.Min(355-w,x+(x>210?-w-9:10)));
   foreach(int offset in new[]{-9,10,-28,29,-47,48,-66,67}){
    var r=new Rect(u,y+offset,w+3,18);
    if(r.Y<0||r.Bottom>206||used.Any(v=>v.IntersectsWith(r)))continue;
    used.Add(r);Canvas.SetLeft(label,u);Canvas.SetTop(label,r.Y);canvas.Children.Add(label);break;
   }
  }
 }
 readonly List<TextBox> quantities=new List<TextBox>();
 byte[] template;
 string aliasName;
 void WireOperations(){
  Get<Button>("BaseGame").Click+=(o,e)=>ChooseGame(false);
  Get<Button>("AddOn").Click+=(o,e)=>ChooseGame(true);
  Get<ListBox>("Sorties").SelectionChanged+=(o,e)=>{
   var item=Get<ListBox>("Sorties").SelectedItem as ListBoxItem;
   if(item!=null)SelectMission((Mission)item.Tag);
  };
  Get<TextBox>("FindSortie").TextChanged+=(o,e)=>RefreshList();
  Get<Button>("FlyChosen").Click+=(o,e)=>{if(current!=null)Fly12(current.code);};
  Get<Border>("MapFrame").MouseLeftButtonUp+=(o,e)=>{
   if(Get<Image>("GuideMap").Source==null)return;
   Get<Image>("Enlarged").Source=Get<Image>("GuideMap").Source;
   Get<Grid>("Zoom").Visibility=Visibility.Visible;
   Get<Grid>("Zoom").Focusable=true;Get<Grid>("Zoom").Focus();e.Handled=true;
  };
  Get<Grid>("Zoom").MouseLeftButtonUp+=(o,e)=>Get<Grid>("Zoom").Visibility=Visibility.Collapsed;
  foreach(string label in PilotFile.Stores){
   var row=new StackPanel{Margin=new Thickness(5,5,5,3)};
   row.Children.Add(new TextBlock{Text=label,FontSize=15,Foreground=Tint("#BED7E8"),Margin=new Thickness(0,0,0,4)});
   var number=new TextBox{MaxLength=3,ToolTip="0 to 999"};
   System.Windows.Automation.AutomationProperties.SetName(number,label);
   quantities.Add(number);row.Children.Add(number);Get<System.Windows.Controls.Primitives.UniformGrid>("Stocks").Children.Add(row);
  }
  Get<Button>("PilotSC").Click+=(o,e)=>ShowGenerator(false);
  Get<Button>("PilotTO").Click+=(o,e)=>ShowGenerator(true);
  Get<ComboBox>("ProgressPoint").SelectionChanged+=(o,e)=>CheckpointHelp();
  Get<Button>("SaveLab").Click+=(o,e)=>{
   if(working||trusted==""||Folder!=trusted){Status("Select a verified game folder first.",false);return;}
   try{ShowGenerator(tactical);}catch(Exception ex){Error(ex);}
  };
  Get<Button>("BackSave").Click+=(o,e)=>CloseGenerator();
  Get<Button>("OpenPilot").Click+=(o,e)=>{if(Directory.Exists(Engine.Profile))Open(Engine.Profile);else Notice("This folder appears when you create your first pilot.",true);};
  Get<TextBox>("Slot").TextChanged+=(o,e)=>UpdateAlias();
  Get<ComboBox>("BasedOn").SelectionChanged+=(o,e)=>{
   var item=Get<ComboBox>("BasedOn").SelectedItem as ComboBoxItem;
   if(item==null)return;
   template=(byte[])item.Tag;
   Get<TextBox>("Family").Text=PilotFile.Read(template,457);
   Get<TextBox>("Given").Text=PilotFile.Read(template,477);
   Get<TextBox>("Callsign").Text=PilotFile.Read(template,497);
   Get<TextBox>("Funds").Text=PilotFile.Dollars(template);
   var points=Get<ComboBox>("ProgressPoint");points.Items.Clear();
   bool copy=Get<ComboBox>("BasedOn").SelectedIndex>0;
   if(copy)points.Items.Add(new ComboBoxItem{Content="Keep saved progress and story choices"});
   foreach(var m in Practice.All.Where(m=>m.checkpoint!=null&&(m.page==0)==saveExpansion)){
    var entry=new ComboBoxItem{Content=m.code+"   /   "+m.world+"   ·   "+m.title,Tag=m};
    points.Items.Add(entry);
   }
   points.SelectedIndex=0;SetStock(0);CheckpointHelp();UpdateAlias();
  };
  Get<Button>("Original").Click+=(o,e)=>SetStock(0);
  Get<Button>("Supply").Click+=(o,e)=>SetStock(1);
  Get<Button>("FullKit").Click+=(o,e)=>SetStock(2);
  Get<Button>("Generate").Click+=(o,e)=>GeneratePilot();
 }
 void CheckpointHelp(){
  var item=Get<ComboBox>("ProgressPoint").SelectedItem as ComboBoxItem;
  if(item==null)return;
  var m=item.Tag as Mission;
  string help=m==null?"Retains your original progress, roster and choices in the new copy.":
   Get<ComboBox>("BasedOn").SelectedIndex>0?"Changing mission starts a fresh story checkpoint with your pilot details, cash and stores.":
   "Load this pilot in "+(saveExpansion?"Tactical Operations":"Strike Commander")+". Select the aircraft to fly.";
  if(m!=null&&m.code=="14A")help="14B follows a successful 14A automatically. To practise 14B on its own, use Jump to Mission.";
  if(m!=null&&m.code=="5A")help="Select the truck to travel to the strike base. The briefing leads into 5A.";
  Get<TextBlock>("CheckpointHelp").Text=help;
 }
 void ChooseGame(bool expansion){
  tactical=expansion;Get<TextBox>("FindSortie").Clear();RefreshList();
 }
 void CloseGenerator(){Get<Grid>("SavePane").Visibility=Visibility.Collapsed;Get<Button>("SaveLab").Focus();}
 void Notice(string s,bool good){var t=Get<TextBlock>("SaveNotice");t.Text=s;t.Foreground=Tint(good?"#8CE3D3":"#FFC283");}
 void SetStock(int mode){
  for(int i=0;i<quantities.Count;i++){
   int stock=BitConverter.ToUInt16(template,PilotFile.Slots[i]);
   quantities[i].Text=(mode==0?stock:mode==1?Math.Max(stock,50):Math.Max(stock,150)).ToString();
  }
 }
 void UpdateAlias(){
  var name=Get<TextBox>("Slot").Text.Trim();
  aliasName=PilotFile.Alias(Engine.Profile,name,saveExpansion);
  Get<TextBlock>("Alias").Text="IN GAME   /   "+aliasName;
  Get<Button>("Generate").IsEnabled=name!=""&&!working;
 }
 void ShowGenerator(bool expansion=false){
  saveExpansion=expansion;
  Get<Button>("PilotSC").Background=Tint(expansion?"#172B3B":"#20625F");
  Get<Button>("PilotTO").Background=Tint(!expansion?"#172B3B":"#20625F");
  var box=Get<ComboBox>("BasedOn");box.Items.Clear();
  box.Items.Add(new ComboBoxItem{Content=expansion?"New pilot   /   Tactical Operations":"New pilot   /   Strike Commander",Tag=PilotFile.NewPilot(expansion)});
  if(Directory.Exists(Engine.Profile)){
   foreach(var file in Directory.GetFiles(Engine.Profile,expansion?"*.TO1":"*.SAV").OrderByDescending(x=>File.GetLastWriteTimeUtc(x))){
    if((File.GetAttributes(file)&FileAttributes.ReparsePoint)!=0||new FileInfo(file).Length!=(expansion?598:597))continue;
    var data=File.ReadAllBytes(file);if(!PilotFile.Supported(data))continue;
    var label=Path.GetFileName(file);
    string side=Path.ChangeExtension(file,".fdname");
    if(File.Exists(side)&&new FileInfo(side).Length<512&&(File.GetAttributes(side)&FileAttributes.ReparsePoint)==0)label+="    /    "+File.ReadAllText(side);
    box.Items.Add(new ComboBoxItem{Content=label,Tag=data});
   }
  }
  box.SelectedIndex=0;
  Get<Grid>("SavePane").Visibility=Visibility.Visible;
  Notice("Creates a new file. Existing saves stay untouched.",true);
  UpdateAlias();Get<TextBox>("Slot").Focus();Get<TextBox>("Slot").SelectAll();
 }
 async void GeneratePilot(){
  if(working||trusted==""||trusted!=Folder)return;

  try{
   var counts=quantities.Select(q=>{int n;return Int32.TryParse(q.Text,out n)?n:-1;}).ToArray();
   string label=Get<TextBox>("Slot").Text.Trim(),expected=aliasName;
   var point=Get<ComboBox>("ProgressPoint").SelectedItem as ComboBoxItem;
   if(point==null)throw new InvalidDataException("Choose a mission or keep your saved progress.");
   var selected=PilotFile.Progress(template,point.Tag as Mission,Get<TextBox>("Funds").Text);
   var data=PilotFile.Customize(selected,Get<TextBox>("Given").Text,Get<TextBox>("Family").Text,Get<TextBox>("Callsign").Text,counts);
   if(!Directory.Exists(Engine.Profile)){
    string source=trusted;bool hard=Hard;
    Lock(true);Get<Grid>("SavePane").IsEnabled=false;
    try{await Task.Run(()=>Engine.Prepare(source,hard));}finally{Lock(false);Get<Grid>("SavePane").IsEnabled=true;}
   }
   if(!File.Exists(Path.Combine(Engine.Profile,"flight-deck.version")))throw new IOException("Launch Flight Deck once to initialise your profile.");
   string file=PilotFile.Create(Engine.Profile,label,expected,data);
   string message="Created "+file+". Choose Load Game in "+(saveExpansion?"Tactical Operations.":"Strike Commander.");
   try{
    using(var f=new FileStream(Path.Combine(Engine.Profile,Path.ChangeExtension(file,".fdname")),FileMode.CreateNew,FileAccess.Write))
    using(var w=new StreamWriter(f,new UTF8Encoding(false)))w.Write(label);
   }catch(IOException){message+=" Only the DOS name was saved.";}
   ShowGenerator(saveExpansion);Notice(message,true);Library(trusted);
  }catch(Exception ex){Notice(ex.Message,false);UpdateAlias();}
 }
}
