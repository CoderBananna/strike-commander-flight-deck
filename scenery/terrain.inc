// R3-compatible CPU renderer. One invocation at a time per emulator.
// Each strip owns 24 complete rows of the output, depth and face buffers.
// The source image and pre-binned lists are immutable until every worker joins.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <emmintrin.h>
#include <atomic>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <algorithm>
#include <cstring>
using namespace std;
struct View {int16_t u,v; int32_t fx,fy,pos[3],m[9],pad; uint16_t x0,y0,x1,y1;};
#include "materials.inc"
constexpr int W=1280,H=800,scale=4,lines=24,bands=(H+lines-1)/lines;
struct Point{float x,y,z;__m128 color;};
static uint32_t background[64000];
static uint16_t face[W*H];
static float depth[W*H];
static int lastSky[320];
static inline float orient(const Point&a,const Point&b,const Point&c){return (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);}
struct TileCmd {const Point *a,*b,*c; int left,right,top,bottom; float inv; unsigned tex;bool second;};
static constexpr int MaxTerrain=2*88*88;
static TileCmd tri[MaxTerrain];
static unsigned ntri=0;
static Point plane[91][91];
static __m128 tones[256];
struct alignas(64) Band{
 unsigned st[24],count[6];
 int nf,nt;
 uint16_t nearIds[2048],farIds[MaxTerrain];
};
static Band jobs[bands];
static inline __m128 unpackRgb(unsigned pixel){
 auto val=_mm_cvtsi32_si128(pixel);
 auto zero=_mm_setzero_si128();
 return _mm_cvtepi32_ps(_mm_unpacklo_epi16(_mm_unpacklo_epi8(val,zero),zero));
}
static inline uint32_t packRgb(__m128 val){
 auto pixel=_mm_cvttps_epi32(_mm_add_ps(val,_mm_set1_ps(.5f)));
 auto a=_mm_packs_epi32(pixel,pixel);
 return _mm_cvtsi128_si32(_mm_packus_epi16(a,a))&0xffffff;
}
static inline __m128 mix4(__m128 a,__m128 b,float t){return _mm_add_ps(a,_mm_mul_ps(_mm_sub_ps(b,a),_mm_set1_ps(t)));}
static inline __m128 colorAt(int h,__m128 fallback){return h>=224?fallback:tones[h];}
static inline __m128 lookup(const uint8_t *px,int n,int i,int j,float u,float v,__m128 fallback){
 const uint8_t* p=px+j*n+i;
 __m128 a=mix4(colorAt(p[0],fallback),colorAt(p[1],fallback),u);
 __m128 b=mix4(colorAt(p[n],fallback),colorAt(p[n+1],fallback),u);
 return mix4(a,b,v);
}
static inline __m128 filterTile(const Tile&t,float u,float v,float s,__m128 fallback){
 int n=t.side;
 const float maxuv=n-1.f;
 float a=clamp((u-s)*maxuv,0.f,maxuv),b=clamp((u+s)*maxuv,0.f,maxuv);
 float c=clamp((v-s)*maxuv,0.f,maxuv),d=clamp((v+s)*maxuv,0.f,maxuv);
 int l=min(int(a),n-2),r=min(int(b),n-2),top=min(int(c),n-2),bottom=min(int(d),n-2);
 a-=l;b-=r;c-=top;d-=bottom;
 __m128 lt=lookup(t.px,n,l,top,a,c,fallback),rt=lookup(t.px,n,r,top,b,c,fallback);
 __m128 lb=lookup(t.px,n,l,bottom,a,d,fallback),rb=lookup(t.px,n,r,bottom,b,d,fallback);
 return mix4(mix4(lt,rt,.5f),mix4(lb,rb,.5f),.5f);
}
static inline void queueFace(const Point&a,const Point&b,const Point&c,unsigned tex,bool second,int yl){
 if(min({a.z,b.z,c.z})<=0)return;
 if(max({a.y,b.y,c.y})<0||max({a.x,b.x,c.x})<0||min({a.x,b.x,c.x})>=W||min({a.y,b.y,c.y})>yl+1)return;
 float area=orient(a,b,c);if(fabs(area)<.001f)return;
 int l=max(0,int(floor(min({a.x,b.x,c.x})))),r=min(W-1,int(max({a.x,b.x,c.x})));
 int t=max(0,int(floor(min({a.y,b.y,c.y})))),e=min(yl,int(max({a.y,b.y,c.y})));
 if(t>e||l>r)return;
 unsigned id=ntri++;
 tri[id]={&a,&b,&c,l,r,t,e,1.f/area,tex,second};
 for(int j=t/lines;j<=e/lines;j++){auto &band=jobs[j];band.farIds[band.nf++]=id;}
}
template<bool textured>
static inline void draw(const TileCmd& cmd,const uint8_t *mask,uint32_t *out,Band &band,int start,int last){
 auto& a=*cmd.a;auto& b=*cmd.b;auto& c=*cmd.c;
 const float inv=cmd.inv;
 for(int y=max(cmd.top,start);y<=min(cmd.bottom,last);y++){
  const auto sky=mask+(y/4)*320;
  const auto bg=background+(y/4)*320;
  const float py=y+.5f;
  const float uy=(c.x-b.x)*(py-b.y),vy=(a.x-c.x)*(py-c.y);
  for(int x=cmd.left;x<=cmd.right;x++){
   if(!sky[x/4]||y>lastSky[x/4]){x|=3;continue;}
   float px=x+.5f;
   float u=(uy-(c.y-b.y)*(px-b.x))*inv,v=(vy-(a.y-c.y)*(px-c.x))*inv,w=1-u-v;
   if(min({u,v,w})<-.0001f)continue;
   float za=u*a.z,zb=v*b.z,z=za+zb+w*c.z;
   int i=y*W+x;
   if(z<=depth[i])continue;
   band.st[12]+=depth[i]==0;
   depth[i]=z;
   float range=1.f/z;
   float fog=clamp((range-6500.f)/41000.f,0.f,.76f);
   float pa=za*range,pb=zb*range,pc=1-pa-pb;
   __m128 color=_mm_add_ps(_mm_add_ps(_mm_mul_ps(_mm_set1_ps(pa),a.color),_mm_mul_ps(_mm_set1_ps(pb),b.color)),_mm_mul_ps(_mm_set1_ps(pc),c.color));
   if constexpr(textured){
    float tu=cmd.second?pb:pb+pc,tv=cmd.second?pb+pc:pc;
    float spread=min(.046f,.00000065f*range);
    color=mix4(color,filterTile(tiles[cmd.tex],tu,tv,spread,color),.9f-.18f*fog);
    ++band.count[range<7000?1:range<16000?2:range<30000?3:4];
    if(cmd.tex>=216)++band.count[5];
   }else ++band.count[0];
   if(fog>0)color=mix4(color,_mm_set_ps(0,165,178,191),fog);
   if(range>35500)color=mix4(color,unpackRgb(bg[x/4]),min(1.f,(range-35500.f)/5400.f));
   out[i]=packRgb(color);
  }
 }
}
