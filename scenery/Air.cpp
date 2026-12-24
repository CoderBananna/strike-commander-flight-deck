// Flight Deck enhanced scenery, Windows x64. GPL-2.0-or-later.
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#define SDL_MAIN_HANDLED
#include <SDL2/SDL.h>
#include "libretro.h"
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <array>
#include <cstdarg>
#include <map>
#include <set>
#include <algorithm>
#include <fstream>
#include <filesystem>
#include <cstdint>
extern "C" void retro_sc_set(unsigned);
extern "C" void retro_sc_read(unsigned long long *);
// One completed camera and one matching scene per presentation. Keep
// that pair until the game submits another view, including camera changes.
extern "C" unsigned retro_stages(unsigned*);
extern "C" const void* retro_scene(unsigned);
extern "C" int render(const void*,const int16_t*,uint32_t*,unsigned*);
#include "steering.h"
#include "ports.h"
#undef far
#undef near
#include "inspection.h"
#include "roland.h"
#include "countermeasures.h"
#include "structures.inc"
extern "C" int materials(const char*);
extern "C" void terrain_counts(uint64_t*);
#include "maps.inc"
#include "grip.h"
// Opt-in portable feedback. The native helper creates a private, temporary
// 16-byte mapping. Publish only a sequence number and a known event ID.
// Wine and the Linux launcher share the same backing pages. No pipe waits,
// disk flushes or HID calls on the simulation thread.
struct PadCues {
 volatile LONG *words=nullptr;
 unsigned serial=0;
 void attach(){
  wchar_t path[4096];
  DWORD n=GetEnvironmentVariableW(L"FD_DECK_TAPS",path,4096);
  if(!n||n>=4096)return;
  HANDLE file=CreateFileW(path,GENERIC_READ|GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_WRITE,
                          nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
  if(file==INVALID_HANDLE_VALUE)return;
  LARGE_INTEGER size;
  HANDLE mapping=GetFileSizeEx(file,&size)&&size.QuadPart==16?
    CreateFileMappingW(file,nullptr,PAGE_READWRITE,0,16,nullptr):nullptr;
  CloseHandle(file);
  if(!mapping)return;
  auto view=static_cast<LONG*>(MapViewOfFile(mapping,FILE_MAP_WRITE,0,0,16));
  CloseHandle(mapping);
  if(view && std::memcmp(view,"FDP1",4)==0)words=view;
  else if(view)UnmapViewOfFile(view);
 }
 void cue(unsigned event){
  if(words)InterlockedExchange(words+1,LONG((++serial<<8)|event));
 }
 ~PadCues(){if(words)UnmapViewOfFile(const_cast<LONG*>(words));}
};
static bool test=false,assist=true,deck=false;
static int setting(const char*key,int fallback){
 const char *val=getenv(key);if(!val||!*val)return fallback;
 int n=atoi(val);return std::clamp(n,-65536,65536);
}
static int centerX,centerY,deadUp,deadDown,edgeUp,edgeDown,deadLeft,deadRight;
static bool enhanced=true,usingStick=false,focus=true,dirty=false;
static SDL_GameController *controller=nullptr;
static int16_t axes[2]={};static FlightStick steering{};
static void getstick(int frame){
 if(!usingStick)return;
 int x=0,y=0;
 if(test){
  if(frame>=1700 && frame<1740)x=27000;
  if(frame>=1810 && frame<1850)x=-27000;
  if(frame>=1970 && frame<2000)y=26000;
  if(frame>=2090 && frame<2120)y=-26000;
 }else if(fd_active){
  JOYINFOEX j{}; JOYCAPSA caps{};
  j.dwSize=sizeof(j);j.dwFlags=JOY_RETURNALL;
  if(focus && !joyGetPosEx(fd_port.port,&j) && !joyGetDevCapsA(fd_port.port,&caps,sizeof(caps)) && fd_match(&fd_port,&caps)){
   x=(int)(((double)j.dwXpos-caps.wXmin)*65536/(caps.wXmax-caps.wXmin+1))-32768-fd_port.dx;
   y=(int)(((double)j.dwYpos-caps.wYmin)*65536/(caps.wYmax-caps.wYmin+1))-32768-fd_port.dy;
   fd_buttons(&j);
  }else{fd_buttons(nullptr);x=centerX;y=centerY;steering={};}
 }else if(controller && focus && SDL_GameControllerGetAttached(controller)){
  x=SDL_GameControllerGetAxis(controller,SDL_CONTROLLER_AXIS_LEFTX);
  y=SDL_GameControllerGetAxis(controller,SDL_CONTROLLER_AXIS_LEFTY);
 }
 if(assist){
 x-=centerX;y-=centerY;
 fd_steer(&steering,test?(unsigned)frame*14:SDL_GetTicks(),&x,&y);
 if(x>-deadLeft && x<deadRight)x=0;
 y=fd_pitch(y,y<0?deadUp:deadDown,y<0?edgeUp:edgeDown);
 x+=centerX;y+=centerY;
 }
 axes[0]=(int16_t)std::clamp(x,-32768,32767);
 axes[1]=(int16_t)std::clamp(y,-32768,32767);
}
static int16_t heights[360*360];
static uint32_t picture[1280*800];
static unsigned newest=0,displayed=0,refused=0,missing=0,used=0,external=0,other=0,changes=0,falls=0,presented=0;
static unsigned holds=0,nativeDiff=0;static uint32_t nativeCopy[64000];
static unsigned stamp=0,mode=0,hold=0,deadline=18,peak=0,first=0;
static int oldCentre=-1;static bool live=false;
static FILE *journal=nullptr;
static unsigned long long total[24]={};
static void updateView(unsigned frame,int width,int height,bool measuring,const uint32_t *video){
 unsigned now=retro_stages(nullptr);
 if(now-newest>4){missing+=now-newest-4;newest=now-4;}
 while(newest<now){
  const auto *s=(const unsigned char*)retro_scene(++newest);
  if(!s){++missing;continue;}
  const unsigned *info=(const unsigned*)(s+129096);
  int cy=((const short*)s)[1];
  if(info[0]!=newest || info[6]>2048 || info[5]>3 || info[9]){refused++;live=false;continue;}
  if(!scenery::sync(heights)){live=false;++refused;continue;}
  unsigned a[24]={};
  auto t=SDL_GetPerformanceCounter();
  int ok=render(s,heights,picture,a);
  if(ok>=0)structures::pass(s,heights,picture);
  auto cost=(SDL_GetPerformanceCounter()-t)*1000000/SDL_GetPerformanceFrequency();
  for(unsigned k=0;k<24;k++)total[k]+=a[k];
  if(ok<0){refused++;live=false;continue;}
  unsigned delta=stamp?frame-stamp:0;
  if(delta>peak)peak=delta;
  if(stamp && (oldCentre!=cy||info[5]!=mode))++changes;
  mode=info[5];oldCentre=cy;
  if(mode==2)++external;
  if(mode==3)++other;
  if(measuring && journal){
   auto mat=(const int*)(s+24);
   std::fprintf(journal,"%u,%u,%u,%u,%u,%d,%d,%d,%d,%u,%u,%u,%u,%u,%u,%llu,%d,%d\n",
   frame,newest,info[1],info[4],mode,cy,mat[3],mat[4],mat[5],delta,a[11],a[13],a[14],a[15],a[16],(unsigned long long)cost,axes[0],axes[1]);
   if(std::filesystem::exists("capture.txt")){
    if(std::filesystem::exists(std::to_string(frame)+".grab")){
     auto stem=std::string("frame-")+std::to_string(frame);
     std::ofstream out(stem+".raw",std::ios::binary);out.write((const char*)picture,sizeof picture);
     std::ofstream src(stem+".src",std::ios::binary);src.write((const char*)s,483448);
    }
   }
  }
  if(!first)first=frame;
  deadline=std::clamp(delta*3u,18u,32u);
  stamp=frame;live=true;used++;dirty=true;
 }
 // Keep a complete surface through unchanged video refreshes while a camera overlay loads.
 // Native menus, mode changes, or a long absence of flight frames cancel the hold.
 const unsigned age=frame-stamp;
 if(live && width==320 && height==200){
  if(age==0 || age==10){std::memcpy(nativeCopy,video,64000*4);nativeDiff=0;}
  if(age>deadline){
   nativeDiff=0;
   for(int i=0;i<64000;++i)nativeDiff+=(nativeCopy[i]!=video[i]);
   if(measuring)std::printf("Delay %u age %u changed %u\n",frame,age,nativeDiff);
   if(nativeDiff<=64 && age<=70)++holds;
  }
 }
 if(live && ((age>deadline&&(age>70||nativeDiff>64))||width!=320||height!=200)){
  live=false;dirty=true;++falls;
 }
}

static std::map<std::string,std::string> opts;
static std::set<unsigned> held;
static retro_keyboard_event_t key;
static std::string cwd,romdir;
static const char *module=nullptr;
static unsigned long long stereoSamples=0,clippedSamples=0;
static bool displayError=false;
static bool stop=false, captured=false;
static int mouse[8], w=0, h=0, fw=0, fh=0;
static std::vector<uint32_t> pixels;
static SDL_AudioDeviceID sound=0;
static unsigned batches=0;
static void RETRO_CALLCONV note(enum retro_log_level level, const char* fmt, ...){
 if(level<RETRO_LOG_WARN)return;
 va_list a;va_start(a,fmt);std::vfprintf(stderr,fmt,a);va_end(a);
}
static bool RETRO_CALLCONV env(unsigned cmd,void *p){
 switch(cmd){
 case RETRO_ENVIRONMENT_GET_LOG_INTERFACE:((retro_log_callback*)p)->log=note;return true;
 case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:*(const char**)p=module?romdir.c_str():cwd.c_str();return true;
 case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
 case RETRO_ENVIRONMENT_GET_CORE_ASSETS_DIRECTORY:*(const char**)p=cwd.c_str();return true;
 case RETRO_ENVIRONMENT_SET_KEYBOARD_CALLBACK:key=((retro_keyboard_callback*)p)->callback;return true;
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
  if(usingStick && !std::strcmp(q->key,"dosbox_core_joystick_force_2axis"))q->value="true";
  if(usingStick && !std::strcmp(q->key,"dosbox_core_timed"))q->value="false";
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
static void RETRO_CALLCONV video(const void* data,unsigned x,unsigned y,size_t stride){
 if(!data||x>2048||y>2048||!x||!y||stride<x*4)return;
 fw=x;fh=y;pixels.resize(x*y);
 for(unsigned i=0;i<y;i++)std::memcpy(&pixels[i*x],(const char*)data+i*stride,x*4);
}
static size_t RETRO_CALLCONV audio(const int16_t* data,size_t n){
 if(n)++batches;
 if(test && module)for(size_t j=0;j<n;j++){
  stereoSamples+=data[j*2]!=data[j*2+1];
  for(unsigned k=0;k<2;k++)clippedSamples+=data[j*2+k]==32767 || data[j*2+k]==-32768;
 }
 if(sound && SDL_GetQueuedAudioSize(sound)<24000)SDL_QueueAudio(sound,data,Uint32(4*n));
 return n;
}
static void RETRO_CALLCONV sample(int16_t a,int16_t b){int16_t v[2]={a,b};audio(v,1);}
static void RETRO_CALLCONV poll(){}
static int16_t RETRO_CALLCONV state(unsigned port,unsigned device,unsigned idx,unsigned id){
 if(usingStick && port==0 && device==RETRO_DEVICE_ANALOG && idx==0 && id<2)return axes[id];
 if(port==0 && device==RETRO_DEVICE_MOUSE && id<8)return (int16_t)mouse[id];
 return device==RETRO_DEVICE_KEYBOARD&&held.count(id);
}
static unsigned translate(SDL_Keycode k){
 if(k>0 && k<128)return (unsigned)k;
 if(k>=SDLK_F1&&k<=SDLK_F12)return RETROK_F1+k-SDLK_F1;
 if(k>=SDLK_KP_1&&k<=SDLK_KP_9)return RETROK_KP1+k-SDLK_KP_1;
 switch(k){
#define KEY(a) case SDLK_##a:return RETROK_##a
 KEY(UP);KEY(DOWN);KEY(LEFT);KEY(RIGHT);KEY(INSERT);KEY(HOME);KEY(END);KEY(PAGEUP);KEY(PAGEDOWN);
 KEY(LALT);KEY(RALT);KEY(LCTRL);KEY(RCTRL);KEY(LSHIFT);KEY(RSHIFT);KEY(PAUSE);KEY(CAPSLOCK);
 KEY(KP_DIVIDE);KEY(KP_ENTER);KEY(KP_MINUS);KEY(KP_PLUS);KEY(KP_MULTIPLY);KEY(KP_PERIOD);
#undef KEY
 case SDLK_KP_0:return RETROK_KP0;
 default:return 0;
 }
}
static void release(){
 for(auto k:held)key(false,k,0,0);
 held.clear();std::fill_n(mouse,8,0);
 if(captured)SDL_SetRelativeMouseMode(SDL_FALSE);
 captured=false;
}
static void toggleGraphics(){enhanced=!enhanced;dirty=true;}
static void events(){
 mouse[0]=mouse[1]=0;SDL_Event e;
 while(SDL_PollEvent(&e)){
  switch(e.type){
  case SDL_QUIT:stop=true;break;
  case SDL_WINDOWEVENT:
   if(e.window.event==SDL_WINDOWEVENT_FOCUS_LOST){focus=false;release();steering={};}
   if(e.window.event==SDL_WINDOWEVENT_FOCUS_GAINED)focus=true;
   if(e.window.event==SDL_WINDOWEVENT_CLOSE)stop=true;
   break;
  case SDL_KEYDOWN:case SDL_KEYUP:{
   auto sym=e.key.keysym.sym;
   if(e.key.repeat)break;
   bool down=e.type==SDL_KEYDOWN;
   if(sym==SDLK_RETURN && (e.key.keysym.mod&KMOD_ALT)){
    auto win=SDL_GetWindowFromID(e.key.windowID);
    if(down&&win){SDL_SetWindowFullscreen(win,(SDL_GetWindowFlags(win)&SDL_WINDOW_FULLSCREEN)?0:SDL_WINDOW_FULLSCREEN_DESKTOP);dirty=true;}
    break;
   }
   if(sym==SDLK_F12 && (e.key.keysym.mod&KMOD_CTRL)){if(down)toggleGraphics();break;}
   if(sym==SDLK_F10 && (e.key.keysym.mod&KMOD_CTRL)){release();break;}
   if(sym==SDLK_F4 && (e.key.keysym.mod&KMOD_ALT)){stop=true;break;}
   unsigned k=translate(sym);if(!k)break;
   if(down)held.insert(k);else if(!held.erase(k))break;
   key(down,k,0,0);break;}
  case SDL_MOUSEMOTION:
   if(captured){mouse[0]+=e.motion.xrel;mouse[1]+=e.motion.yrel;}break;
  case SDL_MOUSEBUTTONDOWN:case SDL_MOUSEBUTTONUP:
   if(!captured){
    if(e.type==SDL_MOUSEBUTTONDOWN)captured=SDL_SetRelativeMouseMode(SDL_TRUE)==0;
    break;
   }
   if(e.button.button==SDL_BUTTON_LEFT)mouse[2]=e.type==SDL_MOUSEBUTTONDOWN;
   if(e.button.button==SDL_BUTTON_RIGHT)mouse[3]=e.type==SDL_MOUSEBUTTONDOWN;
   break;
  }
 }
}
static int error(const char* why){std::fprintf(stderr,"%s   %s\n",why,SDL_GetError());if(!test)SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR,"Flight Deck",why,nullptr);SDL_Quit();return 1;}
// Use the desktop display mode, preserving the 4:3 logical viewport. The
// hidden replay path must never switch displays or steal keyboard focus.
static SDL_Window *openDisplay(){
 auto create=[](Uint32 flags){
  return SDL_CreateWindow("Flight Deck  |  Experimental scenery",SDL_WINDOWPOS_CENTERED,SDL_WINDOWPOS_CENTERED,
                          1120,840,SDL_WINDOW_RESIZABLE|flags);
 };
 if(test)return create(SDL_WINDOW_HIDDEN);
 SDL_Window *win=create(SDL_WINDOW_FULLSCREEN_DESKTOP);
 if(!win)win=create(0);
 return win;
}
int main(int argc,char**argv){
 if(argc==2&&std::string(argv[1])=="--probe-radio")return grip::probe();
 test=argc>=2 && std::string(argv[1])=="--verify";
 if(test){SDL_setenv("SDL_VIDEODRIVER","dummy",1);SDL_setenv("SDL_AUDIODRIVER","dummy",1);}
 const auto flag=[&](const char*arg){for(int i=1;i<argc;i++)if(std::string(argv[i])==arg)return true;return false;};
 const bool hud=flag("--cm-hud"),vibrate=flag("--cm-rumble");
 const bool weapons=flag("--weapon-rumble"),impacts=flag("--damage-rumble");
 const unsigned motionMask=(flag("--burner-rumble")?1u:0u)|(flag("--landing-rumble")?6u:0u)|
    (flag("--gear-rumble")?24u:0u);
 countermeasures::FlightEvents motion;
 countermeasures::Impact impact;
 countermeasures::Feedback feedback;
 countermeasures::Ordnance ordnance;
 deck=flag("--deck");
 PadCues pads;
 if(deck&&!test)pads.attach();
 const bool strong=deck&&!flag("--standard-rumble");
 usingStick=flag("--stick");assist=!flag("--raw");
 if(deck){
  for(int i=1;i+1<argc;i++)if(std::string(argv[i])=="--profile"){
   std::error_code ec;
   std::filesystem::current_path(std::filesystem::u8path(argv[i+1]),ec);
   if(ec)return error("Cannot open the portable profile.");
  }
 }
 scenery::preview=flag("--buildings");
 scenery::hard=flag("--floppy");
 if(flag("--check-maps")){
  for(auto &m:scenery::maps)try{scenery::load(m,heights,true);std::printf("OK %s\n",m.file);}
  catch(...){return error(m.file);}
  return 0;
 }
 centerX=setting("SC_CENTER_X",0);centerY=setting("SC_CENTER_Y",0);
 deadUp=setting("SC_PITCH_ZONE_UP",4096);deadDown=setting("SC_PITCH_ZONE_DOWN",4096);
 deadLeft=setting("SC_ROLL_ZONE_LEFT",4096);deadRight=setting("SC_ROLL_ZONE_RIGHT",4096);
 edgeUp=setting("SC_PITCH_EDGE_UP",32768);edgeDown=setting("SC_PITCH_EDGE_DOWN",32768);
 if(deck && flag("--full-roll"))deadLeft=deadRight=512;
 if(test){
  journal=std::fopen("performance.csv","w");
  if(!journal)return 5;
  setvbuf(stdout,nullptr,_IONBF,0);std::fprintf(journal,"frame,serial,pass,update,mode,cy,fx,fy,fz,interval,far,ground,model,faces_g,faces_m,render_us,stick_x,stick_y\n");
 }
 SDL_SetMainReady();
 if(SDL_Init(SDL_INIT_VIDEO|SDL_INIT_TIMER)!=0)return error("Video failed.");
 if(usingStick&&!test){
  if(fd_read_port()<0)return error("The selected flight controller changed. Reconnect it and select it again.");
  if(!fd_active && SDL_InitSubSystem(SDL_INIT_GAMECONTROLLER)==0){
   for(int i=0;i<SDL_NumJoysticks()&&!controller;i++)if(SDL_IsGameController(i))controller=SDL_GameControllerOpen(i);
  }
  if(!controller&&!fd_active)return error("No controller was detected. Choose keyboard input or connect a compatible controller.");
 }
 if((vibrate||weapons||impacts||motionMask)&&!test&&!controller&&SDL_InitSubSystem(SDL_INIT_GAMECONTROLLER)==0){
  // Proton's WinMM and SDL may give the same virtual gamepad different
  // identifiers. Only relax matching if both see a single device.
  unsigned devices=0;
  if(fd_active)for(unsigned i=0;i<16;i++){
   JOYINFOEX j{};j.dwSize=sizeof(j);j.dwFlags=JOY_RETURNX|JOY_RETURNY;
   if(joyGetPosEx(i,&j)==JOYERR_NOERROR)++devices;
  }
  if(!fd_active || (fd_identity(&fd_port)&&!fd_port.profile&&!fd_profile(fd_port.vid,fd_port.pid)))
   controller=countermeasures::rumblePad(fd_active && devices!=1,fd_port.vid,fd_port.pid);
 }
 SDL_Window*win=openDisplay();
 if(!win)return error("Window unavailable.");
 auto renderer=SDL_CreateRenderer(win,-1,test?SDL_RENDERER_SOFTWARE:0);
 if(!renderer)return error("No renderer.");
 SDL_RenderSetLogicalSize(renderer,960,720);
 SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY,"linear");
 SDL_Texture*texture=nullptr;
 cwd=std::filesystem::current_path().u8string();
 std::string conf=cwd+"\\FDVIEW.conf";
 if(!std::filesystem::is_regular_file("FDVIEW.conf"))return error("Start through Flight Deck.");
 roland::Session music;
 if(flag("--mt32")||flag("--cm32l")){
  module=flag("--cm32l")?"cm32l":"mt32";
  const wchar_t *roms=_wgetenv(L"FD_ROLAND");
  if(!roms||!*roms)return error("Choose your Roland ROM pair in Flight Deck first.");
  romdir=std::filesystem::path(roms).u8string();
  if(romdir.size()>4000)return error("Choose a shorter path for your Roland ROMs.");
  // The custom map observer runs one level below the private Studio profile.
  auto profile=std::filesystem::current_path();
  if(profile.filename()=="Observer")profile=profile.parent_path();
  auto folder=flag("--sortie")?profile/"DRILL12":profile;
  if(!std::filesystem::is_regular_file(profile/"flight-deck.version") &&
     !std::filesystem::is_regular_file(profile/"DECK.COM"))
   return error("Roland playback requires a Flight Deck profile.");
  if(!music.start(folder))return error("Check the private SC.CFG and SCTO1.CFG files and their .fd-roland backups.");
 }
 retro_set_environment(env);retro_set_video_refresh(video);retro_set_audio_sample(sample);retro_set_audio_sample_batch(audio);
 retro_set_input_poll(poll);retro_set_input_state(state);retro_init();retro_sc_set(0);
 retro_game_info file={conf.c_str(),nullptr,0,nullptr};
 if(!retro_load_game(&file)||!key){retro_deinit();return error("DOSBox startup failed.");}
 const auto sortie=std::getenv("SC_SORTIE_ID");
 const std::string ticket=sortie?sortie:"";
 inspection::Recorder damage;
 const bool startOriginal=flag("--original");
 unsigned originalFrames=0;
 if(startOriginal)enhanced=false;
 if(usingStick){if(test)std::puts("Attach gameport");retro_set_controller_port_device(0,517);}
 retro_system_av_info av{};retro_get_system_av_info(&av);
 double fps=av.timing.fps>20?av.timing.fps:70.086;
 // Verification deliberately runs ahead of real time. Count the audio
 // batches above but never open a host device, even with an SDL override.
 if(!test&&SDL_InitSubSystem(SDL_INIT_AUDIO)==0){
  SDL_AudioSpec a{};a.freq=(int)av.timing.sample_rate;a.format=AUDIO_S16SYS;a.channels=2;a.samples=1024;
  if(a.freq>0)sound=SDL_OpenAudioDevice(nullptr,0,&a,nullptr,0);
  if(sound)SDL_PauseAudioDevice(sound,0);
 }
 std::printf("Active core %.3f Hz, audio %.0f Hz. Click once to capture the mouse. Ctrl+F10 releases it.\n",fps,av.timing.sample_rate);
 std::vector<std::array<int,5>> automation;
 if(test){std::ifstream f("smoke.txt");int x,y,btn,k,down;while(f>>x>>y>>btn>>k>>down)automation.push_back({x,y,btn,k,down});}
 grip::Radio radio;
 const char *pad=std::getenv("FD_RADIO_DEVICE");
 const bool verifyRadio=test&&flag("--radio-check");
 const bool grips=verifyRadio||(!test&&!deck&&flag("--grip-radio")&&pad&&*pad);
 if(grips)try{radio.start(verifyRadio,flag("--sortie"),pad?pad:"");}catch(...){}
 const auto frequency=double(SDL_GetPerformanceFrequency());double next=SDL_GetPerformanceCounter();
 unsigned long long st[16]={};unsigned frame=0;
 while(!stop){
  events();if(stop)break;
  if(test){
   if(frame>=automation.size())break;
   auto a=automation[frame];mouse[0]=a[0];mouse[1]=a[1];mouse[2]=a[2];if(a[3]==-1)toggleGraphics();else if(a[3])key(a[4],a[3],0,0);
  }
  getstick(frame);retro_run();frame++;
  if(stop)break; // RETRO_ENVIRONMENT_SHUTDOWN may already have freed guest RAM.
  if(grips)radio.frame(static_cast<const uint8_t*>(retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM)),
    retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM),focus&&fw==320&&fh==200,frame);
  if(!ticket.empty())damage.sample(static_cast<const uint8_t*>(retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM)),retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM));
  if(hud||vibrate||weapons||impacts||motionMask){
   const unsigned previous=feedback.visible;
   const bool flight=focus&&fw==320&&fh==200;
   const auto ram=flight?static_cast<const uint8_t*>(retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM)):nullptr;
   const auto size=flight?retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM):0;
   const Uint32 now=SDL_GetTicks();
   const auto bits=(hud||vibrate)?feedback.sample(ram,size,now):0;
   if(impacts){
    const auto hit=impact.sample(ram,size,frame,now).tuned(strong);
    if(hit.duration){
     hit.play(controller);
     pads.cue(3);
     if(test)std::printf("Impact %u points=%u duration=%u\n",frame,hit.units,unsigned(hit.duration));
    }
   }
   // SDL has one motor pair. Preserve a hit while firing or dispensing.
   const bool busy=impacts && impact.active(now);
   if(motionMask){
    const unsigned event=motion.sample(ram,size)&motionMask;
    const auto pulse=countermeasures::FlightEvents::effect(event).tuned(strong);
    if(pulse.duration&&!busy){
     pulse.play(controller);
     pads.cue(event&2?5:event&4?6:event&8?7:event&16?8:4);
     if(test)std::printf("Flight cue %u %s duration=%u\n",frame,event&2?"touchdown":event&4?"liftoff":event&8?"gear-up":event&16?"gear-down":"afterburner",unsigned(pulse.duration));
    }
   }
   if(weapons){
    const auto kick=ordnance.sample(ram,size).tuned(strong);
    // One rumble channel per controller. Give a simultaneous defensive
    // release priority over a burst of cannon fire.
    if(kick.duration && !busy && !(vibrate && bits)){
     kick.play(controller);
     pads.cue(kick.weapon==countermeasures::Weapon::Cannon?1:2);
     if(test)std::printf("Weapon %u %s units=%u duration=%u\n",frame,
         countermeasures::table[unsigned(kick.weapon)].name,kick.units,unsigned(kick.duration));
    }
   }
   if(hud && (previous!=feedback.visible || bits))dirty=true;
   if(vibrate && bits && !busy)countermeasures::pulse(controller,bits);
   if(test && bits)std::printf("Release %u mask=%u F=%u C=%u HUD=%u pulse=%u\n",frame,bits,
      feedback.last.count[0],feedback.last.count[1],hud?feedback.visible:0,vibrate&&!busy?bits:0);
  }
  if(!startOriginal||enhanced)updateView(frame,fw,fh,test,pixels.data());
  bool use=enhanced&&live;

  unsigned x=use?1280:fw,y=use?800:fh;
  if(fw&&fh&&(!use||dirty||w!=x||h!=y)){
   if(w!=x||h!=y){
    if(texture)SDL_DestroyTexture(texture);
    texture=SDL_CreateTexture(renderer,SDL_PIXELFORMAT_XRGB8888,SDL_TEXTUREACCESS_STREAMING,x,y);
    if(!texture){displayError=stop=true;break;}w=x;h=y;
   }
   if(SDL_UpdateTexture(texture,nullptr,use?picture:pixels.data(),w*4)!=0){displayError=stop=true;break;}
   SDL_RenderClear(renderer);SDL_RenderCopy(renderer,texture,nullptr,nullptr);
   if(hud)feedback.draw(renderer);
   SDL_RenderPresent(renderer);
   if(use){displayed=newest;++presented;}else ++originalFrames;
   dirty=false;
  }
  if(frame%35==1){
   retro_get_system_av_info(&av);
   if(av.timing.fps>=30 && av.timing.fps<150)fps=av.timing.fps;
   char title[200];std::snprintf(title,sizeof(title),"Flight Deck  |  %s  |  Ctrl+F12 switches graphics  |  %s",use?"Enhanced scenery":"Original video",captured?"Ctrl+F10 releases mouse":"Click to capture mouse");
   SDL_SetWindowTitle(win,title);
  }
  if(!test){
   next+=frequency/fps;double dt=(next-SDL_GetPerformanceCounter())/frequency;
   if(dt>0.001)SDL_Delay(Uint32(dt*1000));
   if(dt < -0.1)next=SDL_GetPerformanceCounter();
  }
 }
 radio.close();
 unsigned stats[9]={};retro_stages(stats);
 bool recorded=ticket.empty()||damage.save(ticket);
 release();retro_unload_game();retro_deinit();
 if(!music.finish())return error("Could not restore the original sound settings. Check the .fd-roland backup in your Flight Deck profile.");
 if(module&&test)std::printf("Roland %s stereo=%llu clipped=%llu\n",module,stereoSamples,clippedSamples);
 std::printf("Frames %u, views %u/%u, external %u, other %u, presented %u. Cuts %u, gap %u, expired %u, refused %u, skipped %u. Ground %llu model %llu.\n",frame,used,stats[0],external,other,presented,changes,peak,falls,refused,missing,total[15],total[16]);
 std::printf("Held unchanged video for %u late refreshes.\n",holds);
 uint64_t modes[10];terrain_counts(modes);
 auto &st3=structures::stats;
 std::printf("Graphics %llu scenes, %llu near faces, %llu near writes, %llu distant draws, %llu distant writes, %llu hidden. Materials %llu %llu %llu %llu %llu.\n",st3[0],st3[1],st3[2],st3[3],st3[4],st3[5],modes[0],modes[1],modes[2],modes[3],modes[4]);
 bool good=modes[6]==used&&st3[0]==used&&texture&&batches&&displayed&&used>=40&&used==stats[0]&&!refused&&!missing;
 if(startOriginal)good=texture&&batches&&originalFrames>=40&&stats[0]>=40&&!displayError;
 if(test&&module&&flag("--verify-intro"))good=texture&&batches&&stereoSamples>50000&&!clippedSamples&&!displayError;
 good=good&&recorded;
 if(journal)std::fclose(journal);
 if(controller)SDL_GameControllerClose(controller);
 if(sound)SDL_CloseAudioDevice(sound);
 if(texture)SDL_DestroyTexture(texture);
 SDL_DestroyRenderer(renderer);SDL_DestroyWindow(win);SDL_Quit();
 return displayError || (test&&!good) ? 2 : 0;
}
