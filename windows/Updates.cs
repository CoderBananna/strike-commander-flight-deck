using System;
using System.Collections.Generic;
using System.Net.Http;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;

internal sealed class ReleaseStatus {
 internal const string Website="https://coderbananna.github.io/strike-commander-flight-deck/";
 const string Repository="https://github.com/CoderBananna/strike-commander-flight-deck";
 internal const string Releases=Repository+"/releases";
 internal const string Issues=Repository+"/issues/new";
 const string Endpoint="https://api.github.com/repos/CoderBananna/strike-commander-flight-deck/releases/latest";
 internal static readonly Version Installed=LocalVersion();
 static Version LocalVersion(){
  var file=System.Diagnostics.FileVersionInfo.GetVersionInfo(typeof(Flight).Assembly.Location);
  return new Version(file.FileMajorPart,file.FileMinorPart,file.FileBuildPart);
 }
 internal string Latest="Unavailable",Title="Couldn’t check for updates",Detail,Link=Releases;
 internal bool Available,Failed=true;
 internal static ReleaseStatus Error(string reason){
  return new ReleaseStatus{Detail=reason};
 }
 internal static ReleaseStatus Read(string json,Version installed){
  var bad=Error("GitHub returned an unfamiliar release. You can check the releases page manually.");
  try{
   var data=new JavaScriptSerializer{MaxJsonLength=524288,RecursionLimit=32}.DeserializeObject(json) as Dictionary<string,object>;
   if(data==null||!data.ContainsKey("tag_name")||!data.ContainsKey("draft")||!data.ContainsKey("prerelease")||
      !Object.Equals(data["draft"],false)||!Object.Equals(data["prerelease"],false))return bad;
   string tag=data["tag_name"] as string;
   if(tag==null||!Regex.IsMatch(tag,@"\A[vV]?[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}\z"))return bad;
   var latest=new Version(tag.TrimStart('v','V'));
   int diff=latest.CompareTo(installed);
   return new ReleaseStatus{Latest=latest.ToString(),Failed=false,Available=diff>0,
    Title=diff>0?"An update is available":diff==0?"You’re up to date":"You’re ahead of the public release",
    Detail=diff>0?"Choose View update for the Windows download, or GitHub for release notes and all files.":
     diff==0?"You have the latest stable release of Flight Deck.":"This copy is newer than the latest stable version on GitHub.",
    Link=diff>0?Releases+"/tag/"+tag:Releases};
  }catch(ArgumentException){return bad;}catch(InvalidOperationException){return bad;}
 }
 internal static async Task<ReleaseStatus> Check(CancellationToken token){
  try{
   using(var http=new HttpClient(new HttpClientHandler{AllowAutoRedirect=false,UseCookies=false})){
    http.Timeout=TimeSpan.FromSeconds(9);http.MaxResponseContentBufferSize=524288;
    http.DefaultRequestHeaders.UserAgent.ParseAdd("StrikeCommanderFlightDeck/"+Installed);
    http.DefaultRequestHeaders.Accept.ParseAdd("application/vnd.github+json");
    using(var result=await http.GetAsync(Endpoint,token).ConfigureAwait(false)){
     int code=(int)result.StatusCode;
     if(code==403||code==429)return Error("GitHub is limiting requests. Try again later or open the releases page.");
     if(code!=200)return Error("GitHub didn’t return a release. Try again later or open the releases page.");
     return Read(await result.Content.ReadAsStringAsync().ConfigureAwait(false),Installed);
    }
   }
  }catch(OperationCanceledException){return Error("The check timed out. You can keep playing offline and try again later.");}
  catch(HttpRequestException e){
   var web=e.InnerException as System.Net.WebException;
   if(web!=null&&(web.Status==System.Net.WebExceptionStatus.SecureChannelFailure||web.Status==System.Net.WebExceptionStatus.TrustFailure))
    return Error("Windows couldn’t make a secure connection to GitHub. Open the project website to check manually.");
   return Error("Couldn’t reach GitHub. Check your connection or open the project website.");
  }
  catch(Exception){return Error("Couldn’t read the release information. You can open the releases page manually.");}
 }
}

partial class Flight {
 Func<CancellationToken,Task<ReleaseStatus>> requestRelease=ReleaseStatus.Check;
 CancellationTokenSource updateCheck;
 string releaseLink=ReleaseStatus.Releases;
 bool releaseAvailable;
 void WireUpdates(){
  Get<TextBlock>("UpdateLocal").Text=ReleaseStatus.Installed.ToString();
  Get<Button>("CheckUpdates").Click+=(o,e)=>CheckForUpdates();
  Get<Button>("UpdateRetry").Click+=(o,e)=>CheckForUpdates();
  Get<Button>("ReleaseLink").Click+=(o,e)=>OpenWeb(releaseLink);
  Get<Button>("WebsiteLink").Click+=(o,e)=>OpenWeb(ReleaseStatus.Website+(releaseAvailable?"#download":""));
  Get<Button>("UpdateBack").Click+=(o,e)=>HideUpdates();
  win.Closed+=(o,e)=>CancelCheck();
 }
 void CancelCheck(){
  var request=updateCheck;updateCheck=null;
  if(request!=null)request.Cancel();
 }
 void HideUpdates(){
  CancelCheck();
  Get<Grid>("UpdatePane").Visibility=Visibility.Collapsed;
  FocusPad("CheckUpdates");
 }
 async void CheckForUpdates(){
  if(working||updateCheck!=null)return;
  using(var request=new CancellationTokenSource()){
   updateCheck=request;
   try{
    ShowUpdate(null);
    FocusPad("UpdateBack");
    var result=await requestRelease(request.Token);
    if(updateCheck==request)ShowUpdate(result);
   }finally{if(updateCheck==request)updateCheck=null;}
  }
 }
 void ShowUpdate(ReleaseStatus status){
  Get<Grid>("UpdatePane").Visibility=Visibility.Visible;
  Get<TextBlock>("UpdateTitle").Text=status==null?"Checking GitHub…":status.Title;
  Get<TextBlock>("UpdateDetail").Text=status==null?"Looking up the latest stable release of Flight Deck.":status.Detail;
  var remote=Get<TextBlock>("UpdateRemote");
  remote.Text=status==null?"Checking…":status.Latest;
  remote.Foreground=Tint(status==null?"#B1C4D3":status.Available||status.Failed?"#FFCB82":"#85DECC");
  Get<Button>("UpdateRetry").Visibility=status!=null&&status.Failed?Visibility.Visible:Visibility.Collapsed;
  var open=Get<Button>("ReleaseLink");
  open.Visibility=status==null?Visibility.Collapsed:Visibility.Visible;
  releaseAvailable=status!=null&&status.Available;
  var website=Get<Button>("WebsiteLink");
  website.Visibility=open.Visibility;
  website.Content=releaseAvailable?"View update  ↗":"Project website  ↗";
  releaseLink=status==null?ReleaseStatus.Releases:status.Link;
 }
}
