using System;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.IO;
using System.Collections.Generic;
public class Badge{
 [STAThread]public static void Main(){
  var imgs=new List<byte[]>();
  int[] sizes={16,24,32,48,64,128,256};
  foreach(int n in sizes){
   var v=new DrawingVisual();
   using(var d=v.RenderOpen()){
    d.PushTransform(new ScaleTransform(n/128d,n/128d));
    d.DrawRoundedRectangle(new LinearGradientBrush(Color.FromRgb(40,69,92),Color.FromRgb(8,20,34),90),null,new Rect(1,1,126,126),25,25);
    d.DrawGeometry(new SolidColorBrush(Color.FromRgb(249,122,47)),null,Geometry.Parse("M12,98 L61,49 79,72 28,115 11,115 Z"));
    d.DrawGeometry(new SolidColorBrush(Color.FromRgb(255,192,76)),null,Geometry.Parse("M8,89 L44,54 62,61 15,107Z"));
    d.PushTransform(new RotateTransform(42,64,64));
    d.DrawGeometry(new LinearGradientBrush(Colors.White,Color.FromRgb(240,180,82),90),null,Geometry.Parse("M64,0 Q55,11 55,37 L10,73 10,82 55,70 57,86 40,101 40,108 62,102 66,102 88,108 88,101 71,86 73,70 118,82 118,73 73,37 Q73,11 64,0Z"));
    d.DrawGeometry(new SolidColorBrush(Color.FromRgb(210,124,44)),null,Geometry.Parse("M64,0 L66,102 88,108 88,101 71,86 73,70 118,82 118,73 73,37 Q73,11 64,0Z"));
    d.Pop();d.Pop();
   }
   var bmp=new RenderTargetBitmap(n,n,96,96,PixelFormats.Pbgra32);bmp.Render(v);var e=new PngBitmapEncoder();e.Frames.Add(BitmapFrame.Create(bmp));using(var ms=new MemoryStream()){e.Save(ms);imgs.Add(ms.ToArray());}
  }
  using(var wr=new BinaryWriter(File.Create("Badge.ico"))){
   wr.Write((short)0);wr.Write((short)1);wr.Write((short)sizes.Length);int at=6+16*sizes.Length;
   for(int i=0;i<sizes.Length;i++){wr.Write((byte)sizes[i]);wr.Write((byte)sizes[i]);wr.Write((short)0);wr.Write((short)1);wr.Write((short)32);wr.Write(imgs[i].Length);wr.Write(at);at+=imgs[i].Length;}
   foreach(var bytes in imgs)wr.Write(bytes);
  }
 }
}
