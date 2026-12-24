using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Threading.Tasks;

partial class Flight {
 readonly Dictionary<string,string[][]> sheets=new Dictionary<string,string[][]>{
  {"NeoPane",Rows("NeoPaneBack","NeoReport","Neo0 Neo1 Neo2","NeoPlay NeoCheck NeoInstall NeoLocate","NeoFolder NeoProject NeoNotes")},
  {"Preflight",Rows("PreflightBack","CD Floppy","Enhanced Distant","MusicChoice FlightRomHelp","FeedbackOpen","FlyNow","MatchInput")},
  {"FeedbackPane",Rows("FeedbackPaneBack","BurnerRumble LandingRumble","GearRumble DamageRumble","WeaponRumble CMRumble","CMHud","GripRadio")},
  {"RomPane",Rows("RomPaneBack","RomExamples","AddRoms")},
  {"PadPane",Rows("PadPaneBack","FlightDevice Identify","Digital Analog","Calibrate Assist","ButtonPreset ExtremeAuto","CardChoice","Controls PrintCards")},
  {"AssetPane",Rows("AssetPaneBack","Studio Cinema","Maps Workshop","Music","StudioRomImport StudioRomHelp")},
  {"ConfigPane",Rows("ConfigPaneBack","Browse Detect DetectGog","ImportCD CDGuide","ConfigRomImport ConfigRomHelp","WindowMode Saves RumbleLab Diagnostic")},
  {"LibraryPane",Rows("LibraryPaneBack","Book0","Book1","Book2","Book3","Book4","Book5","Extras RefreshBooks")}
 };
 readonly Dictionary<string,string> openers=new Dictionary<string,string>{
  {"NeoPane","NeoOpen"},{"Preflight","Launch"},{"PadPane","Pads"},{"AssetPane","Archive"},{"LibraryPane","LibraryPaneOpen"},{"ConfigPane","Settings"}
 };
 string sheetName,selectedMission;
 bool full,selectedTrial,fromMission;
 void ExplainControls(DependencyObject parent){
  foreach(var child in LogicalTreeHelper.GetChildren(parent)){
   var view=child as FrameworkElement;if(view==null)continue;
   var button=view as System.Windows.Controls.Primitives.ButtonBase;
   if(view.ToolTip==null){
    string text;
    if(help.TryGetValue(view.Name,out text))view.ToolTip=text;
    else if(button!=null&&button.Content is string)
     view.ToolTip=view.Name.Contains("Back")?"Return to the previous screen.":button.Content;
   }
   if(view.ToolTip!=null){
    ToolTipService.SetShowOnDisabled(view,true);
    ToolTipService.SetShowDuration(view,17000);
   }
   ExplainControls(view);
  }
 }
 static readonly Dictionary<string,string> help=new Dictionary<string,string>{
  {"Launch","Check your graphics, Steam Input layout and final duel settings before take-off."},
  {"Practice","Practise any of the 76 missions without changing your campaign."},
  {"Pads","Choose how the stick steers, calibrate it or print your controller diagram."},
  {"SaveLab","Create a new pilot with your choice of mission, cash and stores."},
  {"Designer","Build a mission in your browser. You can even record your own radio calls."},
  {"Campaigns","We scripted Operation Southwind and recorded our own radio calls. Fly it or build your own campaign."},
  {"Archive","Play music, watch films, inspect models or edit maps and missions."},
  {"LibraryPaneOpen","Read the manuals and extras supplied with your own copy."},
  {"Integration","Quit Steam first, then add or update the Flight Deck shortcut and controller layout."},
  {"NeoOpen","Try Rémi Léonard’s separate engine rebuild. Support is experimental."},
  {"Settings","Find your CD edition, switch display mode or open your saves."},
  {"Manual","Open the offline guide, mission walkthrough and project history."},
  {"CheckUpdates","Check GitHub for updates. You decide whether to download them."},
  {"Exit","Close Flight Deck. Save your Studio work first."},
  {"Controls","Open the diagram for the connected controller."},
  {"PrintCards","Print the diagram for the connected controller."},
  {"FlyNow","Launch using these settings."},
  {"CD","Keep the CD version’s loadout for the last duel."},
  {"Floppy","Give Prideaux his flares and chaff back for the last duel."},
  {"Calibrate","Measure your stick travel or restore recommended defaults."},
  {"Studio","Compare original and enhanced models from the game files."},
  {"Maps","Inspect regions, terrain and mission locations."},
  {"Cinema","Watch all 16 CD films with the original dialogue, music and effects."},
  {"Workshop","Adapt an existing game mission and loadout."},
  {"NeoReport","Report an integration issue to Flight Deck on GitHub."},
  {"NeoCheck","Check for a new libRealSpace release on request."},
  {"NeoInstall","Set up a separate Windows installation using your own copy of SC.DAT."},
  {"NeoLocate","Pair an existing NeoSC installation with your CD data."},
  {"NeoPlay","Play the selected build with its own settings and saves."},
  {"ImportCD","Read your CD or open a disc image. Flight Deck sets up DOSBox for you."},
  {"CDGuide","Read the CD setup instructions, including how to install by hand."},
  {"Browse","Choose the folder containing the original game."},
  {"Detect","Look for the game in your Steam libraries."},
  {"DetectGog","Search registered GOG installs."},
  {"RefreshBooks","Rescan the game and local bonus downloads."},
  {"AddSteam","Add or refresh the single Flight Deck shortcut with the selected control mode."},
  {"RemoveSteam","Remove the Flight Deck shortcut and restore earlier entries. Your saves stay put."},
  {"RepairInput","Check the selected layout and review a repair if needed."},
  {"Measure","Move the stick through its full range and return it to centre."},
  {"Defaults","Restore the recommended stick response."},
  {"Generate","Write the new save to the selected game profile."},
  {"Account","Choose which local Steam account to update."},
  {"ArtKey","Optional SteamGridDB key for additional artwork."}
 };
 void SetScreen(bool fill){
  full=fill;
  Get<Button>("WindowMode").Content=fill?"Windowed mode":"Full screen";
  win.WindowStartupLocation=WindowStartupLocation.Manual;
  win.WindowState=WindowState.Normal;
  win.WindowStyle=fill?WindowStyle.None:WindowStyle.SingleBorderWindow;
  win.ResizeMode=fill?ResizeMode.NoResize:ResizeMode.CanResize;
  var area=SystemParameters.WorkArea;
  win.Width=fill?SystemParameters.PrimaryScreenWidth:Math.Min(area.Width,1280);
  win.Height=fill?SystemParameters.PrimaryScreenHeight:Math.Min(area.Height,806);
  win.Top=fill?0:area.Top+(area.Height-win.Height)/2;
  win.Left=fill?0:area.Left+(area.Width-win.Width)/2;
 }
 string parentSheet,returnControl;
 void OpenOption(string child,string opener,string first){
  if(working||parentSheet!=null||sheetName==null)return;
  parentSheet=sheetName;returnControl=opener;
  Get<Grid>(parentSheet).Visibility=Visibility.Collapsed;
  sheetName=child;
  var sheet=Get<Grid>(child);sheet.Visibility=Visibility.Visible;
  sheet.UpdateLayout();FocusPad(Available(first)?first:child+"Back");
 }
 void OpenSheet(string id){
  if(working||sheetName!=null)return;
  sheetName=id;
  if(id=="PadPane"||id=="Preflight")RefreshDevices();
  if(id=="Preflight")ProbeGrips();
  if(id=="ConfigPane"||id=="Preflight"||id=="AssetPane"){
   if(refreshSound!=null)refreshSound();
   if(id=="Preflight")Get<TextBlock>("SteamNotice").Visibility=SteamLaunch()?Visibility.Collapsed:Visibility.Visible;
  }
  Get<Grid>("Hangar").IsEnabled=false;
  var sheet=Get<Grid>(id);sheet.Visibility=Visibility.Visible;
  if(id=="NeoPane")RefreshNeo();
  if(id=="LibraryPane")Library(Folder);
  sheet.UpdateLayout();
  if(!test||win.IsVisible)FocusPad(id=="NeoPane"?(neo.Ready?"NeoPlay":"NeoInstall"):id=="Preflight"?"FlyNow":id=="PadPane"?"Controls":id=="ConfigPane"?"Browse":
     id=="AssetPane"?"Studio":sheets[id].Skip(1).SelectMany(r=>r).First(Available));
 }
 void CloseSheet(){
  StopListening();
  if(sheetName==null)return;
  if(parentSheet!=null){
   Get<Grid>(sheetName).Visibility=Visibility.Collapsed;
   sheetName=parentSheet;parentSheet=null;
   Get<Grid>(sheetName).Visibility=Visibility.Visible;
   if(refreshSound!=null)refreshSound();
   Get<Grid>(sheetName).UpdateLayout();FocusPad(returnControl);return;
  }
  if(sheetName=="PadPane"&&ports.Count>1&&active!=null&&active.Key!=preferred&&!test){
   preferred=active.Key;Directory.CreateDirectory(devicesDir);File.WriteAllText(PreferredFile,preferred);
  }
  var id=sheetName;sheetName=null;
  Get<Grid>(id).Visibility=Visibility.Collapsed;
  Get<Grid>("Hangar").IsEnabled=true;
  if(id=="Preflight"&&fromMission){fromMission=false;Get<Grid>("Panel12").Visibility=Visibility.Visible;Get<CheckBox>("TrialAI").IsChecked=selectedTrial;FocusPad("FlyChosen");}
  else FocusPad(openers[id]);
 }
 void Preflight(string mission,bool ai){
  selectedMission=mission;selectedTrial=ai;fromMission=mission!=null||ai;
  Get<Button>("FlyNow").Content=mission!=null?"Fly mission "+mission:ai?"Start experimental campaign":"Start flight";
  OpenSheet("Preflight");
 }
 async void OpenBook(int i){
  var button=Get<Button>("Book"+i);string file=docs[i];button.IsEnabled=false;
  try{Open(i<4?file:await Task.Run(()=>Bonus.Extract(file,i-4)));}
  catch(Exception ex){Error(ex);}
  finally{button.IsEnabled=docs[i]!=null;}
 }
 void WireCouch(){
  Get<Button>("FeedbackOpen").Click+=(s,e)=>{OpenOption("FeedbackPane","FeedbackOpen","BurnerRumble");ProbeGrips();};
  foreach(var item in new[]{"FeedbackPaneBack","RomPaneBack"})Get<Button>(item).Click+=(s,e)=>CloseSheet();
  foreach(var pair in openers){
   string id=pair.Key;
   if(id!="Preflight")Get<Button>(pair.Value).Click+=(o,e)=>OpenSheet(id);
   Get<Button>(id+"Back").Click+=(o,e)=>CloseSheet();
  }
  Get<Button>("FlyNow").Click+=(o,e)=>{fromMission=false;CloseSheet();Play(selectedMission,selectedTrial);};
  Get<Button>("RefreshBooks").Click+=(o,e)=>Library(Folder);
  Get<Button>("DetectGog").Click+=(o,e)=>{
   string target=Bonus.Gog();if(target==""){Error(new IOException("Couldn’t find the GOG game. If you’ve installed it, choose Browse and find the folder with STRIKE.EXE. If you’ve only downloaded it, run the installer first."));return;}
   path.Text=target;Check();
  };
  Get<Button>("WindowMode").Click+=(o,e)=>SetScreen(!full);
  Get<Button>("Exit").Click+=(o,e)=>{if(!busySteam&&!working)win.Close();};
  win.PreviewKeyDown+=(o,e)=>{
   if(e.Key==Key.F11||e.SystemKey==Key.Enter&&Keyboard.Modifiers==ModifierKeys.Alt){
    e.Handled=true;if(!working&&!e.IsRepeat)SetScreen(!full);
   }
  };
 }
}
