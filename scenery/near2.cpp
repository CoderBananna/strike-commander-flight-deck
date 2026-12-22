#include "terrain.inc"
struct Cmd { unsigned short type, flags; int depth; short x[3], y[3]; unsigned short shade[3],count; int sum[3]; unsigned packed,ptr; };
struct Picture {
 unsigned char view[72],front[64000],empty[64000];
 unsigned palette[256];
 unsigned serial,pass,entry,exit,updates,mode,count,unseen,returns,unexpected,nearSeen,nearDone;
 unsigned char sky[64000],scene[64000];
 unsigned short owner[64000];
 Cmd cmd[2048];
};
static_assert(sizeof(Picture)==483448 && sizeof(Cmd)==48);
static inline unsigned mixrgb(unsigned a,unsigned b,unsigned k){
 const unsigned mask=0xff00ff;
 return (((a&mask)*(256-k)+(b&mask)*k+0x800080)>>8&mask)|(((a&65280)*(256-k)+(b&65280)*k+32768)>>8&65280);
}
static inline unsigned avg(const Cmd &c){
 int n=c.count;return (c.sum[0]+n/2)/n|(((c.sum[1]+n/2)/n)<<8)|(((c.sum[2]+n/2)/n)<<16);
}
// Protect the native overlay and any drawing we could not classify.
static unsigned char group[64000];
static auto &pix=background;
static uint32_t baseclr[2049];
static inline int edge(int ax,int ay,int bx,int by,int x,int y){
 return (bx-ax)*(y-ay)-(by-ay)*(x-ax);
}
static bool enqueue(const Cmd&c,unsigned id){
 int maxabs=0;
 for(unsigned j=0;j<3;j++)maxabs=max({maxabs,abs((int)c.x[j]),abs((int)c.y[j])});
 if(maxabs>1760)return false;
 int a=c.x[0]*8+4,b=c.y[0]*8+4,d=c.x[1]*8+4,e=c.y[1]*8+4,g=c.x[2]*8+4,h=c.y[2]*8+4;
 int area=edge(a,b,d,e,g,h);
 if(!area)return false;
 if(area<0){swap(d,g);swap(e,h);}
 int l=max(0,min({a,d,g})/2),r=min(W-1,max({a,d,g})/2);
 int top=max(0,min({b,e,h})/2),bot=min(H-1,max({b,e,h})/2);
 if(l>r||top>bot)return false;

 for(int k=top/lines;k<=bot/lines;k++){auto& b=jobs[k];b.nearIds[b.nt++]=id;}
 return true;
}
static void cover(const Cmd&c,unsigned id,int start,int last){
 int a=c.x[0]*8+4,b=c.y[0]*8+4,d=c.x[1]*8+4,e=c.y[1]*8+4,g=c.x[2]*8+4,h=c.y[2]*8+4;
 if(edge(a,b,d,e,g,h)<0){swap(d,g);swap(e,h);}
 int l=max(0,min({a,d,g})/2),r=min(W-1,max({a,d,g})/2);
 int top=max(start,min({b,e,h})/2),bot=min(last,max({b,e,h})/2);
 int xn=l*2+1,yn=top*2+1;
 int L=edge(a,b,d,e,xn,yn),M=edge(d,e,g,h,xn,yn),N=edge(g,h,a,b,xn,yn);
 for(int y=top;y<=bot;y++,L+=(d-a)*2,M+=(g-d)*2,N+=(a-g)*2){
  int u=L,v=M,w=N;
  for(int x=l;x<=r;x++,u+=(b-e)*2,v+=(e-h)*2,w+=(h-b)*2){
   if((u|v|w)>=0)face[y*W+x]=id;
  }
 }
}
static int ramp(int k){
 static constexpr int start[]={160,32,96,64,128,0,184,96},span[]={7,23,23,23,23,23,15,23};
 int m=land[k].kind&7;return start[m]+(land[k].shade*span[m]+127)/255;
}
static int plan(const Picture* f,const int16_t*map,int radius){
 const auto palette=f->palette;
 const auto capture=f->view;
 if(!ready)materials("land.bin");
 if(ready!=1)return -4;
 ++texCounters[6];
 View s;memcpy(&s,capture,sizeof s);
 if(s.x0>s.x1||s.y0>s.y1||s.x1>319 || s.y1>199 || s.u<0 || s.u>319 || s.v<0|| s.v>199 || s.fx<12000 || s.fy<10000||s.fx>180000||s.fy>180000||radius<9||radius>44)return -1;
 for(int j=0;j<9;j+=3){
  double len=0;for(int k=0;k<3;k++)len+=double(s.m[k+j])*s.m[k+j];
  if(fabs(len-65536)>2600)return -2;
 }

 for(int i=0;i<256;++i)tones[i]=unpackRgb(palette[i]);
 int ymax=-1;fill_n(lastSky,320,-1);
 for(int x=s.x0;x<=s.x1;x++){
  int y=s.y1;while(y>=s.y0&&!f->empty[320*y+x])--y;
  if(y>=s.y0){ymax=max(ymax,y);lastSky[x]=y*4+3;}
 }
 if(ymax<0)return 0;
 int yl=(ymax+1)*4-1;
 float X=s.pos[0]/256.f,Y=s.pos[1]/256.f,Z=s.pos[2]/256.f;
 int xc=180+lround(X/1000),yc=180-lround(Y/1000);
 if(xc<0||yc<0||xc>359||yc>359)return -3;

 int xmin=max(0,xc-radius),xmax=min(359,xc+radius),ymin=max(0,yc-radius),yend=min(359,yc+radius);
 for(int j=ymin;j<=yend;j++)for(int i=xmin;i<=xmax;i++){
  float x=1000*(i-180)-X,y=1000*(180-j)-Y,z=map[360*j+i]-Z;
  auto dot=[&](int k){return (x*s.m[k]+y*s.m[k+1]+z*s.m[k+2])/256.f;};
  float f=dot(3);
  Point& p=plane[j-ymin][i-xmin];p.z=-1;
  if(f<1800||f>41600||x*x+y*y>41600.f*41600)continue;
  int k=360*j+i;
  p={(s.u+s.fx/256.f*dot(0)/f)*scale,(s.v-s.fy/256.f*dot(6)/f)*scale,1/f,unpackRgb(palette[ramp(k)])};
 }
 for(int j=ymin;j<yend;j++)for(int i=xmin;i<xmax;i++){
  // The native 15-wide patch can stop well short of the nominal footprint.
  // Overlap the native grid. draw() only covers eligible background samples.
  auto &a=plane[j-ymin][i-xmin],&b=plane[j-ymin][i+1-xmin],&c=plane[j+1-ymin][i-xmin],&d=plane[j+1-ymin][i+1-xmin];
  const auto& cell=land[j*360+i];
  queueFace(a,b,d,cell.top,false,yl);
  queueFace(a,d,c,cell.bottom,true,yl);
 }

 return yl;
}

