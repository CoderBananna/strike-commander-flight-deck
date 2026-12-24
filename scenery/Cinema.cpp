// Flight Deck Cinema. GPL-2.0-or-later, using the same core as Air.
// Launched only in a fresh, disposable directory populated by Studio.
// No host video device, audio device, controllers or pilot files.
#define NOMINMAX
#include "libretro.h"
#include "roland.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <fstream>
#include <filesystem>
#include <vector>
#include <map>
#include <algorithm>
#include <string>
#include <fcntl.h>
#include <io.h>
namespace fs=std::filesystem;
static std::string cwd,romdir;
static const char *module=nullptr;
static std::map<std::string,std::string> opts;
static bool stop=false;
static void note(enum retro_log_level,const char*,...){}
static bool RETRO_CALLCONV env(unsigned cmd,void *p){
 switch(cmd){
 case RETRO_ENVIRONMENT_GET_LOG_INTERFACE:((retro_log_callback*)p)->log=note;return true;
 case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:*(const char**)p=module?romdir.c_str():cwd.c_str();return true;
 case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
 case RETRO_ENVIRONMENT_GET_CORE_ASSETS_DIRECTORY:*(const char**)p=cwd.c_str();return true;
 case RETRO_ENVIRONMENT_SET_KEYBOARD_CALLBACK:return true;
 case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:return *(retro_pixel_format*)p==RETRO_PIXEL_FORMAT_XRGB8888;
 case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:*(unsigned*)p=0;return true;
 case RETRO_ENVIRONMENT_SET_VARIABLES:{
  for(auto q=(retro_variable*)p;q->key;q++){
   std::string v(q->value);auto i=v.find("; ");if(i==std::string::npos)continue;
   v=v.substr(i+2);opts[q->key]=v.substr(0,v.find('|'));
  }return true;}
 case RETRO_ENVIRONMENT_GET_VARIABLE:{
  auto q=(retro_variable*)p;auto a=opts.find(q->key);if(a==opts.end())return false;
  q->value=a->second.c_str();
  if(module){
   if(!std::strcmp(q->key,"dosbox_core_mididevice"))q->value="mt32";
   if(!std::strcmp(q->key,"dosbox_core_mt32.type"))q->value=module;
   if(!std::strcmp(q->key,"dosbox_core_mt32.thread"))q->value="false";
   if(!std::strcmp(q->key,"dosbox_core_mt32.partials"))q->value=roland::partials();
  }
  return true;}
 case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:*(bool*)p=false;return true;
 case RETRO_ENVIRONMENT_GET_CAN_DUPE:*(bool*)p=true;return true;
 case RETRO_ENVIRONMENT_SET_GEOMETRY:
 case RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO:
 case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
 case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:
 case RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME:return true;
 case RETRO_ENVIRONMENT_SHUTDOWN:stop=true;return true;
 default:return false;
 }
}
// A frame's timestamp is its position in the captured stereo mix. Store
// only changed spans. Palette fades count as changes even on a still shot.
static std::vector<int16_t> mix;
static std::vector<uint32_t> frames;
static uint32_t prev[64000],image[64000],pictures;
static bool seen;
static size_t audio(const int16_t* samples,size_t n){
 if(n>65536){stop=true;return 0;}
 mix.insert(mix.end(),samples,samples+2*n);return n;
}
static void sample(int16_t l,int16_t r){mix.push_back(l);mix.push_back(r);}
static int16_t state(unsigned,unsigned,unsigned,unsigned){return 0;}
static void video(const void* data,unsigned w,unsigned h,size_t pitch){
 if(!data||w!=320||h!=200||pitch<1280)return;
 for(unsigned y=0;y<200;y++){
  auto row=(const uint32_t*)((const char*)data+y*pitch);
  for(unsigned x=0;x<320;x++)image[320*y+x]=row[x]|0xff000000u;
 }
 if(!seen){
  std::fill_n(prev,64000,0xff000000u);
  if(!memcmp(image,prev,sizeof image))return;
  seen=true;
 }
 if(!memcmp(image,prev,sizeof image))return;
 size_t at=frames.size();
 frames.push_back(mix.size()/2);frames.push_back(0);pictures++;
 // A checkpoint every 100 changes bounds the cost of seeking backwards.
 if(pictures%100==1){
  frames.push_back(64000u<<16);
  frames.insert(frames.end(),image,image+64000);
 }else for(unsigned i=0;i<64000;){
  if(image[i]==prev[i]){i++;continue;}
  unsigned first=i++,last=i;
  while(i<64000&&i-last<2){if(image[i]!=prev[i])last=i+1;i++;}
  frames.push_back(first|((last-first)<<16));
  frames.insert(frames.end(),image+first,image+last);
 }
 frames[at+1]=frames.size()-at-2;
 memcpy(prev,image,sizeof image);
}

