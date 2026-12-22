// Post-pass for the private trial frontend. The original simulator still owns the scene.
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <vector>
#include <cstring>
#include <algorithm>
namespace structures {
using namespace std;
struct Vec {float x,y,z;};
struct Tex {uint16_t w,h;vector<unsigned char> p;};
struct Tri {uint8_t i[3],tex,uv[6];};
struct Object {Vec pos; vector<Vec> verts;vector<Tex> textures;vector<Tri> faces;};
struct Submitted {unsigned short type,flags;int depth;short x[3],y[3];unsigned short shade[3],count;int sum[3];uint32_t packed,ptr;};
struct Camera {int16_t x,y; int32_t fx,fy,eye[3],m[9],pad; uint16_t left,top,right,bottom;};
struct View {
 Camera cam; uint8_t front[64000],sky[64000];uint32_t palette[256];
 unsigned serial,pass,entry,exit,updates,mode,count,unseen,returns,unexpected,nearSeen,nearDone;
 uint8_t start[64000],scene[64000];uint16_t owner[64000];Submitted cmd[2048];
};
static_assert(sizeof(View)==483448 && sizeof(Tri)==10 && sizeof(Vec)==12);
static vector<Object> objects;
static bool distant=false;
static uint64_t stats[10];
static bool load(const char* file){
 objects.clear();distant=false;memset(stats,0,sizeof(stats));
 FILE *fp=fopen(file,"rb");if(!fp)return false;
 auto read=[&](void *p,size_t n){return fread(p,1,n,fp)==n;};
 uint32_t num=0,f=0;char sig[8];
 bool ok=read(sig,8)&&!memcmp(sig,"FDHOUSE3",8)&&read(&num,4)&&num<=128&&read(&f,4)&&f<2;
 for(unsigned i=0;i<num&&ok;++i){
  Object o;unsigned v,t,k;
  ok=read(&o.pos,12)&&read(&v,4)&&v>0&&v<=256&&read(&t,4)&&t>0&&t<=32&&read(&k,4)&&k<=1024;
  if(!ok)break;
  o.verts.resize(v);o.textures.resize(t);o.faces.resize(k);
  ok=read(o.verts.data(),v*12);
  for(auto &image:o.textures){
   if(!ok)break;
   ok=read(&image.w,2)&&read(&image.h,2)&&image.w>0&&image.h>0&&image.w<=512&&image.h<=512;
   if(ok){image.p.resize(image.w*image.h);ok=read(image.p.data(),image.p.size());}
  }
  if(!ok||!read(o.faces.data(),k*10)){ok=false;break;}
  for(auto &a:o.faces)if(a.tex>=t||a.i[0]>=v||a.i[1]>=v||a.i[2]>=v)ok=false;
  if(ok)objects.push_back(std::move(o));
 }
 ok=ok&&fgetc(fp)==EOF;fclose(fp);if(!ok)objects.clear();
 distant=ok&&f;return ok;
}
static Vec project(const Camera&c,Vec v){
 float x=v.x-c.eye[0]/256.f,y=v.y-c.eye[1]/256.f,z=v.z-c.eye[2]/256.f;
 auto dot=[&](int i){return (x*c.m[i]+y*c.m[i+1]+z*c.m[i+2])/256.f;};
 float f=dot(3);if(f<1)return {-1e5f,-1e5f,-1.f};
 return {c.x+c.fx/256.f*dot(0)/f,c.y-c.fy/256.f*dot(6)/f,1/f};
}
static float edge(Vec a,Vec b,float x,float y){return (b.x-a.x)*(y-a.y)-(b.y-a.y)*(x-a.x);}
struct Color {float r,g,b;};
static Color rgb(unsigned v){return {float(v>>16&255),float(v>>8&255),float(v&255)};}
static Color mix(Color a,Color b,float t){return {a.r+(b.r-a.r)*t,a.g+(b.g-a.g)*t,a.b+(b.b-a.b)*t};}
static unsigned toRGB(Color a){
 auto unit=[](float v){return unsigned(clamp(v+0.5f,0.f,255.f));};
 return unit(a.r)<<16|unit(a.g)<<8|unit(a.b);
}
static Color filter(const Tex&t, float u,float v,const uint32_t *pal,Color bg,bool far){
 float x=clamp(u,0.f,float(t.w-1)),y=clamp(v,0.f,float(t.h-1));
 int a=int(x),b=int(y),c=min(a+1,t.w-1),d=min(b+1,t.h-1);
 auto at=[&](int i,int j){auto k=t.p[i+j*t.w];return k>=240?bg:rgb(pal[k]);};
 if(far){
  int x1=max(0,a-3),x2=min(t.w-1,c+3),y1=max(0,b-3),y2=min(t.h-1,d+3);
  return mix(mix(at(x1,y1),at(x2,y1),.5f),mix(at(x1,y2),at(x2,y2),.5f),.5f);
 }
 return mix(mix(at(a,b),at(c,b),x-a),mix(at(a,d),at(c,d),x-a),y-b);
}
// Only test a distant model against the terrain in front of that fragment.
static bool clearRay(const Camera &c,const int16_t* map,Vec pos){
 float x0=c.eye[0]/256.f,y0=c.eye[1]/256.f,z0=c.eye[2]/256.f;
 float dx=pos.x-x0,dy=pos.y-y0,dz=pos.z-z0;
 int count=max(2,int(max(abs(dx),abs(dy))/80));
 for(int i=1;i<=count;i++){
  float u=float(i)/count;float xx=180+(x0+dx*u)*.001f,yy=180-(y0+dy*u)*.001f;
  if(xx<0||xx>=359||yy<0||yy>=359)return false;
  int ix=int(xx),iy=int(yy);const auto p=map+360*iy+ix;
  float a=xx-ix,b=yy-iy;
  float h=p[0]*(1-max(a,b))+p[361]*min(a,b)+(a>b?p[1]:p[360])*abs(a-b);
  if(h>z0+u*dz+1.0f)return false;
 }
 return true;
}
static float zbuf[1280*800];
static unsigned mark[1280*800],epoch=0;
static uint32_t maskOut[1280*800];
static int paint(const View&v,const int16_t* heights,unsigned *screen,const Object&o,const Tri&t,
                 const Vec*pt,int cmd,float distance){
 const bool far=cmd<0;
 Vec a=pt[0],b=pt[1],c=pt[2];
 if(min({a.z,b.z,c.z})<=0)return 0;
 float area=edge(a,b,c.x,c.y);if(abs(area)<.0001f)return 0;
 float inv=1/area;
 int x0=max(0,int(floor(min({a.x,b.x,c.x})*4))-2),y0=max(0,int(floor(min({a.y,b.y,c.y})*4))-2);
 int x1=min(1279,int(ceil(max({a.x,b.x,c.x})*4))+3),y1=min(799,int(ceil(max({a.y,b.y,c.y})*4))+3);
 int hits=0;
 for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
  int cell=(y/4)*320+x/4,idx=y*1280+x;
  if(far){
   if(!v.sky[cell]||v.owner[cell]||x/4<v.cam.left||x/4>v.cam.right||y/4<v.cam.top||y/4>v.cam.bottom)continue;
  }else if(v.owner[cell]!=cmd+1)continue;
  float px=(x+.5f)*.25f-.5f,py=(y+.5f)*.25f-.5f;
  float l=edge(b,c,px,py)*inv,m=edge(c,a,px,py)*inv,n=1-l-m;
  if(min({l,m,n})<-.0001f)continue;
  float dep=l*a.z+m*b.z+n*c.z;
  if(far&&mark[idx]==epoch&&zbuf[idx]>=dep)continue;
  float p=l*a.z/dep,q=m*b.z/dep,r=1-p-q;
  if(far){
   Vec aa=o.verts[t.i[0]],bb=o.verts[t.i[1]],cc=o.verts[t.i[2]];
   Vec hit={p*aa.x+q*bb.x+r*cc.x,p*aa.y+q*bb.y+r*cc.y,p*aa.z+q*bb.z+r*cc.z};
   if(!clearRay(v.cam,heights,hit)){++stats[5];continue;}
   if(mark[idx]!=epoch)maskOut[idx]=screen[idx];
   mark[idx]=epoch;zbuf[idx]=dep;
  }
  Color old=rgb(far?maskOut[idx]:screen[idx]);
  float u=p*t.uv[0]+q*t.uv[2]+r*t.uv[4],w=p*t.uv[1]+q*t.uv[3]+r*t.uv[5];
  Color surface=filter(o.textures[t.tex],u,w,v.palette,old,far);
  float amount=far?.85f*clamp((distance-9000.f)/950.f,.0f,1.f)*clamp((41000.f-distance)/24000.f,0.f,1.f):.78f;
  screen[idx]=toRGB(mix(old,surface,amount));++hits;
 }
 return hits;
}
static void pass(const void*ptr,const int16_t*heights,uint32_t *out){
 ++stats[0];++epoch;
 const auto &v=*static_cast<const View*>(ptr);
 if(v.count>2048||objects.empty())return;
 uint8_t taken[2048]={};
 for(const Object&o:objects){
  auto center=project(v.cam,o.pos);if(center.z<=0)continue;
  const float dx=o.pos.x-v.cam.eye[0]/256.f,dy=o.pos.y-v.cam.eye[1]/256.f;
  float distance=sqrt(dx*dx+dy*dy);
  bool far=distance>9000;
  if(distance>=41000||(far&&!distant))continue;
  float margin=400*v.cam.fx/256.f*center.z;
  if(center.x<-margin||center.y<-margin||center.x>320+margin||center.y>200+margin)continue;
  Vec pr[256];int i=0;
  for(const auto &p:o.verts)pr[i++]=project(v.cam,p);
  if(far){
   int pixels=0;
   for(const Tri&t:o.faces){
    Vec pts[3]={pr[t.i[0]],pr[t.i[1]],pr[t.i[2]]};
    pixels+=paint(v,heights,out,o,t,pts,-1,distance);
   }
   if(pixels){++stats[3];stats[4]+=pixels;}
   continue;
  }
  // An intact near building must match at least two independently submitted faces.
  // Keep the exact sorted positions and the visible owner of the corresponding pixels.
  struct Match {unsigned j;const Tri *face;Vec pts[3];};
  vector<Match> matches;
  for(unsigned j=0;j<v.count;++j){
   const auto&cmd=v.cmd[j];if(taken[j]||cmd.flags!=2||cmd.type!=0x17cd||!cmd.count)continue;
   if(abs(cmd.x[0]-center.x)>margin+4||abs(cmd.y[0]-center.y)>margin+4)continue;
   float best=10.5f;Match pick{};pick.j=j;
   for(const Tri&t:o.faces)for(int offset=0;offset<3;offset++){
    float err=0;Vec pts[3];
    for(int x=0;x<3;x++){
     int k=(x+offset)%3;Vec actual=pr[t.i[x]];
     float sx=cmd.x[k],sy=cmd.y[k];
     err+=(actual.x-sx)*(actual.x-sx)+(actual.y-sy)*(actual.y-sy);
     pts[x]={sx,sy,actual.z};
    }
    if(err<best){best=err;pick.face=&t;copy_n(pts,3,pick.pts);}
   }
   if(pick.face)matches.push_back(pick);
  }
  if(matches.size()<2)continue;
  for(auto&m:matches){
   auto cnt=paint(v,heights,out,o,*m.face,m.pts,m.j,distance);
   if(cnt){++stats[1];stats[2]+=cnt;taken[m.j]=1;}
  }
 }
}
}
#ifdef FD_OFFLINE
extern "C" __declspec(dllexport) int structure_init(const char*p){return structures::load(p);}
extern "C" __declspec(dllexport) void structure_pass(const void*p,const int16_t*h,uint32_t*o,uint64_t*s){
 structures::pass(p,h,o);memcpy(s,structures::stats,sizeof(structures::stats));
}
#endif