static unsigned flat[2049];
static void farStrip(Band&b,const unsigned char*mask,unsigned*out,int start,int end){
 if(b.nf){
  fill(depth+start*W,depth+end*W,0.f);
  for(int i=0;i<b.nf;i++){
   const TileCmd &t=tri[b.farIds[i]];
   if(t.tex<255)draw<true>(t,mask,out,b,start,end-1);
   else draw<false>(t,mask,out,b,start,end-1);
  }
 }
 }
static void strip(int k,const Picture*f,unsigned*out){
 Band&b=jobs[k];
 int start=k*lines,end=min(H,start+lines);
 auto st=b.st;
 auto mask=f->empty;
 for(int y=start/4;y<end/4;y++){
  uint32_t *src=out+4*W*y;
  for(int x=0;x<320;x++)_mm_storeu_si128((__m128i*)(src+x*4),_mm_set1_epi32(background[y*320+x]));
  for(int n=1;n<4;n++)memcpy(src+W*n,src,4*W);
 }
 farStrip(b,mask,out,start,end);
 if(!f->nearDone)return;
 fill(face+start*W,face+end*W,0);
 for(int i=0;i<b.nt;i++){
  unsigned id=b.nearIds[i];
  cover(f->cmd[id-1],id,start,end-1);
 }
 // Texture detail comes from final visible samples within the corresponding draw family.
 // Commands are replayed in painter order, including their original integer screen vertices.
 for(int i=start/4*320;i<end/4*320;i++){
  int kind=group[i];if(!kind)continue;
  int x=i%320,y=i/320;
  const unsigned center=pix[i],own=f->owner[i];
  unsigned changedmask=0;unsigned first=0;
  const int dx[2]={x>0?-1:0,x<319?1:0},dy[2]={y>0?-320:0,y<199?320:0};
  // A complete 4x4 ground block only has one owner and no edge crossings.
  // Compare all sixteen IDs. Boundary pixels still go through the original rules.
  int startPixel=y*4*W+x*4;
  if(kind==1){
   const auto *row=face+startPixel;
   const unsigned id=row[0];
   if(id&&f->cmd[id-1].flags==1){
    __m128i a=_mm_unpacklo_epi64(_mm_loadl_epi64((const __m128i*)row),_mm_loadl_epi64((const __m128i*)(row+W)));
    __m128i b=_mm_unpacklo_epi64(_mm_loadl_epi64((const __m128i*)(row+2*W)),_mm_loadl_epi64((const __m128i*)(row+3*W)));
    auto tag=_mm_set1_epi16(short(id));
    if(_mm_movemask_epi8(_mm_and_si128(_mm_cmpeq_epi16(a,tag),_mm_cmpeq_epi16(b,tag)))==65535){
     st[17]+=16;
     const unsigned color=flat[id];
     if(color!=0xffffffff){
      st[19]+=16*(color!=center);
      for(int v=0;v<4;v++)_mm_storeu_si128((__m128i*)(out+startPixel+v*W),_mm_set1_epi32(color));
      continue;
     }
     // Skip interpolation only if all inputs that could contribute are identical.
     if(x>0&&x<319&&y>0&&y<199){
      unsigned diff=0;
      for(int off=-320;off<=320;off+=320){
       diff|=(pix[i+off-1]^center)|(pix[i+off]^center)|(pix[i+off+1]^center);
      }
      if(!diff){
       for(int v=0;v<4;v++)_mm_storeu_si128((__m128i*)(out+startPixel+v*W),_mm_set1_epi32(center));
       continue;
      }
     }
     unsigned nonzero=0;
     for(int v=0;v<4;v++){
      int vo=dy[v>>1],j=i+vo;
      unsigned wy=v==0||v==3?96:32;
      unsigned yc=group[j]==1?mixrgb(center,pix[j],wy):center;
      for(int side=0;side<2;side++){
       int adj=i+dx[side],diagonal=adj+vo;
       unsigned right=group[adj]==1?pix[adj]:center;
       unsigned corner=group[diagonal]==1?mixrgb(right,pix[diagonal],wy):right;
       unsigned t=mixrgb(yc,corner,side?32:96),s=mixrgb(yc,corner,side?96:32);
       int at=startPixel+v*W+side*2;
       out[at]=t;out[at+1]=s;
       nonzero+=(t!=center)+(s!=center);
       if(v==0&&side==0)first=t;
       changedmask|=(t^first)|(s^first);
      }
     }
     st[19]+=nonzero;
     if(changedmask)++st[21];
     continue;
    }
   }
  }

  for(int v=0;v<4;v++){
   int vo=dy[v>>1],j=i+vo;unsigned wy=v==0||v==3?96:32;
   unsigned ycol=group[j]==kind?mixrgb(center,pix[j],wy):center;
   for(int u=0;u<4;u++){
    int index=(y*4+v)*W+x*4+u;
    int ho=dx[u>>1],k=i+ho,q=k+vo;
    unsigned wx=u==0||u==3?96:32;
    unsigned right=group[k]==kind?pix[k]:center;
    unsigned blend=group[q]==kind?mixrgb(right,pix[q],wy):right;
    unsigned sampled=mixrgb(ycol,blend,wx);
    unsigned id=face[index],color=sampled;
    if(id && f->cmd[id-1].flags==kind){
     const auto& c=f->cmd[id-1];
     if(kind==2){
      if(id!=own && c.count>2)color=baseclr[id];
      else if(c.type==0x17c9 || c.type==0x17d5)color=mixrgb(center,baseclr[id],165);
      else color=mixrgb(center,sampled,132);
     }else if(c.type==0x1846 && (c.shade[0]>>8)==(c.shade[1]>>8) && (c.shade[1]>>8)==(c.shade[2]>>8)){
      unsigned int solid=f->palette[c.shade[0]>>8];
      if(solid==baseclr[id])color=solid;
     }
     ++st[16+kind];
    }
    if(id && kind==1 && f->cmd[id-1].flags==2 && f->cmd[id-1].count>2 && id>own && (group[k]==2||group[j]==2||group[q]==2)){
      color=baseclr[id];++st[23];
    }else if(id && kind==2 && f->cmd[id-1].flags==1 && f->cmd[own-1].count>4 && id<own && (group[k]==1||group[j]==1||group[q]==1)){
      int adj=group[k]==1?k:group[j]==1?j:q;
      if(f->owner[adj]==id){color=pix[adj];++st[23];}
    }
    if(color!=center)++st[18+kind];
    if(u==0&&v==0)first=color;else changedmask|=first^color;
    out[index]=color;
   }
  }
  if(changedmask)++st[20+kind];
 }

}
struct Batch {atomic<int> next{0};const Picture*f;unsigned*out;};
static void drain(Batch &batch){
 for(;;){
  int k=batch.next.fetch_add(1,memory_order_relaxed);
  if(k>=bands)return;
  strip(k,batch.f,batch.out);
 }
}
static VOID CALLBACK work(PTP_CALLBACK_INSTANCE,void *ctx,PTP_WORK){
 drain(*static_cast<Batch*>(ctx));
}
static int width(){
 SYSTEM_INFO info;GetSystemInfo(&info);
 int n=min(6,max(1,int(info.dwNumberOfProcessors/2)));
 char buf[8];DWORD len=GetEnvironmentVariableA("FD_RENDER_THREADS",buf,sizeof(buf));
 if(len&&len<sizeof(buf)){int m=atoi(buf);if(m>0)n=min(m,8);}
 return n;
}
static int lanes=0;
extern "C" __declspec(dllexport) int concurrency(){if(!lanes)lanes=width();return lanes;}
extern "C" __declspec(dllexport) void set_workers(int n){lanes=clamp(n,1,8);}
extern "C" __declspec(dllexport) int render(const Picture* f,const int16_t* field,uint32_t* out,unsigned* st){
 fill_n(st,24,0);
 st[0]=1;st[1]=f->count;st[2]=f->returns;st[3]=f->nearSeen;st[4]=f->nearDone;
 st[5]=f->unexpected;st[6]=(f->mode==2);st[7]=(f->mode>=3);st[8]=(f->exit==0x188000);st[9]=(f->exit==0x198000);

 ntri=0;
 for(auto&b:jobs){b.nt=b.nf=0;fill_n(b.count,6,0);fill_n(b.st,24,0);}
 int farcount=plan(f,field,41);
 if(farcount<0||f->count>2048 ||f->mode>3 || !(st[8]+st[9])){
  st[10]=1;
  // Preserve R3 diagnostic counts on rejected legacy captures with no page ID.
  if(farcount>=0)for(int k=0;k<bands;k++){
   auto &b=jobs[k];
   farStrip(b,f->empty,out,k*lines,min(H,(k+1)*lines));
   for(int j=0;j<6;j++)texCounters[j]+=b.count[j];
  }
  for(int y=0;y<H;y++)for(int x=0;x<W;x++)out[y*W+x]=f->palette[f->front[(y/4)*320+x/4]];
  return -1;
 }

 int pixels=0;
 for(int i=0;i<64000;i++){
  int n=f->owner[i];
  group[i]=f->nearDone && n&&n<=int(f->count)?f->cmd[n-1].flags:0;
  if(group[i]){++st[12+group[i]];++pixels;}
  pix[i]=f->palette[f->front[i]];
 }
 if(pixels)for(unsigned i=0;i<f->count;i++){
  const auto& c=f->cmd[i];if(!c.flags||!c.count)continue;
  unsigned id=i+1;baseclr[id]=avg(c);
  flat[id]=0xffffffff;
  if(c.type==0x1846 && (c.shade[0]>>8)==(c.shade[1]>>8) && (c.shade[1]>>8)==(c.shade[2]>>8) && f->palette[c.shade[0]>>8]==baseclr[id])flat[id]=baseclr[id];
  if(enqueue(c,id))++st[14+c.flags];
 }
 Batch batch;batch.f=f;batch.out=out;
 if(!lanes)lanes=width();
 PTP_WORK task=lanes>1?CreateThreadpoolWork(work,&batch,nullptr):nullptr;
 if(task)for(int i=1;i<lanes;i++)SubmitThreadpoolWork(task);
 drain(batch);
 if(task){WaitForThreadpoolWorkCallbacks(task,FALSE);CloseThreadpoolWork(task);}
 for(auto&b:jobs){
  for(int j=0;j<6;j++)texCounters[j]+=b.count[j];
  for(int j=12;j<24;j++)st[j]+=b.st[j];
 }
 st[11]=st[12]>0;
 return pixels;
}
