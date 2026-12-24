using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using System.Web.Script.Serialization;
using System.Windows.Media.Imaging;

internal sealed class SteamArt {
 internal const string Page="https://www.steamgriddb.com/game/5247485";
 internal const string Keys="https://www.steamgriddb.com/profile/preferences/api";
 internal static readonly string[] Suffix={"p","","_hero","_logo"};
 static readonly string[] Cache={"library_capsule","library_header","library_hero","logo"};
 static readonly string[] Query={"grids/game/5247485?dimensions=600x900","grids/game/5247485?dimensions=920x430,460x215","heroes/game/5247485?","logos/game/5247485?"};
 internal sealed class Image {internal byte[] data; internal string ext; internal bool gridDB;}
 public sealed class Reply {public bool success{get;set;} public Asset[] data{get;set;}}
 public sealed class Asset {public string url{get;set;} public bool nsfw{get;set;} public bool humor{get;set;}}
 internal Image[] images=new Image[4];
 internal string status;
 internal static Image Decode(byte[] data,bool remote,int slot){
  if(data==null||data.Length<32||data.Length>12000000)return null;
  using(var s=new MemoryStream(data)){
   var decoder=BitmapDecoder.Create(s,BitmapCreateOptions.DelayCreation,BitmapCacheOption.None);
   if(!(decoder is JpegBitmapDecoder||decoder is PngBitmapDecoder)||decoder.Frames.Count!=1)return null;
   var pic=decoder.Frames[0];
   if(pic.PixelWidth<16||pic.PixelHeight<16||pic.PixelWidth>8192||pic.PixelHeight>8192||
      (long)pic.PixelWidth*pic.PixelHeight>18000000)return null;
   if(slot==0&&pic.PixelHeight<=pic.PixelWidth||((slot==1||slot==2)&&pic.PixelHeight>=pic.PixelWidth))return null;
   return new Image{data=data,ext=decoder is PngBitmapDecoder?".png":".jpg",gridDB=remote};
  }
 }
 internal static Image Cached(string steam,int slot){
  var path=Path.Combine(steam,@"appcache\librarycache");
  string key=Cache[slot],game=Path.Combine(path,"3067110");
  var dirs=new List<string>{path,game};
  if(Directory.Exists(game))dirs.AddRange(Directory.GetDirectories(game).Where(x=>(File.GetAttributes(x)&FileAttributes.ReparsePoint)==0));
  foreach(string name in slot==0?new[]{key,"library_600x900"}:slot==1?new[]{key,"header"}:new[]{key})
   foreach(string dir in dirs)foreach(string ext in new[]{".jpg",".png",".jpeg"}){
    string file=Path.Combine(dir,(dir==path?"3067110_":"")+name+ext);
    if(!File.Exists(file)||new FileInfo(file).Length>12000000)continue;
    try{var img=Decode(File.ReadAllBytes(file),false,slot);if(img!=null)return img;}catch(Exception){}
   }
  return null;
 }
 static byte[] Get(Uri uri,string key,int max){
  var req=(HttpWebRequest)WebRequest.Create(uri);
  req.Timeout=6500;req.ReadWriteTimeout=6500;req.UserAgent="StrikeCommanderFlightDeck/1.3";
  req.AllowAutoRedirect=false;
  if(key!=null)req.Headers[HttpRequestHeader.Authorization]="Bearer "+key;
  using(var res=(HttpWebResponse)req.GetResponse()){
   if(res.StatusCode!=HttpStatusCode.OK||res.ContentLength>max)throw new InvalidDataException("Artwork unavailable");
   using(var input=res.GetResponseStream())using(var b=new MemoryStream()){
    byte[] buf=new byte[16384];int n;
    while((n=input.Read(buf,0,buf.Length))!=0){
     if(b.Length+n>max)throw new InvalidDataException("Artwork too large");
     b.Write(buf,0,n);
    }
    return b.ToArray();
   }
  }
 }
 static Image Download(int slot,string key){
  string url="https://www.steamgriddb.com/api/v2/"+Query[slot]+(slot<2?"&":"")+"types=static&nsfw=false&humor=false";
  var response=new JavaScriptSerializer().Deserialize<Reply>(Encoding.UTF8.GetString(Get(new Uri(url),key,1500000)));
  if(response==null||!response.success||response.data==null)return null;
  foreach(var art in response.data.Where(a=>a!=null&&!a.nsfw&&!a.humor).Take(4)){
   Uri uri;
   if(!Uri.TryCreate(art.url,UriKind.Absolute,out uri)||uri.Scheme!="https"||!uri.IsDefaultPort||
      !uri.Host.EndsWith(".steamgriddb.com",StringComparison.OrdinalIgnoreCase)||uri.UserInfo!=""||
      !(uri.AbsolutePath.EndsWith(".png")||uri.AbsolutePath.EndsWith(".jpg")||uri.AbsolutePath.EndsWith(".jpeg")))continue;
   try{var img=Decode(Get(uri,null,12000000),true,slot);if(img!=null)return img;}catch(Exception){}
  }
  return null;
 }
 internal static Image Bundled(int slot){
  var file=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"Library","flight-"+
   new[]{"portrait.png","header.png","hero.jpg","logo.png"}[slot]);
  if(!File.Exists(file)||new FileInfo(file).Length>1500000)return null;
  return Decode(File.ReadAllBytes(file),false,slot);
 }
 internal static bool Stock(string root,int slot,string hash){
  try{
   var cached=Cached(root,slot);
   if(cached!=null&&Engine.Hash(cached.data)==hash)return true;
   if(slot==3)using(var f=Engine.Resource("StrikeCommander.png"))using(var b=new MemoryStream()){
    f.CopyTo(b);return Engine.Hash(b.ToArray())==hash;
   }
  }catch(Exception){}
  return false;
 }
 internal static SteamArt Prepare(string root,string key,Func<int,string,Image> lookup=null){
  var a=new SteamArt();bool requested=!String.IsNullOrWhiteSpace(key),online=requested;
  if(lookup==null)lookup=Download;
  for(int i=0;i<4;i++){
   if(online)try{a.images[i]=lookup(i,key);}catch(Exception){online=false;}
   if(a.images[i]==null)try{a.images[i]=Bundled(i);}catch(Exception){}
   if(a.images[i]==null)try{a.images[i]=Cached(root,i);}catch(IOException){}catch(UnauthorizedAccessException){}
   if(a.images[i]==null&&i==3){
    using(var f=Engine.Resource("StrikeCommander.png"))using(var m=new MemoryStream()){
     f.CopyTo(m);a.images[i]=Decode(m.ToArray(),false,3);
    }
   }
  }
  int remote=a.images.Count(x=>x!=null&&x.gridDB);
  int local=a.images.Count(x=>x!=null)-remote;
  a.status=(requested?(remote>0?"SteamGridDB supplied "+remote+" images. ":"SteamGridDB unavailable. Check your key or connection. "):"")+
    (local>0?local+" local images available. ":"");
  return a;
 }
}
