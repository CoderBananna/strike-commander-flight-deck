using System;
using System.IO;
using System.Linq;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;
using System.Threading.Tasks;
using Forms=System.Windows.Forms;

partial class Flight {
 Neo.Copy neo=new Neo.Copy();
 Neo.Release release;
 bool neoChanging;
 void NeoMessage(string text,bool error=false){
  var t=Get<TextBlock>("NeoNote");t.Text=text;t.ToolTip=text;t.Foreground=Tint(error?"#FFC889":"#A7E6DC");
 }
 void RefreshNeo(){
  neoChanging=true;
  try{
   neo=new Neo.Copy();
   try{neo=Neo.Read();}catch(Exception ex){NeoMessage(ex.Message,true);return;}
   Get<Button>("NeoPlay").IsEnabled=neo.Ready;
   Get<Button>("NeoFolder").IsEnabled=Directory.Exists(neo.folder);
   Get<TextBlock>("NeoLocal").Text=neo.Ready?neo.Label:neo.folder==null?"Not installed":"Folder missing";
   var disc=Get<TextBlock>("NeoDisc");
   disc.Text=neo.Ready?neo.source+"   /   SC.DAT":Folder==""||Folder!=trusted?"Select a game in Settings":File.Exists(Path.Combine(Folder,"goggame-1207659195.info"))?"GOG   /   Ready to pair":"Steam or CD   /   Ready to pair";
   disc.ToolTip=neo.Ready?neo.folder:Folder;
   Get<TextBlock>("NeoLatest").Text=release==null?"Not checked":release.version;
   var install=Get<Button>("NeoInstall");
   install.IsEnabled=release==null||!release.Same(neo);
   install.Content=!install.IsEnabled?"Up to date":neo.Ready?"Install separately…":"Install latest…";
   for(int i=0;i<3;i++){
    var radio=Get<RadioButton>("Neo"+i);
    radio.IsChecked=neo.variant==i;
    radio.IsEnabled=neo.Ready&&File.Exists(Path.Combine(neo.folder,Neo.Apps[i]));
   }
   Get<Button>("NeoPlay").Content="Play "+Neo.Names[neo.variant];
   NeoMessage(neo.Ready?"NeoSC can use your game files now. It keeps its own saves and settings. Use the original engine for Flight Deck missions and repairs.":
    "Install the latest Windows release in a folder you choose, or locate an existing copy. Flight Deck pairs it with your original CD data.");
  }finally{neoChanging=false;}
 }
 string ChooseNeo(bool install){
  using(var pick=new Forms.FolderBrowserDialog()){
   pick.ShowNewFolderButton=install;
   pick.Description=install?"Choose where to install NeoSC. Flight Deck puts this version and a copy of SC.DAT in a new folder. Your earlier versions and saves stay where they are.":"Select a trusted NeoSC folder. If SC.DAT is missing, Flight Deck will copy it from your game.";
   if(Directory.Exists(neo.folder))pick.SelectedPath=Path.GetDirectoryName(neo.folder);
   return pick.ShowDialog()==Forms.DialogResult.OK?pick.SelectedPath:null;
  }
 }
 async void NeoAction(string action){
  if(working||busySteam||sheetName!="NeoPane")return;
  var panel=Get<Grid>("NeoPane");string game=Folder;
  working=true;panel.IsEnabled=false;
  try{
   if(action=="NeoPlay"){
    NeoMessage("Checking the paired files…");
    var launchInfo=await Task.Run(()=>Neo.Start(neo));
    using(var proc=Process.Start(launchInfo)){
     win.WindowState=WindowState.Minimized;
     try{await Task.Run(()=>proc.WaitForExit());}
     finally{win.WindowState=WindowState.Normal;win.Activate();}
     if(proc.ExitCode!=0)throw new IOException("NeoSC exited with code 0x"+proc.ExitCode.ToString("X8")+". Try another edition or review the release notes.");
    }
    NeoMessage("NeoSC closed. Welcome back to Flight Deck.");return;
   }
   if(action=="NeoCheck"||action=="NeoInstall"){
    NeoMessage("Checking Rémi’s latest stable Windows release…");
    release=await Neo.Latest();RefreshNeo();
    if(release.Same(neo)){NeoMessage("You have the latest NeoSC release. No changes made.");return;}
    if(action=="NeoCheck"){
     NeoMessage(neo.Ready?"NeoSC "+release.version+" is available. Install in a separate folder to keep your current version and saves.":"NeoSC "+release.version+" is ready to install. Choose Install latest to pick a folder.");return;
    }
   }
   bool install=action=="NeoInstall";
   var folder=ChooseNeo(install);if(folder==null)return;
   NeoMessage("Checking NeoSC and your original CD…");
   var next=install?await Task.Run(()=>Neo.Install(release,folder,game,neo,x=>win.Dispatcher.Invoke(()=>NeoMessage(x)))):
      await Task.Run(()=>Neo.Locate(folder,game,neo.variant,true));
   Neo.Save(next);RefreshNeo();
   NeoMessage("Ready to play. "+next.folder+"   •   Use Locate to return to a previous copy.");
  }catch(Exception ex){NeoMessage(ex.Message,true);}
  finally{working=false;panel.IsEnabled=true;FocusPad(neo.Ready?"NeoPlay":"NeoInstall");}
 }
 void WireNeo(){
  foreach(var key in new[]{"NeoPlay","NeoCheck","NeoInstall","NeoLocate"}){
   string action=key;Get<Button>(key).Click+=(s,e)=>NeoAction(action);
  }
  Get<Button>("NeoProject").Click+=(s,e)=>OpenWeb(Neo.Project);
  Get<Button>("NeoReport").Click+=(s,e)=>OpenWeb(ReleaseStatus.Issues);
  Get<Button>("NeoNotes").Click+=(s,e)=>OpenWeb(Neo.Project+"/releases/latest");
  Get<Button>("NeoFolder").Click+=(s,e)=>Open(neo.folder);

  for(int i=0;i<3;i++){
   int id=i;
   Get<RadioButton>("Neo"+i).Checked+=(s,e)=>{
    if(neoChanging||working)return;
    try{
     neo.variant=id;Neo.Save(neo);
     Get<Button>("NeoPlay").Content="Play "+Neo.Names[id];
     NeoMessage("Selected "+Neo.Names[id]+" for this launcher and the dedicated NeoSC Steam shortcut.");
    }catch(Exception ex){RefreshNeo();NeoMessage(ex.Message,true);}
   };
  }
 }
}
