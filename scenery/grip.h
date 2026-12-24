// SPDX-License-Identifier: GPL-2.0-or-later
// In-flight speech for the 2026 Steam Controller. See docs/engine/grip-radio.md.
// The radio never changes the game, mixer or Steam Input. Only the worker
// touches HID. Read the pilot's active speech bank before accepting a voice.
#pragma once
#include <atomic>
#include <chrono>
#include <cmath>
#include <thread>
#include <SDL2/SDL_hidapi.h>
namespace grip {
using namespace std;
using scenery::Bytes;
using Clock=chrono::steady_clock;
using Byte=uint8_t;
struct Clip {
 unsigned pilot,slot;
 Bytes voc;
};
struct Bank {
 vector<Clip> lines;
 static unsigned count(const Bytes &b,unsigned limit){
  if(b.size()<8)return 0;
  unsigned table=scenery::dword(b,4)&0xffffff;
  if(table<8||table%4||table>b.size()||table/4-1>limit)return 0;
  return table/4-1;
 }
 void load(filesystem::path path){
  // The private Studio directory has its own SPEECH.PAK, including takes
  // supplied by the pilot. Never fall back to a different bank.
  ifstream f(path,ios::binary);
  Bytes header(8+74*3);
  if(!f.read((char*)header.data(),header.size()))return;
  constexpr size_t row=8+74*2;
  if(string_view((char*)header.data()+row,66).find("\\SPEECH.PAK")==string_view::npos)return;
  unsigned start=scenery::dword(header,row+66),length=scenery::dword(header,row+70);
  if(length>6*1024*1024||length<8||start>16*1024*1024)return;
  Bytes pack(length);
  if(!f.seekg(start)||!f.read((char*)pack.data(),length))return;
  size_t total=0;
  for(unsigned i=0;i<count(pack,32);i++){
   Bytes speaker=scenery::member(pack,i);
   for(unsigned j=0;j<count(speaker,64);j++){
    Bytes v=scenery::member(speaker,j);
    if(v.size()<8||v.size()>80000)continue;
    if(memcmp(v.data(),"Creative",8)){
     unsigned size=scenery::dword(v,0);
     if(size<33||size>65535)continue;
     v=scenery::unpack(v,4,size);
    }
    total+=v.size();
    if(total>20*1024*1024)return;
    if(v.size()<34||v.size()>65535||memcmp(v.data(),"Creative Voice File\x1a",20)||
       v[20]!=26||v[21]||v[26]!=1||v[31]||
       (v[30]!=166&&v[30]!=158&&v[30]!=143)||
       (scenery::dword(v,27)&0xffffff)+31!=v.size()||v.back())continue;
    lines.push_back({i,j,move(v)});
   }
  }
 }
 // One-based handle. Zero means no verified radio sample.
 unsigned match(const Byte* p,unsigned n)const{
  for(unsigned i=0;i<lines.size();i++){
   auto &v=lines[i].voc;
   if(v.size()==n&&!memcmp(p,v.data(),n))return i+1;
  }
  return 0;
 }
};

// Band-limit before resampling. 2nd-order Butterworth high and low passes,
// then windowed sinc interpolation at 8 kHz. No mixer or microphone input.
static vector<int16_t> voice(const Clip &line){
 constexpr double pi=3.141592653589793;
 const Bytes &v=line.voc;
 double rate=1000000./(256-v[30]);
 vector<double> samples(v.size()-33);
 for(size_t i=0;i<samples.size();i++)samples[i]=int(v[i+32])-128;
 auto filter=[&](double hz,bool high){
  double w=2*pi*hz/rate,c=cos(w),a=sin(w)/sqrt(2.);
  double b0=(1+(high?c:-c))/2/(1+a),b1=(high?-2:2)*b0;
  double a1=-2*c/(1+a),a2=(1-a)/(1+a),x1=0,x2=0,y1=0,y2=0;
  for(double &s:samples){
   double y=b0*(s+x2)+b1*x1-a1*y1-a2*y2;
   x2=x1;x1=s;y2=y1;s=y1=y;
  }
 };
 filter(135,true);filter(3450,false);
 vector<double> resampled(size_t(ceil(samples.size()*8000/rate)));
 double peak=0;
 for(unsigned j=0;j<resampled.size();j++){
  double position=j*rate/8000,acc=0,weight=0;
  for(int i=max(0,int(position)-19);i<=min(int(samples.size())-1,int(position)+20);i++){
   double d=i-position,w=pi*d*7760/rate;
   double k=(abs(w)<1e-9?1:sin(w)/w)*(.5+.5*cos(pi*d/20));
   acc+=samples[i]*k;weight+=k;
  }
  double y=weight?acc/weight:0;
  peak=max(peak,abs(y));resampled[j]=y;
 }
 vector<int16_t> out(resampled.size());
 if(peak<.2)return out;
 for(size_t i=0;i<out.size();i++){
  double fade=min({1.,i/40.,(out.size()-1-i)/70.});
  out[i]=int16_t(lround(.65*32767*fade*tanh(2.2*resampled[i]/peak)/tanh(2.2)));
 }
 return out;
}
static Byte ulaw(int sample){
 unsigned a=unsigned(min(32635,abs(sample)))+132,exp=0;
 for(unsigned t=a>>8;t;t>>=1)++exp;
 return Byte((sample<0?127:255)^((exp<<4)|((a>>(exp+3))&15)));
}
// Wire protocol described by Pixel1011's TritonLib. USB is 16-bit little
// endian, puck is 8-bit mu-law. Never write a setting or change lizard mode.
using Packet=array<Byte,64>;
static Packet block(const vector<int16_t>& pcm,size_t at,bool usb){
 Packet data{};
 data[0]=0x88;
 unsigned n=usb?15:31;
 data[1]=usb?30:31;
 for(unsigned i=0;i<n;i++){
  int16_t v=at+i<pcm.size()?pcm[at+i]:0;
  if(usb){
   data[2+2*i]=data[33+2*i]=Byte(v);
   data[3+2*i]=data[34+2*i]=Byte(uint16_t(v)>>8);
  }else data[2+i]=data[33+i]=ulaw(v);
 }
 return data;
}
struct Route {
 string id,path;
 bool usb=false;
};
static bool report(SDL_hid_device *dev,int wait){
 auto deadline=Clock::now()+chrono::milliseconds(wait);
 Byte b[64];
 do{
  int n=SDL_hid_read_timeout(dev,b,sizeof b,wait?5:0);
  if(n<=0){if(!wait||n<0)break;continue;}
  if(n>=12&&(b[0]==0x42||b[0]==0x47))return true;
 }while(Clock::now()<deadline);
 return false;
}
using Handle=unique_ptr<SDL_hid_device,decltype(&SDL_hid_close)>;
static Route findLive(){
 Route found;
 auto *raw=SDL_hid_enumerate(0x28de,0);
 unique_ptr<SDL_hid_device_info,decltype(&SDL_hid_free_enumeration)> list(raw,SDL_hid_free_enumeration);
 for(auto p=raw;p;p=p->next){
  if(p->usage_page!=0xff00||!p->path||!(p->product_id==0x1302||p->product_id==0x1304||p->product_id==0x1305))continue;
  Handle dev(SDL_hid_open_path(p->path,0),SDL_hid_close);
  if(!dev||!report(dev.get(),105))continue;
  if(found.path==p->path)continue;
  if(!found.path.empty())return {}; // Two live controllers, no safe default.
  found.path=p->path;found.usb=p->product_id==0x1302;
  uint64_t key=14695981039346656037ull;
  for(unsigned char c:found.path)key=(key^c)*1099511628211ull;
  found.id=to_string(key);
 }
 return found;
}
static int probe(){
 SDL_SetMainReady();
 if(SDL_hid_init()!=0)return 1;
 try{auto d=findLive();if(!d.id.empty())printf("%s\n",d.id.c_str());}catch(...){}
 SDL_hid_exit();
 return 0;
}

// The flight thread reads one DOS voice descriptor after retro_run. Latch its
// edge, including when a call is suppressed. No replay after pause/refocus.
struct Monitor {
 unsigned descriptor=0,prior=0,previousTick=0,still=0;
 bool muted=false;
 static unsigned word(const Byte* p){return p[0]+256u*p[1];}
 static unsigned sample(const Byte* m,unsigned loc){
  if(m[loc-3]!=3||word(m+loc)!=4||word(m+loc+4)!=0x102)return 0;
  unsigned p=word(m+loc+2)*16+4,n=word(m+loc+6);
  return p>=0x80000&&p+n<=0xa0000&&n>33&&!memcmp(m+p,"Creative Voice File",19)?p:0;
 }
 unsigned poll(const Bank &bank,const Byte* mem,size_t bytes,bool audible,unsigned frame,bool verify){
  constexpr unsigned ds=0x6fc10;
  countermeasures::Stores player;
  if(bytes<0xa0000||!player.read(mem,bytes)){
   prior=descriptor=still=previousTick=0;muted=false;return 0;
  }
  unsigned tick=word(mem+ds+0x323d);
  still=tick==previousTick?min(still+1,1000u):0;
  previousTick=tick;
  // This counter stops in the pause menu. Allow the normal gap between
  // simulation updates. Do not play a pending call after resuming.
  muted=!audible||still>=9;
  unsigned p=descriptor?sample(mem,descriptor):0;
  if(!p){
   // The SB driver allocates the descriptor in near memory. Its address
   // may move between campaign, practice and Studio. Scan only on events
   // or every other frame. Old VOC data remains in the sound heap.
   if(!prior&&(frame&1))return 0;
   for(unsigned k=ds+0x10;k<ds+65526;k+=2)if(mem[k-3]==3&&mem[k]==4){
    unsigned found=sample(mem,k);
    if(found&&bank.match(mem+found,word(mem+k+6))){p=found;descriptor=k;break;}
   }
  }
  if(!p){prior=0;return 0;}
  if(prior==p){if(muted)current=0;return current;}
  prior=p;
  current=bank.match(mem+p,word(mem+descriptor+6));
  if(muted)current=0;
  if(current&&verify){
   const auto &line=bank.lines[current-1];
   printf("Radio start %u speaker=%u slot=%u bytes=%zu\n",frame,line.pilot,line.slot,line.voc.size());
  }
  return current;
 }
 unsigned current=0;
};

// PCM mode is temporary. Disable it even on a cancelled or interrupted call.
// All USB writes and the pacing loop are off the DOSBox thread.
struct Device {
 Handle hid{nullptr,SDL_hid_close};
 bool usb=false;
 bool live(){
  if(!hid)return false;
  Byte buf[64];
  // Discard old reports before checking the next heartbeat.
  for(int i=0;i<128;i++)if(SDL_hid_read_timeout(hid.get(),buf,sizeof buf,0)<=0)break;
  return report(hid.get(),70);
 }
 bool write(const Byte *p,int n){
  return SDL_hid_write(hid.get(),p,n)>=n;
 }
 bool mode(bool on){
  bool good=true;
  for(Byte side:{2,5}){
   Byte cfg[]={0x86,Byte(on?2:1),side,Byte(on&&!usb?8:0)};
   if(!write(cfg,4))good=false;
  }
  return good;
 }
};
template<typename Target,typename Active>
static bool transmit(Target &target,const vector<int16_t> &samples,Active active){
 if(!target.live())return false;
 if(!active()||samples.empty())return true;
 struct Guard {Target &device;~Guard(){device.mode(false);}} guard{target};
 if(!target.mode(false))return false;
 this_thread::sleep_for(chrono::milliseconds(10));
 if(!active())return true;
 if(!target.mode(true))return false;
 const unsigned step=target.usb?15:31;
 auto start=Clock::now();
 for(size_t pos=0;pos<samples.size()&&active();pos+=step){
  if(pos&&pos%(step*12)==0&&!target.live())return false;
  if(!active())break;
  auto due=start+chrono::microseconds(pos*125);
  auto now=Clock::now();
  if(now-due>chrono::milliseconds(50))break; // never flush a backlog
  if(now>due+chrono::milliseconds(6)){
   pos=min<size_t>(samples.size()-1,chrono::duration_cast<chrono::microseconds>(now-start).count()/125);
  }else if(due>now)this_thread::sleep_until(due);
  auto data=block(samples,pos,target.usb);
  if(!target.write(data.data(),64))return false;
 }
 return true;
}
struct Radio {
 Bank bank;
 Monitor monitor;
 thread worker;
 atomic<bool> ready{false},quit{false};
 atomic<unsigned> command{0};
 unsigned last=0;
 bool check=false;
 void start(bool verify,bool sortie,const string& id){
  auto dir=filesystem::current_path();
  if(dir.filename()=="Observer")dir=dir.parent_path();
  auto path=(sortie?dir/"DRILL12":dir)/"LILTRE.TRE";
  check=verify;
  if(check){
   bank.load(path);
   printf("Radio bank %zu entries\n",bank.lines.size());
   ready=!bank.lines.empty();
   return;
  }
  worker=thread([this,id,path](){
   try{
    bank.load(path);
    if(bank.lines.empty()||quit)return;
    Route route=findLive();
    if(id.empty()||route.id!=id)return;
    Device target;
    target.usb=route.usb;
    target.hid.reset(SDL_hid_open_path(route.path.c_str(),0));
    if(!target.live())return;
    ready=true;
    unsigned consumed=0;
    auto heartbeat=Clock::now();
    while(!quit){
     auto value=command.load();
     unsigned index=value&0xffff;
     if(!index||value==consumed){
      if(Clock::now()>=heartbeat){
       if(!target.live())break;
       heartbeat=Clock::now()+chrono::milliseconds(120);
      }
      this_thread::sleep_for(chrono::milliseconds(3));
      continue;
     }
     consumed=value;
     auto data=voice(bank.lines[index-1]);
     if(!transmit(target,data,[&]{return !quit&&command.load()==value;}))break;
    }
   }catch(...){/* A lost device or unreadable bank must never end a flight. */}
   ready=false;
  });
 }
 void frame(const Byte *mem,size_t bytes,bool audible,unsigned now){
  if(!ready)return;
  unsigned index=monitor.poll(bank,mem,bytes,audible,now,check);
  if(index==last)return;
  if(check&&last)printf("Radio stop %u\n",now);
  last=index;
  command=((command.load()+0x10000u)&0xffff0000u)|index;
 }
 void close(){
  quit=true;
  if(worker.joinable())worker.join();
 }
 ~Radio(){close();}
};
}
