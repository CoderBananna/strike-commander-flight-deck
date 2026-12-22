// Experimental read-only DRW observer for the verified Flight Deck installation.
#include "vga.h"
#include <cstring>
namespace scope3 {
constexpr unsigned N=2048, D=0x6fc10, V=0x188000;
struct Cmd { unsigned short type, flags; int depth; short x[3], y[3]; unsigned short shade[3],count; int sum[3]; unsigned packed,ptr; };
struct Picture {
 unsigned char view[72],front[64000],empty[64000];
 unsigned palette[256];
 unsigned serial,pass,entry,exit,updates,mode,count,unseen,returns,unexpected,nearSeen,nearDone;
 unsigned char sky[64000],scene[64000];
 unsigned short owner[64000];
 Cmd cmd[N];
};
static Picture pictures[4],*f=nullptr;
static unsigned pass=0,serial=0,incomplete=0,unlisted=0,stackseg=0,sp=0,after=0,done=0,bad=0;
static unsigned repeats=0,callrepeats=0,another=0,lastcall=~0u;
static unsigned list=0;
static Bit8u* cur=0;
static unsigned choose(){
 unsigned view=D+mem_readw(D+0x3f1a);
 unsigned start=mem_readw(view)*16+mem_readw(D+mem_readw(view+2));
 if(start!=0x100000)return 0;
 mem_readb(start);
 auto ptr=get_tlb_read(start);
 if(!ptr || ptr+start<MemBase || ptr+start>MemBase+0xf00000)return 0;
 return unsigned((ptr+start)-MemBase);
}
static bool active=false;
static unsigned char prev[64000];
static unsigned fp(unsigned v){return (v>>16)*16+(v&65535);}
static inline int lo(int a,int b){return a<b?a:b;}
static inline int hi(int a,int b){return a>b?a:b;}
static inline void start(){
 if(SegPhys(ds)!=D || mem_readw(SegPhys(ss)+reg_sp+4)!=0x5162)return;
 if(active && after && ss==SegPhys(ss) && sp==reg_sp && f->updates==mem_readw(D+0x323d) && fp(mem_readd(ss+sp))==after){++repeats;return;}
 if(active)++incomplete;
 lastcall=~0u;
 active=false;after=done=0;
 unsigned len=mem_readw(D+0x5164);list=fp(mem_readd(D+0x5166));
 if(len>N || list+len*4>0x110000){++bad;return;}
 stackseg=SegPhys(ss);sp=reg_sp;
 after=fp(mem_readd(stackseg+sp));
 if(after+48>=0x110000){++bad;return;}
 f=&pictures[(serial+1)&3];f->pass=++pass;
 f->entry=after;f->mode=(after==0x2c457)?1:(mem_readb(after+1)==0x8d?2:(mem_readb(after+1)==0x6a?3:4));
 done=f->mode==1?0x2c48d:(f->mode==3?after+0x2c:after);
 f->exit=done;f->updates=mem_readw(D+0x323d);f->count=len;
 f->unseen=f->returns=f->unexpected=f->nearSeen=f->nearDone=0;
 memcpy(f->view,MemBase+D+0x4fc0,72);
 unsigned page=choose();if(!page){++bad;return;}if(page!=0x188000 && page!=0x198000)++another;cur=MemBase+page;memcpy(f->sky,cur,64000);memcpy(prev,f->sky,64000);
 memset(f->owner,0,sizeof(f->owner));
 for(unsigned i=0;i<len;i++){
  Cmd& c=f->cmd[i];memset(&c,0,sizeof(c));
  unsigned ptr=mem_readd(list+4*i),p=fp(ptr);
  if(!ptr||p+96>0x110000){++f->unseen;continue;}
  c.ptr=ptr;c.type=mem_readw(p);c.depth=mem_readd(p+2);
  bool model=c.type>=0x17c1 && c.type<=0x17dd && !((c.type-0x17c1)&3);
  bool ground=(c.type==0x1846||c.type==0x184a||c.type==0x1958||c.type==0x195c);
  if(!model&&!ground){++f->unseen;continue;}
  c.flags=model?2:1;
  for(unsigned j=0;j<3;j++){
   unsigned a=p+6+(model?22:6)*j;
   c.x[j]=(short)mem_readw(a);c.y[j]=(short)mem_readw(a+2);c.shade[j]=mem_readw(a+4);
  }
  c.packed=mem_readd(p+(model?72:24));++f->nearSeen;
 }
 for(unsigned i=0;i<256;i++){
  RGBEntry c=vga.dac.rgb[i];
  auto expand=[](unsigned a){return (a<<2)|(a>>4);};
  f->palette[i]=expand(c.red)*65536+expand(c.green)*256+expand(c.blue);
 }
 active=true;
}
static inline void plotted(){
 if(SegPhys(ss)!=stackseg||SegPhys(ds)!=D||reg_di>=f->count)return;
 if(lastcall==reg_di){++callrepeats;return;}
 lastcall=reg_di;++f->returns;
 unsigned j=reg_di;
 Cmd& c=f->cmd[j];
 if(!c.flags){memcpy(prev,cur,64000);return;}
 if(c.ptr!=mem_readd(list+4*j)){++f->unexpected;return;}
 int left=hi(0,lo(c.x[0],lo(c.x[1],c.x[2]))-1);
 int right=lo(319,hi(c.x[0],hi(c.x[1],c.x[2]))+1);
 int top=hi(0,lo(c.y[0],lo(c.y[1],c.y[2]))-1);
 int bot=lo(199,hi(c.y[0],hi(c.y[1],c.y[2]))+1);
 ++f->nearDone;
 auto src=cur;
 if(left>right||top>bot)return;
 for(int y=top;y<=bot;++y){
  for(int i=y*320+left;i<=y*320+right;++i){
   unsigned k=src[i];if(k==prev[i])continue;
   prev[i]=k;f->owner[i]=j+1;
   unsigned rgb=f->palette[k];
   c.sum[0]+=rgb&255;c.sum[1]+=(rgb>>8)&255;c.sum[2]+=(rgb>>16)&255;++c.count;
  }
 }
}
static inline void submit(){
 auto dst=cur;
 memcpy(f->front,dst,64000);
 for(unsigned j=0;j<64000;j++){
  f->empty[j]=(f->sky[j]==f->scene[j] && dst[j]==f->sky[j] && dst[j]>=240);
  if(f->scene[j]!=dst[j]||prev[j]!=dst[j])f->owner[j]=0;
 }
 f->exit=(unsigned)(cur-MemBase);f->serial=++serial;active=false;done=after=0;
}
static inline void point(unsigned ip){
 if(ip==0x2b6c4){start();return;}
 if(!active)return;
 if(ip==0x2b6ea){plotted();return;}
 if(ip==after && SegPhys(ss)==stackseg && reg_sp==Bit16u(sp+4)){
  memcpy(f->scene,cur,64000);after=0;
 }
 if(ip==done && !after && SegPhys(ds)==D)submit();
}
}
extern "C" __declspec(dllexport) unsigned retro_stages(unsigned *out){
 if(out){out[0]=scope3::serial;out[1]=scope3::pass;out[2]=scope3::incomplete;out[3]=scope3::bad;out[4]=sizeof(scope3::Picture);out[5]=sizeof(scope3::Cmd);out[6]=scope3::repeats;out[7]=scope3::callrepeats;out[8]=scope3::another;}
 return scope3::serial;
}
extern "C" __declspec(dllexport) const void *retro_scene(unsigned index){
 if(!index||index>scope3::serial||scope3::serial-index>=4)return nullptr;
 return &scope3::pictures[index&3];
}
