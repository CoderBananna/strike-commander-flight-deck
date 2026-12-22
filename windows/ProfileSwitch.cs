using System;
using System.IO;
using System.Linq;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;

// A short-lived, single-use hand-off. Steam selects the layout on launching
// the other shortcut. No runtime profile changes or Steam shutdown commands.
internal sealed class Transfer {
 static string FileName {get{return Path.Combine(Engine.Root,"switch-mode.txt");}}
 internal bool calibration,ai;
 internal string mission;
 internal static string GameUri(uint id){return "steam://rungameid/"+(((ulong)id<<32)|0x02000000UL);}
 internal static void Save(string exe,string preset,bool calibration,string mission,bool ai){
  Directory.CreateDirectory(Engine.Root);
  File.WriteAllLines(FileName,new[]{DateTime.UtcNow.Ticks.ToString(),exe,preset,calibration?"stick":"launch",mission??"",ai?"trial":"normal"});
 }
 internal static Transfer Take(string exe,string preset){
  if(!File.Exists(FileName))return null;
  string[] lines=File.ReadAllLines(FileName);File.Delete(FileName);
  long then,now=DateTime.UtcNow.Ticks;
  if(lines.Length!=6||!long.TryParse(lines[0],out then)||then>now||then<now-TimeSpan.FromSeconds(45).Ticks||
     !String.Equals(lines[1],exe,StringComparison.OrdinalIgnoreCase)||preset==null||preset!=lines[2]||
     (lines[3]!="stick"&&lines[3]!="launch")||(lines[4]!=""&&!Practice.Codes.Contains(lines[4]))||
     (lines[5]!="trial"&&lines[5]!="normal"))return null;
  return new Transfer{calibration=lines[3]=="stick",mission=lines[4]==""?null:lines[4],ai=lines[5]=="trial"};
 }
}

partial class Flight {
 static ProcessStartInfo nextSteam;
 Transfer resume;
 string ControlMode {get{return IsAnalog?"Joystick":"Keyboard";}}
 void CheckOrRepair(){
  if(busySteam||test)return;
  int i=Get<ComboBox>("Account").SelectedIndex;
  if(i<0||i>=accounts.Length)return;
  try{
   var setup=new SteamIntegration(client,accounts[i],Executable);
   if(!setup.Installed){Note("Apply Steam integration first, then check the profile.");return;}
   uint id;
   var issue=setup.CheckProfile(IsAnalog,out id);
   if(issue==null){Note(ControlMode+" shortcut and Steam Input templates verified. No changes needed.",true);return;}
   if(SteamIntegration.Running()){
    Note(issue+" Exit Steam from its Steam menu. Then click Check / repair again. If Steam closes Flight Deck, open the EXE directly.");
    return;
   }
   if(MessageBox.Show(win,issue+"\n\nRepair the "+ControlMode+" shortcut and its Steam Controller and Deck bindings for the selected account? Any different bindings for this mode will be backed up and replaced. Other games and saves stay in place.",
    "Repair Steam Input",MessageBoxButton.YesNo,MessageBoxImage.Question,MessageBoxResult.No)!=MessageBoxResult.Yes)return;
   Note(setup.RepairProfile(IsAnalog),true);RefreshAccount();
  }catch(Exception e){Note(e.Message);}
 }
 bool ReadyForInput(bool calibration,string mission,bool ai){
  if(!MatchInput||test)return true;
  string clientPath=SteamIntegration.Find();
  string account=SteamIntegration.PreferredUser(clientPath);
  if(String.IsNullOrEmpty(account)||!File.Exists(Path.Combine(clientPath,"steam.exe"))||
    !Directory.Exists(Path.Combine(clientPath,"userdata",account,"config")))return true;
  var setup=new SteamIntegration(clientPath,account,Executable);
  if(!setup.Installed)return true; // Standalone players do not need Steam.
  uint id;
  string issue=setup.CheckProfile(IsAnalog,out id);
  if(issue!=null){
   string how=SteamIntegration.Running()?
    "Exit Steam using Steam > Exit before repairing. If Flight Deck closes too, open Flight Deck.exe directly and choose "+ControlMode+".":
    "Steam is closed. Choose Check / repair to review the change.";
   if(MessageBox.Show(win,issue+"\n\n"+how+"\n\nOpen Steam integration? To keep a custom layout, cancel and untick Use matching Steam Input profile.",
    "Steam Input needs attention",MessageBoxButton.OKCancel,MessageBoxImage.Information)==MessageBoxResult.OK){
    ShowSteam();Note(issue+" "+how);
   }
   return false;
  }
  string preset=IsAnalog?"--analogue":"--digital";
  if(cliMode==preset&&SteamIntegration.Running())return true;
  if(!SteamIntegration.Running()&&MessageBox.Show(win,"Start Steam to load the "+ControlMode+" layout?\n\nTo play directly, cancel and untick Use matching Steam Input profile.",
     "Start Steam",MessageBoxButton.OKCancel,MessageBoxImage.Question)!=MessageBoxResult.OK)return false;
  SaveControls();
  Transfer.Save(Executable,preset,calibration,mission,ai);
  nextSteam=new ProcessStartInfo(Path.Combine(clientPath,"steam.exe"),Transfer.GameUri(id)){UseShellExecute=false,WindowStyle=ProcessWindowStyle.Hidden};
  win.Close();
  return false;
 }
 void ResumeLaunch(){
  var request=resume;resume=null;
  if(request==null||!MatchInput||cliMode!=(IsAnalog?"--analogue":"--digital"))return;
  if(request.calibration)ShowCalibration();
  else Play(request.mission,request.ai);
 }
}
