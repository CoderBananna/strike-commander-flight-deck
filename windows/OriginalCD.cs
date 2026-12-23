using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Diagnostics;
using System.ComponentModel;

internal static class OriginalCD {
 internal const int Size=171974656;
 internal const string Config="[sdl]\r\nfullscreen=true\r\nfullresolution=desktop\r\noutput=overlay\r\n[dosbox]\r\nmachine=svga_s3\r\nmemsize=16\r\n[sblaster]\r\nsbtype=sb16\r\nsbbase=220\r\nirq=5\r\ndma=1\r\nhdma=5\r\n";
 internal static bool StandardConfig(string path){
  string hash=Engine.Hash(path);
  return hash=="bc956c9f4da331a503f811388a04aed449e5f0d095e929435d3afa4489952bb0"||hash==Engine.Hash(Encoding.ASCII.GetBytes(Config));
 }
 // Only used after checking the entire Mode 1 data track. Never trust disc paths.
 static void Extract(byte[] iso,string dir,string name,int sector,int size){
  File.WriteAllBytes(Path.Combine(dir,name),new ArraySegment<byte>(iso,sector*2048,size).ToArray());
 }
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)]
 static extern SafeFileHandle CreateFile(string file,uint access,uint share,IntPtr security,uint mode,uint flags,IntPtr template);
 [DllImport("kernel32.dll",SetLastError=true)]
 static extern bool ReadFile(SafeFileHandle file,IntPtr buffer,int size,out int read,IntPtr overlap);
 // Optical volumes need sector-aligned reads. Use page-aligned native storage.
 [DllImport("kernel32.dll",SetLastError=true)]
 static extern IntPtr VirtualAlloc(IntPtr addr,UIntPtr size,uint type,uint protect);
 [DllImport("kernel32.dll")]
 static extern bool VirtualFree(IntPtr addr,UIntPtr size,uint type);
 internal static byte[] ReadDrive(string root,Action<int> progress,CancellationToken cancel){
  var drive=new DriveInfo(root);
  if(drive.DriveType!=DriveType.CDRom||!drive.IsReady)throw new IOException("Insert the CD and wait for Windows to recognise it, then try again.");
  using(var h=CreateFile(@"\\.\"+drive.Name.Substring(0,2),0x80000000,3,IntPtr.Zero,3,0,IntPtr.Zero)){
   if(h.IsInvalid)throw new IOException("Windows couldn’t open the CD drive. Close any disc utilities or use an image file. "+new Win32Exception(Marshal.GetLastWin32Error()).Message);
   const int chunk=65536;
   IntPtr buffer=VirtualAlloc(IntPtr.Zero,(UIntPtr)chunk,0x3000,4);
   if(buffer==IntPtr.Zero)throw new OutOfMemoryException();
   try{
    return ReadTrack(delegate(byte[] bytes,int offset,int count){
     int n;
     if(!ReadFile(h,buffer,count,out n,IntPtr.Zero))throw new IOException("Couldn’t read CD sector "+(offset/2048)+". "+new Win32Exception(Marshal.GetLastWin32Error()).Message);
     Marshal.Copy(buffer,bytes,offset,n);return n;
    },progress,cancel);
   }finally{VirtualFree(buffer,UIntPtr.Zero,0x8000);}
  }
 }
 internal static byte[] ReadTrack(Func<byte[],int,int,int> read,Action<int> progress,CancellationToken cancel){
  var data=new byte[Size];int last=-1;
  for(int at=0;at<Size;){
   cancel.ThrowIfCancellationRequested();
   int count=Math.Min(65536,Size-at);
   int n=read(data,at,count);
   if(n<=0||n>count||n%2048!=0)throw new IOException("The CD read stopped at sector "+(at/2048)+". Check the disc and try again.");
   at+=n;int pct=(int)(at*90L/Size);
   if(pct!=last){last=pct;progress(pct);}
  }
  return data;
 }
 internal static byte[] Image(string file,Action<int> progress,CancellationToken cancel){
  using(var f=File.OpenRead(file)){
   if(f.Length==Size)return ReadTrack((b,i,n)=>f.Read(b,i,n),progress,cancel);
   if(f.Length!=197502144)throw new IOException("This image is a different size. Use a complete 171,974,656-byte ISO or 197,502,144-byte Mode 1 BIN or IMG.");
   byte[] buf=new byte[32*2352];
   return ReadTrack(delegate(byte[] data,int at,int count){
    int bytes=count/2048*2352;
    if(f.Read(buf,0,bytes)!=bytes)throw new IOException("Incomplete raw image.");
    for(int i=0;i<count/2048;i++){
     if(buf[i*2352+15]!=1)throw new IOException("Expected a Mode 1 data track.");
     Buffer.BlockCopy(buf,i*2352+16,data,at+i*2048,2048);
    }
    return count;
   },progress,cancel);
  }
 }
 internal static string Import(string source,bool optical,Action<int> progress,CancellationToken cancel){
  string runtime=Path.Combine(Engine.Here,"CDRuntime");
  string[] files={"DOSBox.exe","SDL.dll","SDL_net.dll"};
  string[] hashes={"8a7a7fedd222bf985b51191000557f9ee2ffb033be02c6c59594dbbec013cd41","69037ebc43755296c0cc292d57d560028d7f2265f7b86ca84e714835c19bbd58","2f39dc04acbecf47efa45034891602b6ea7bf6fd2f27b5c0a5ca8d7fb155c929"};
  for(int i=0;i<files.Length;i++){
   string p=Path.Combine(runtime,files[i]);
   if(!File.Exists(p)||Engine.Hash(p)!=hashes[i])throw new IOException("Please extract the full Windows ZIP. The CDRuntime folder is missing or has changed.");
  }
  byte[] data=optical?ReadDrive(source,progress,cancel):Image(source,progress,cancel);
  cancel.ThrowIfCancellationRequested();
  if(Engine.Hash(data)!=Engine.Cooked)throw new IOException("This disc doesn’t match the supported Strike Commander CD. Check the edition and try a fresh image. Your game folder hasn’t changed.");
  progress(93);
  string root=Path.Combine(Engine.Root,"Imported CDs");
  Directory.CreateDirectory(root);
  string stage=Path.Combine(root,"pending-"+Guid.NewGuid().ToString("N"));
  Directory.CreateDirectory(stage);
  try{
   File.WriteAllBytes(Path.Combine(stage,"SC.iso"),data);
   Extract(data,stage,"STRIKE.EXE",22314,745920);
   Extract(data,stage,"SCCD.EXE",21779,9232);
   Extract(data,stage,"JEMM.OVL",15809,17935);
   Extract(data,stage,"LILTRE.TRE",15824,8034056);
   Extract(data,stage,"MENU.EXE",19999,165728);
   Extract(data,stage,"OPTTEST.EXE",20334,875408);
   Extract(data,stage,"TOPTTST1.EXE",29993,837248);
   Extract(data,stage,"F1.DAT",15422,16766);
   Extract(data,stage,"MAURITAN.PAK",19747,514955);
   Extract(data,stage,"MKTERR.EXE",20080,47584);
   Extract(data,stage,"README.TXT",21347,813);
   File.WriteAllText(Path.Combine(stage,"SC.CFG"),Encoding.ASCII.GetString(data,21777*2048,42)+"-ma\r\n-ds25\r\n",Encoding.ASCII);
   File.WriteAllText(Path.Combine(stage,"SCTO1.CFG"),Encoding.ASCII.GetString(data,21778*2048,45)+"-ma\r\n-ds25\r\n",Encoding.ASCII);
   File.WriteAllText(Path.Combine(stage,"dosboxSC.conf"),Config,Encoding.ASCII);
   Directory.CreateDirectory(Path.Combine(stage,"DOSBOX"));
   for(int i=0;i<files.Length;i++){
    string target=Path.Combine(stage,"DOSBOX",files[i]);
    File.Copy(Path.Combine(runtime,files[i]),target);
    if(Engine.Hash(target)!=hashes[i])throw new IOException("DOSBox changed during the import. Extract the full Windows ZIP and try again.");
   }
   progress(97);
   string error=Engine.Check(stage);
   if(error!=null)throw new IOException(error);
   cancel.ThrowIfCancellationRequested();
   string dest=Path.Combine(root,"Strike Commander");
   for(int n=2;Directory.Exists(dest)||File.Exists(dest);n++)dest=Path.Combine(root,"Strike Commander "+n);
   Directory.Move(stage,dest);
   return dest;
  }finally{
   if(Directory.Exists(stage))try{Directory.Delete(stage,true);}catch(IOException){}catch(UnauthorizedAccessException){}
  }
 }
}
partial class Flight {
 void ShowImport(){
  var panel=new StackPanel{Margin=new Thickness(26)};
  var dialog=new Window{Owner=win,Title="Import original CD",Width=610,SizeToContent=SizeToContent.Height,
   ResizeMode=ResizeMode.NoResize,WindowStartupLocation=WindowStartupLocation.CenterOwner,Background=Tint("#0E2031"),Foreground=Brushes.White,Content=panel};
  var title=new TextBlock{Text="Import original CD",FontSize=28,FontWeight=FontWeights.SemiBold};
  panel.Children.Add(title);
  panel.Children.Add(new TextBlock{Text="Insert your Strike Commander CD or choose a disc image. Flight Deck will save a local ISO, set up DOSBox and select the new game folder. Allow 600 MB for the import and both duel modes. Your existing saves stay in place.",FontSize=16,TextWrapping=TextWrapping.Wrap,Margin=new Thickness(0,10,0,16)});
  var drives=new ComboBox{FontSize=16,Height=32};
  panel.Children.Add(drives);
  var actions=new System.Windows.Controls.Primitives.UniformGrid{Columns=2,Margin=new Thickness(-4,8,-4,8)};
  var drive=new Button{Content="Read CD",Style=(Style)win.FindResource(typeof(Button)),Margin=new Thickness(4),Height=43};
  var image=new Button{Content="Choose image…",Style=drive.Style,Margin=new Thickness(4)};
  actions.Children.Add(drive);actions.Children.Add(image);panel.Children.Add(actions);
  var bar=new ProgressBar{Height=7,Foreground=Tint("#71E0D0"),Maximum=100};
  panel.Children.Add(bar);
  var note=new TextBlock{TextWrapping=TextWrapping.Wrap,FontSize=15,Foreground=Tint("#BFE2E2"),Margin=new Thickness(0,12,0,12)};
  panel.Children.Add(note);
  var close=new Button{Content="Close",Style=drive.Style,HorizontalAlignment=HorizontalAlignment.Right,MinWidth=110,Height=38};
  panel.Children.Add(close);
  foreach(var d in DriveInfo.GetDrives())if(d.DriveType==DriveType.CDRom)drives.Items.Add(d.Name);
  if(drives.Items.Count>0){drives.SelectedIndex=0;note.Text="Choose your drive or open an ISO, BIN, IMG or DAT file.";}
  else{drives.Visibility=Visibility.Collapsed;drive.IsEnabled=false;note.Text="No CD drive found. Connect one and reopen this window, or choose an image.";}
  CancellationTokenSource active=null;
  dialog.Closing+=(o,e)=>{if(active!=null){e.Cancel=true;active.Cancel();note.Text="Stopping after the current read…";}};
  close.Click+=(o,e)=>dialog.Close();
  dialog.PreviewKeyDown+=(o,e)=>{if(e.Key==System.Windows.Input.Key.Escape){e.Handled=true;dialog.Close();}};
  Action<string,bool> start=async (src,physical)=>{
   if(active!=null)return;
   active=new CancellationTokenSource();
   var token=active.Token;
   drive.IsEnabled=image.IsEnabled=drives.IsEnabled=false;
   close.Content="Cancel";note.Text="Reading "+src;bar.Value=0;
   string result=null;
   try{
    result=await Task.Run(()=>OriginalCD.Import(src,physical,n=>dialog.Dispatcher.Invoke(new Action(()=>{
     bar.Value=n;note.Text=n>=97?"Checking the game folder…":n>=93?"Setting up the game and DOSBox…":n>=90?"Checking the disc image…":"Reading "+src+"   "+(n*100/90)+"%";
    })),token));
   }catch(OperationCanceledException){note.Text="Import cancelled. Your game folder hasn’t changed.";}
   catch(Exception ex){note.Text=ex.Message;}
   finally{active.Dispose();active=null;}
   if(result!=null){
    bar.Value=100;dialog.Close();path.Text=result;Check();
    MessageBox.Show(win,"Your CD is ready. You can put the disc away and choose Launch game.\n\n"+result,"Import complete",MessageBoxButton.OK,MessageBoxImage.Information);
   }else{bar.Value=0;close.Content="Close";drive.IsEnabled=drives.Items.Count>0;image.IsEnabled=drives.IsEnabled=true;}
  };
  drive.Click+=(o,e)=>start((string)drives.SelectedItem,true);
  image.Click+=(o,e)=>{
   var f=new Microsoft.Win32.OpenFileDialog{Title="Choose your Strike Commander disc image",Filter="Disc images|*.iso;*.bin;*.img;*.dat;*.gog|All files|*.*"};
   if(f.ShowDialog(dialog)==true)start(f.FileName,false);
  };
  if(test){
   dialog.Opacity=0;dialog.ShowInTaskbar=false;
   dialog.ContentRendered+=(o,e)=>dialog.Close();
  }
  dialog.ShowDialog();
 }
}