static std::string readFile(const char *path){
 std::ifstream f(path,std::ios::binary);
 return std::string(std::istreambuf_iterator<char>(f),{});
}
static bool writeFile(const char *path,const std::string &data){
 std::ofstream f(path,std::ios::binary);f.write(data.data(),data.size());f.close();return f.good();
}
static bool prepare(unsigned id){
 // Borland overlay thunks in the two verified CD executables. The second
 // entry in the original set is a helper, not a stand-alone film.
 const unsigned ids[]={1,0,2,3,5,12,14,15,16,17,20,33,34,36};
 bool tac=id>100;
 unsigned slot=tac?id-99:std::find(ids,ids+14,id)-ids;
 if(!id||slot>=(tac?5u:14u))return false;
 const char *path=tac?"TOPTTST1.EXE":"OPTTEST.EXE";
 auto shell=readFile("SCCD.EXE"),game=readFile(path);
 if(shell.size()!=9232||game.size()!=(tac?837248:875408)||
    shell.compare(0x9c8,6,"\xc7\x06\x3b\x01\x4f\x01",6))return false;
 // Bypass just the main menu, retaining JEMM and the CD's -v -r startup.
 shell[0x9c8]=char(0xe9);shell[0x9c9]=tac?0x3c:0x52;shell[0x9ca]=0;
 const auto loc=game.find("mid1voc");
 if(loc!=(tac?0x5043e:0x54314))return false;
 uint16_t done=loc-(tac?0x4dfe0:0x51e50);
 uint16_t base=tac?0x47cc:0x4b5c,seg=base+3*slot;
 for(int i=0;i<2;i++){
  unsigned a=tac?(i?0xc369:0xc1d9):(i?0xc211:0xc0ca);
  if(memcmp(game.data()+a,"\x9a\x25\x00",3)||memcmp(game.data()+a+3,&base,2))return false;
  game[a+1]=slot?0x20:0x25;memcpy(&game[a+3],&seg,2);
  // Signal the host at the actual return. Never enter a campaign, credits
  // or a save prompt. This string is dead at this point in this one-shot VM.
  memcpy(&game[a+5],"\x66\xc7\x06\0\0FDQ7\xeb\xfe",11);
  memcpy(&game[a+8],&done,2);
 }
 std::string cfg=tac?"=liltre.tre\r\n=tobigtre.tre\r\n=tovoclst.tre":"=liltre.tre\r\n=bigtre.tre\r\n=voclist.tre";
 cfg+=module?"\r\n\r\n-mr":"\r\n\r\n-ma";cfg+="\r\n-ds25\r\n";
 return writeFile("SCCD.EXE",shell)&&writeFile(path,game)&&writeFile(tac?"SCTO1.CFG":"SC.CFG",cfg)
 &&writeFile("FDVIEW.conf","[dosbox]\nmemsize=16\nmachine=svga_s3\n[cpu]\ncore=auto\ncycles=fixed 26500\n[sblaster]\nirq=5\n[midi]\nmpu401=intelligent\n[joystick]\njoysticktype=none\n[autoexec]\n@echo off\nmount c .\nimgmount d CD.ISO -t iso -fs iso\nc:\nsccd.exe\nexit\n");
}
// For optional FFmpeg export, resample the same captured changes at 35 Hz.
// The original audio sample count sets the duration. No second simulation.
static int stream(){
 std::ifstream f("film.fd",std::ios::binary);
 uint32_t h[4];if(!f.read((char*)h,16)||h[0]!=0x38434446||h[1]%4||h[1]>160000000||h[2]!=44100||h[3]>44100*300)return 3;
 frames.resize(h[1]/4);
 if(!f.read((char*)frames.data(),h[1]))return 4;
 _setmode(_fileno(stdout),_O_BINARY);
 size_t i=0;
 for(unsigned t=0;t<h[3];t+=1260){
  while(i+2<=frames.size()&&frames[i]<=t){
   size_t end=i+2+frames[i+1];i+=2;if(end>frames.size())return 5;
   while(i<end){
    auto v=frames[i++],x=v&65535,n=v>>16;
    if(x+n>64000||i+n>end)return 6;
    if(!n)return 6;memcpy(image+x,&frames[i],4*n);i+=n;
   }
  }
  if(fwrite(image,4,64000,stdout)!=64000)return 7;
 }
 return 0;
}
int main(int argc,char**argv){
 if(const wchar_t* dir=_wgetenv(L"FD_CINEMA_DIR"))fs::current_path(fs::path(dir));
 if(argc==2&&!strcmp(argv[1],"--frames"))return stream();
 if(argc!=3||!fs::is_regular_file("film.job")||fs::exists("film.fd"))return 1;
 cwd=fs::current_path().u8string();romdir=cwd+"\\Roland";
 if(!strcmp(argv[2],"mt32")||!strcmp(argv[2],"cm32l"))module=argv[2];
 else if(strcmp(argv[2],"adlib"))return 2;
 if(!prepare(atoi(argv[1])))return 8;
 _putenv_s("SDL_VIDEODRIVER","dummy");_putenv_s("SDL_AUDIODRIVER","dummy");
 retro_set_environment(env);retro_set_video_refresh(video);retro_set_audio_sample(sample);
 retro_set_audio_sample_batch(audio);retro_set_input_poll([](){});retro_set_input_state(state);
 retro_init();
 std::string cfg=cwd+"\\FDVIEW.conf";
 retro_game_info game={cfg.c_str(),nullptr,0,nullptr};
 if(!retro_load_game(&game))return 9;
 auto mem=(const char*)retro_get_memory_data(2);
 if(!mem||retro_get_memory_size(2)<0xa0000)return 10;
 const char *marker=nullptr;
 bool done=false;
 for(unsigned i=0;!stop&&i<21000&&frames.size()<39000000&&mix.size()<26460000;i++){
  retro_run();
  if(!marker&&i%10==0){
   auto s="midgames\0mid1voc";
   auto it=std::search(mem,mem+0xa0000,s,s+16);
   if(it!=mem+0xa0000)marker=it+9;
  }
  if(marker&&!memcmp(marker,"FDQ7",4)){done=true;break;}
 }
 retro_unload_game();retro_deinit();
 if(!done||pictures<2||mix.size()<88200)return 11;
 // The Roland driver uploads its patches before the first picture. Cut only
 // the common quiet lead, preserving the offset between picture and sound.
 unsigned first=0;
 while(first<frames.front()&&first*2+1<mix.size()&&
       std::abs(int(mix[2*first]))<32&&std::abs(int(mix[2*first+1]))<32)first++;
 unsigned skip=first>4410?first-4410:0;
 for(size_t i=0;i<frames.size();i+=frames[i+1]+2)frames[i]-=skip;
 mix.erase(mix.begin(),mix.begin()+2*skip);
 if(mix.size()<88200)return 11;
 uint32_t h[]={0x38434446u,uint32_t(frames.size()*4),44100u,uint32_t(mix.size()/2)};
 std::ofstream f("film.fd",std::ios::binary);
 f.write((char*)h,sizeof h);f.write((char*)frames.data(),frames.size()*4);
 f.write((char*)mix.data(),mix.size()*2);f.close();
 fprintf(stderr,"Frames %u. Duration %.3f. Video %u bytes.\n",pictures,h[3]/44100.,h[1]);
 return f.good()?0:12;
}
