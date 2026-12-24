using System;
using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
internal static class Test {
 static void Check(bool ok){if(!ok)throw new Exception("Setup regression");}
 static void Shot(Window w,string destination){
  var v=(FrameworkElement)w.Content;
  v.Measure(new Size(982,516));v.Arrange(new Rect(0,0,982,516));v.UpdateLayout();
  var bitmap=new RenderTargetBitmap(982,516,96,96,PixelFormats.Pbgra32);
  bitmap.Render(v);
  var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(bitmap));
  using(var f=File.Create(destination))enc.Save(f);
 }
 [STAThread] public static void Main(string[] args){
  var app=new Application();
  var wizard=new Setup();
  Check(((System.Windows.Controls.CheckBox)wizard.View.FindName("Steam")).IsChecked==true);
  Shot(wizard.View,Path.Combine(args[0],"start.png"));
  wizard.Complete(null);Shot(wizard.View,Path.Combine(args[0],"finish.png"));
  string temp=Path.Combine(args[0],"verify-"+Guid.NewGuid().ToString("N"));
  string appdir=Path.Combine(temp,"Flight Deck");
  try{
   int progress=0;
   // Network failure is non-fatal and an unverified archive must never run.
   bool rejected=false;
   try{ExportTools.Stage(temp,n=>{},(p,f)=>File.WriteAllText(p,"invalid"));}
   catch(IOException){rejected=true;}
   Check(rejected&&!Directory.Exists(Path.Combine(temp,ExportTools.Folder)));
   var first=Kit.Install(appdir,true,(n,s)=>{Check(n>=progress);progress=n;},(p,d)=>Check(p==appdir&&d));
   Check(first==null&&Kit.Managed(appdir)&&progress==96);
   var version=System.Diagnostics.FileVersionInfo.GetVersionInfo(Path.Combine(appdir,Kit.Exe));
   Check(version.FileVersion==typeof(Kit).Assembly.GetName().Version.ToString());
   string key=@"Software\FlightDeckTest-"+Guid.NewGuid().ToString("N");
   using(var probe=Microsoft.Win32.Registry.CurrentUser.CreateSubKey(key))try{
    Kit.WriteEntry(probe,appdir);
    Check((string)probe.GetValue("UninstallString")=="\""+Path.Combine(appdir,Kit.RemoveExe)+"\"");
    Check((string)probe.GetValue("DisplayName")==Kit.Name&&(string)probe.GetValue("DisplayVersion")==Kit.DisplayVersion);
   }finally{Microsoft.Win32.Registry.CurrentUser.DeleteSubKey(key,false);}
   Check(Kit.OwnLink(temp,appdir,true));
   Check(Kit.OwnLink(temp,appdir,false)&&!Kit.OwnLink(temp,temp,false));
   string pilot=Path.Combine(appdir,"personal.sav");
   File.WriteAllText(pilot,"keep");
   bool failed=false;
   try{Kit.Install(appdir,false,(n,s)=>{},(p,d)=>{throw new IOException("registration");});}
   catch(IOException e){failed=e.Message=="registration";}
   Check(failed&&File.ReadAllText(pilot)=="keep");
   string old=Kit.Install(appdir,false,(n,s)=>{},(p,d)=>{});
   Check(File.ReadAllText(Path.Combine(old,"personal.sav"))=="keep");
   File.WriteAllText(pilot,"second");
   var edit=Path.Combine(appdir,"START HERE.txt");File.AppendAllText(edit,"edited");
   Kit.RemoveFiles(appdir);
   Check(!File.Exists(Path.Combine(appdir,Kit.Exe))&&File.Exists(edit)&&File.ReadAllText(pilot)=="second");
   Console.WriteLine("Verified wizard screens, extracted payload, update backups, rollback and preserving modified and unrelated files.");
  }finally{if(Directory.Exists(temp))Directory.Delete(temp,true);}
 }
}
