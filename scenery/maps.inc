// Flight Deck. Read only the verified CD edition. Each scene supplies its own map name.
// GPL-2.0-or-later. The host never writes to DOS memory.
#include <stdexcept>
#include <cstdlib>
#include <string_view>
#include <memory>
#include <cctype>
#include <windows.h>
namespace scenery {
using namespace std;
using Bytes=vector<uint8_t>;
struct Map { const char* file; unsigned offset,length; };
constexpr Map maps[]={
{"ALASKA.PAK",3407872,506671},{"ANDMAL1.PAK",3915776,531179},{"ANDMAL2.PAK",4448256,553538},
{"ARENA.PAK",5003264,485314},{"CANYON.PAK",30064640,523559},{"EGYPT.PAK",30588928,496969},
{"EUROPE.PAK",31086592,495688},{"HAWAII.PAK",31602688,160566},{"IRELAND.PAK",32092160,284097},
{"MAURITAN.PAK",40441856,514955},{"NICARAGA.PAK",41172992,470089},{"QUEBEC.PAK",43194368,522816},
{"RHODEI.PAK",43720704,493137},{"SANFRAN.PAK",44214272,383423},{"SIBERIA.PAK",44613632,570132},
{"SOAFRICA.PAK",45185024,513854},{"SYRIA.PAK",46446592,556754},{"TURKEY.PAK",90593280,503320}};
static const Map *active=nullptr;
static bool preview=false,loaded=false,hard=false;
static void check(bool ok){if(!ok)throw runtime_error("Unsupported scenery record");}
static Bytes readAt(ifstream &in,unsigned pos,unsigned size){
 check(size>0 && size<=9000000);
 Bytes data(size); in.seekg(pos);check(bool(in.read((char*)data.data(),size)));return data;
}
template<typename T> static T value(const Bytes& b,size_t i){
 check(i<=b.size()&&sizeof(T)<=b.size()-i);T v;memcpy(&v,b.data()+i,sizeof v);return v;
}
static unsigned word(const Bytes& b,size_t i){return value<uint16_t>(b,i);}
static unsigned dword(const Bytes& b,size_t i){return value<uint32_t>(b,i);}
template<typename T>static void put(Bytes&b,T t){
 const uint8_t *p=(const uint8_t*)&t;b.insert(b.end(),p,p+sizeof t);
}
static Bytes member(const Bytes&b,unsigned i){
 auto at=[&](int k){return dword(b,4*k)&0xffffff;};
 unsigned off=at(1),a=at(i+1),end=4*(i+2)<off?at(i+2):at(0);
 check(4*(i+1)<off && off<=a && a<=end && end<=b.size());
 return Bytes(b.begin()+a,b.begin()+end);
}
// LSB-first LZW with explicit reset/end and a 12-bit dictionary.
static Bytes unpack(const Bytes&src,size_t start,size_t need){
 check(need&&need<=512*512);
 vector<Bytes> table;table.reserve(4096);
 Bytes out,prev; out.reserve(need);
 int width=9;size_t pos=8*start;
 while(out.size()<need){
  check(pos+width<=src.size()*8);
  unsigned code=0;
  for(int i=0;i<width;i++,pos++)code|=((src[pos/8]>>(pos%8))&1)<<i;
  if(code==256){
   table.clear();for(int i=0;i<256;i++)table.push_back(Bytes(1,uint8_t(i)));
   table.resize(258);prev.clear();width=9;continue;
  }
  if(code==257)break;
  check(code<table.size()||(code==table.size()&&!prev.empty()));
  Bytes cur=code==table.size()?prev:table[code];
  if(code==table.size())cur.push_back(prev[0]);
  check(!cur.empty()&&out.size()+cur.size()<=need);
  if(!prev.empty()&&table.size()<4096){
   prev.push_back(cur[0]);table.push_back(move(prev));
   if(width<12&&table.size()==(1u<<width))width++;
  }
  out.insert(out.end(),cur.begin(),cur.end());prev=move(cur);
 }
 check(out.size()==need);return out;
}
using Chunks=vector<pair<string,Bytes>>;
static void chunks(const Bytes&b,size_t p,size_t end,Chunks&out,int depth=0){
 check(depth<12);
 while(p+8<=end){
  string tag((const char*)&b[p],4);unsigned n=__builtin_bswap32(dword(b,p+4));p+=8;
  check(n<=end-p);
  if(tag=="FORM"){check(n>=4);chunks(b,p+4,p+n,out,depth+1);}
  else out.emplace_back(tag,Bytes(b.begin()+p,b.begin()+p+n));
  p+=n+(n&1);
 }
}
static Bytes buildings(const Bytes&pak,ifstream&cd){
 const unsigned base=0x53c000;
 const set<string> models={"DRUMB16","DRUMC24","DRUMD24","EASTC10","FAC14","HANGAR3","HANGB22","OILOF23","REFC10","SFB20","SFTA16","TOWA24","TOWB24","OFFA10","OFFB10","OFFC10","OFFD10","OFFE10","OFFF10","OFFG10"};
 auto lib=readAt(cd,base,8+545*74);check(dword(lib,0)==545);
 map<string,pair<unsigned,unsigned>> dir;
 for(int j=0;j<545;j++){
  unsigned off=8+74*j;string s((char*)&lib[off+1],65);s.resize(strnlen(s.c_str(),65));
  if(s.find("\\OBJECTS\\")!=string::npos)dir[s.substr(s.rfind('\\')+1)]={dword(lib,off+66),dword(lib,off+70)};
 }
 Bytes out={'F','D','H','O','U','S','E','3'};put(out,0u);put(out,unsigned(preview));
 auto data=member(pak,5);unsigned count=0;
 for(int cell=0;cell<324;cell++){
  auto q=member(data,cell);if(q.empty())continue;
  unsigned num=word(q,0);check(num*70+2==q.size());
  for(unsigned j=0;j<num;j++){
   size_t i=2+j*70;
   string name((char*)&q[i],8);name.resize(strnlen(name.c_str(),8));if(!models.count(name))continue;
   auto loc=dir.at(name+".IFF");check(loc.first<171974656-base&&loc.second<=171974656-base-loc.first);
   auto file=readAt(cd,base+loc.first,loc.second);Chunks parts;chunks(file,0,file.size(),parts);
   map<string,Bytes> tag;unsigned images=0;
   for(auto&z:parts){tag[z.first]=z.second;images+=z.first=="TXMP";}
   const auto&verts=tag.at("VERT");const auto&uv=tag.at("UVXY");const auto&faces=tag.at("VTRI");
   check(++count<=128 && verts.size()%12==0 && uv.size()%8==0 && faces.size()%8==0 && images<=64);
   for(int a=0;a<3;a++)put(out,float(value<int32_t>(q,i+22+4*a)/256.));
   put(out,unsigned(verts.size()/12));put(out,images);put(out,unsigned(uv.size()/8));
   for(unsigned v=0;v<verts.size();v+=12)for(int a=0;a<3;a++){
    double x=0;
    for(int k=0;k<3;k++)x+=double(value<int32_t>(verts,v+k*4))*value<int32_t>(q,i+34+4*(k*3+a))/256.;
    put(out,float((value<int32_t>(q,i+22+4*a)+x)/256.));
   }
   for(auto&z:parts)if(z.first=="TXMP"){
    const auto&m=z.second;unsigned w=word(m,8),h=word(m,10);
    check(w>0&&w<=512&&h>0&&h<=512&&word(m,12)==0x5a4c);
    put(out,uint16_t(w));put(out,uint16_t(h));auto tex=unpack(m,14,w*h);
    out.insert(out.end(),tex.begin(),tex.end());
   }
   for(unsigned v=0;v<uv.size();v+=8){
    unsigned a=8*uv[v]+1;check(a+3<=faces.size());
    out.insert(out.end(),faces.begin()+a,faces.begin()+a+3);
    out.insert(out.end(),uv.begin()+v+1,uv.begin()+v+8);
   }
  }
 }
 memcpy(out.data()+8,&count,4);return out;
}
// Existing renderer ABI takes a file name. Give each load its own short-lived file.
struct Scratch{
 char path[MAX_PATH]{};
 explicit Scratch(const Bytes&data){
  check(GetTempFileNameA(".","FDS",0,path)!=0);
  ofstream f(path,ios::binary);
  f.write((const char*)data.data(),data.size());f.close();
  if(!f){DeleteFileA(path);throw runtime_error("Cannot stage scenery in the profile");}
 }
 ~Scratch(){DeleteFileA(path);}
};
static void load(const Map&m,int16_t *heights,bool dump=false){
 ifstream cd(hard?"FLOPPY.ISO":"CD.ISO",ios::binary);
 ifstream tre("LILTRE.TRE",ios::binary);
 auto pak=readAt(cd,m.offset,m.length);
 check(dword(pak,0)==m.length&&dword(pak,80)==0x56454c45&&word(pak,88)==15);
 auto rows=member(pak,1);
 Bytes land(8+360*360*6);memcpy(land.data(),"FDSURF03",8);
 for(int i=0;i<324;i++){
  auto src=member(rows,i);check(dword(src,0)==2400);
  auto raw=unpack(src,4,2400);
  for(int y=0;y<20;y++){
   int start=(i/18*20+y)*360+i%18*20;
   memcpy(land.data()+8+start*6,raw.data()+120*y,120);
   for(int x=0;x<20;x++)heights[start+x]=value<int16_t>(raw,120*y+6*x);
  }
 }
 auto tiles=readAt(tre,6623757,1374199);
 for(int i=0;i<255;i++){
  auto b=member(tiles,i);unsigned w=word(b,0);
  check(w==word(b,2)&&w>=2&&w<=128&&b.size()==4+w*w);
  land.insert(land.end(),b.begin(),b.end());
 }
 auto objects=buildings(pak,cd);
 if(dump){
  string name=m.file;
  ofstream(name+".field",ios::binary).write((char*)heights,259200);
  ofstream(name+".surface",ios::binary).write((char*)land.data(),land.size());
  ofstream(name+".models",ios::binary).write((char*)objects.data(),objects.size());
 }
 Scratch ground(land),houses(objects);
 check(materials(ground.path)&&structures::load(houses.path));
}
static const Map* current(){
 auto *ram=(const char*)retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
 if(!ram||retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM)<0x80000)return nullptr;
 // In the verified flight build DS starts at 6FC10. The path moves between
 // sorties and instant action. Accept a single known, terminated file name.
 const char *p=ram+0x7bcf0;const Map* found=nullptr;
 for(int j=0;j<384;j++)if(p[j]=='.'&&p[j+1]=='\\'){
  for(auto &m:maps)if(!_strnicmp(p+j+2,m.file,strlen(m.file)+1)){
   if(found&&found!=&m)return nullptr;
   found=&m;
  }
 }
 return found;
}
static bool sync(int16_t*h){
 const auto *next=current();
 if(next==active)return loaded;
 active=next;loaded=false;
 if(active)try{load(*active,h);loaded=true;}
 catch(const exception&e){fprintf(stderr,"Map unavailable: %s\n",e.what());}
 fprintf(stderr,"Scenery %s %s\n",active?active->file:"unknown",loaded?"ready":"original video");
 return loaded;
}
}

