using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using System.Linq;

// Only the disposable Studio profile is patched. Radio profiles live in BIGTRE,
// while the corresponding Creative Voice files are in LILTRE's nested speech PAK.
static class StudioRadio {
 static void Check(bool ok){if(!ok)throw new InvalidDataException("Unexpected Studio radio archive.");}
 static int Read(byte[] b,int i){return BitConverter.ToInt32(b,i);}
 static void Put(byte[] b,int i,int n){BitConverter.GetBytes(n).CopyTo(b,i);}
 static void BE(byte[] b,int i,int n){var v=BitConverter.GetBytes(n);Array.Reverse(v);v.CopyTo(b,i);}
 static byte[] Slice(byte[] src,int off,int n){
  Check(off>=0&&n>0&&n<=src.Length-off);
  var b=new byte[n];Buffer.BlockCopy(src,off,b,0,n);return b;
 }
 static byte[] Replace(byte[] src,int off,int old,byte[] value){
  int end=off+old;Check(off>=0&&old>=0&&end<=src.Length);
  var b=new byte[src.Length-old+value.Length];
  Buffer.BlockCopy(src,0,b,0,off);Buffer.BlockCopy(value,0,b,off,value.Length);
  Buffer.BlockCopy(src,end,b,off+value.Length,src.Length-end);return b;
 }
 // PAK directory entries are 24-bit offsets with a storage tag in the high byte.
 static byte[] Entry(byte[] src,int index,byte[] value){
  int p=4+4*index,first=Read(src,4)&0xffffff;
  Check(Read(src,0)==src.Length&&first>=p+4&&first<=src.Length);
  int off=Read(src,p)&0xffffff,end=p+4<first?Read(src,p+4)&0xffffff:src.Length;
  Check(off>=first&&off<=end&&end<=src.Length);
  var b=Replace(src,off,end-off,value);Put(b,0,b.Length);
  Put(b,p,unchecked((int)0xe0000000)|off);
  for(int i=p+4;i<first;i+=4)Put(b,i,Read(src,i)+b.Length-src.Length);
  return b;
 }
 static byte[] Voc(string pcm){
  byte[] audio=Convert.FromBase64String(pcm);
  Check(audio.Length>=2222&&audio.Length<=55555);
  var b=new byte[33+audio.Length];
  Encoding.ASCII.GetBytes("Creative Voice File").CopyTo(b,0);
  new byte[]{26,26,0,10,1,41,17,1}.CopyTo(b,19);
  Put(b,27,audio.Length+2);b[30]=166; // type 1, 11111 Hz, unsigned 8-bit mono, terminator at end
  audio.CopyTo(b,32);return b;
 }
 static byte[] Speech(byte[] tree,StudioScenario.RadioCall[] calls){
  Check(tree.Length==8034056&&Read(tree,0)==27);
  const int start=1789803,size=4511469,record=8+2*74;
  Check(Read(tree,record+66)==start&&Read(tree,record+70)==size);
  byte[] bank=Slice(tree,start,size);
  int pos=Read(bank,44)&0xffffff;
  Check(pos==2407508&&Read(bank,pos)==221571);
  byte[] tech=Slice(bank,pos,Read(bank,pos));
  for(int i=0;i<calls.Length;i++)tech=Entry(tech,28+i,Voc(calls[i].pcm));
  bank=Entry(bank,10,tech);
  byte[] result=Replace(tree,start,size,bank);
  Put(result,record+70,bank.Length);
  for(int i=0;i<27;i++){
   int p=8+74*i+66,off=Read(tree,p);
   if(off>start)Put(result,p,off+bank.Length-size);
  }
  return result;
 }
 static void Captions(Stream image,StudioScenario.RadioCall[] calls){
  const int root=5488640,offset=190324,size=722;
  using(var r=new BinaryReader(image,Encoding.ASCII,true)){
   image.Position=root;Check(r.ReadInt32()==545);
   int entry=-1;
   for(int i=0;i<545;i++){
    int p=root+8+74*i;image.Position=p;
    var row=r.ReadBytes(74);
    if(Read(row,66)!=offset)continue;
    Check(Read(row,70)==size&&Encoding.ASCII.GetString(row,1,65).Split('\0')[0].EndsWith(@"\INTEL\STRIBASE.IFF"));
    entry=p;break;
   }
   Check(entry>0);image.Position=root+offset;var b=r.ReadBytes(size);
   Check(Encoding.ASCII.GetString(b,86,4)=="MSGS"&&b[42]==10);
   var lines=new Dictionary<int,string>();var ids=new List<int>();
   for(int k=94;k<721;){
    int id=b[k++],end=Array.IndexOf(b,(byte)0,k);Check(end>=k&&end<721);
    ids.Add(id);lines.Add(id,Encoding.ASCII.GetString(b,k,end-k));k=end+1;
   }
   for(int i=0;i<calls.Length;i++){
    if(!lines.ContainsKey(28+i))ids.Add(28+i);
    lines[28+i]=calls[i].text;
   }
   // Keep indices stable. Shorten unused novelty lines only if the changed
   // captions would overflow the original profile's reserved extent.
   foreach(int id in new[]{9,32,10}){
    if(lines.Values.Sum(s=>s.Length+2)<=628)break;
    lines[id]=".";
   }
   var body=new List<byte>();
   foreach(int id in ids){body.Add((byte)id);body.AddRange(Encoding.ASCII.GetBytes(lines[id]));body.Add(0);}
   int n=94+body.Count+(body.Count&1);Check(n<=size);
   Array.Clear(b,94,size-94);body.CopyTo(b,94);BE(b,4,n-8);BE(b,26,n-30);BE(b,90,body.Count);
   image.Position=root+offset;image.Write(b,0,b.Length);
   image.Position=entry+70;var length=BitConverter.GetBytes(n);image.Write(length,0,4);
  }
 }
 public static void Apply(string folder,Stream image,StudioScenario.RadioCall[] calls){
  Check(Engine.Studio&&folder==Engine.Profile);
  if(calls==null||calls.Length==0)return;
  string target=Path.Combine(folder,"DRILL12","LILTRE.TRE");
  Check((File.GetAttributes(target)&FileAttributes.ReparsePoint)==0);
  var tree=Speech(File.ReadAllBytes(Path.Combine(folder,"LILTRE.TRE")),calls);
  Captions(image,calls);
  File.WriteAllBytes(target,tree);
 }
}
