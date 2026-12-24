// Flight Deck / GPL-2.0-or-later. Read only between two DOSBox steps.
#pragma once
#include <SDL2/SDL.h>
#include "inspection.h"
#include <cstdint>
#include <cstdio>
#include <cstring>
namespace countermeasures {
using Byte=std::uint8_t;
struct Stores {
 unsigned aircraft=0, rack=0, model=0;
 unsigned count[2]={};
 static unsigned word(const Byte *p){return p[0]+256u*p[1];}
 static unsigned address(const Byte *p){return 0x108000u+word(p)+16u*word(p+2);}
 bool read(const Byte *mem,size_t bytes){
  constexpr unsigned ds=0x6fc10;
  if(!mem || bytes<ds+65536)return false;
  aircraft=word(mem+ds+0x5092);
  if(!aircraft || aircraft>65536-100)return false;
  const Byte *player=mem+ds+aircraft;
  if(word(player)!=0x25f6 || player[80]!=1)return false;
  model=address(player+14);rack=address(player+90);
  if(model+51>bytes || rack+62>bytes || word(mem+rack+9)!=aircraft)return false;
  const auto *name=mem+model+43;
  if(std::memcmp(name,"F-16",4) && std::memcmp(name,"F-22",4))return false;
  count[0]=word(mem+rack+58);count[1]=word(mem+rack+60);
  return count[0]<=99 && count[1]<=99;
 }
};

// Match the player's projectile with a real ammunition change. A weapon
// selection, a dry trigger, or stores disappearing on death is not a shot.
enum class Weapon { None,Cannon,SidewinderJ,SidewinderM,Amraam,Maverick,Rocket,Mk82,Mk20,Durandal,Gbu };
struct Kick {
 Weapon weapon=Weapon::None;
 unsigned units=0;
 Uint16 low=0,high=0;
 Uint32 duration=0;
 // Boost weak tactile cues without flattening both motors on a heavy hit.
 // Timing and hit priority stay with the simulation. Only extend short taps.
 Kick tuned(bool strong)const{
  if(!strong||!duration)return *this;
  auto gain=[](unsigned v)->Uint16{
   if(!v)return 0;
   const unsigned boosted=v<21000?2*v+10500:52500+(v-21000)/3;
   return Uint16(boosted>65535?65535:boosted);
  };
  Kick out=*this;
  out.low=gain(low);out.high=gain(high);
  if(!units||weapon!=Weapon::None){
   if(duration<150)out.duration+=weapon==Weapon::Cannon?24:55;
  }
  return out;
 }
 bool play(SDL_GameController *pad)const{
  return duration && pad && SDL_GameControllerGetAttached(pad) &&
         SDL_GameControllerRumble(pad,low,high,duration)==0;
 }
};
struct WeaponType {
 const char name[9];unsigned object;
 Uint16 low,high;Uint32 duration;
};
// The cannon fires in five-round bursts. Keep those pulses short so the
// vibration follows a held trigger and stops promptly after the last burst.
static constexpr WeaponType table[]={
 {"",0,0,0,0},{"20MM",0x3032,10500,22000,66},
 {"SWINDERJ",0x2842,23000,30000,155},{"SWINDERM",0x2842,23000,30000,155},
 {"AMRAAM",0x2842,30000,27000,195},{"AGM-65D",0x2842,34200,24600,215},
 {"M261",0x2842,16500,28000,95},{"MK82",0x27b6,29400,7900,155},
 {"MK20",0x27b6,25100,11000,135},{"DURANDAL",0x269e,27800,13600,180},
 {"GBU-15G",0x27b6,38200,8200,225}
};
struct Ordnance {
 using B=Byte;
 struct Load {
  Stores owner{};
  unsigned base=0,slots=0,rockets=0;
  unsigned ammo[9]={};
  bool read(const B* mem,size_t bytes){
   if(!owner.read(mem,bytes))return false;
   const auto r=mem+owner.rack;
   base=Stores::address(r+52);slots=Stores::word(r+56);
   if((slots!=5 && slots!=9) || base+slots*35>bytes)return false;
   rockets=Stores::word(r+30);
   for(unsigned j=0;j<slots;++j){
    const B *station=mem+base+35*j;
    if(*station!=j)return false;
    ammo[j]=Stores::word(station+19);
   }
   return true;
  }
 } last;
 Kick sample(const B *mem,size_t bytes){
  Load current;
  if(!current.read(mem,bytes)){last={};return {};}
  const Load prev=last;last=current;
  if(current.base!=prev.base || current.slots!=prev.slots ||
     current.owner.aircraft!=prev.owner.aircraft || current.owner.model!=prev.owner.model ||
     current.owner.rack!=prev.owner.rack)return {};
  unsigned used=0;
  for(unsigned j=0;j<current.slots;++j){
   if(prev.ammo[j]<current.ammo[j])return {};
   used+=prev.ammo[j]-current.ammo[j];
  }
  if(!used && prev.rockets<=current.rockets)return {};
  const unsigned obj=Stores::word(mem+current.owner.rack+17);
  if(!obj || obj>65536-89)return {};
  const B *shot=mem+0x6fc10+obj;
  const unsigned type=Stores::word(shot),model=Stores::address(shot+14);
  if(model+51>bytes)return {};
  for(unsigned i=1;i<sizeof(table)/sizeof(*table);++i){
   const WeaponType &data=table[i];
   if(type!=data.object || std::memcmp(mem+model+43,data.name,8))continue;
   const Weapon weapon=Weapon(i);
   if(weapon==Weapon::Cannon){
    // Cannon tracers lack the launcher's near pointer. Station zero is
    // the player's gun and must account for the whole decrement.
    if(!used || used>5 || prev.ammo[0]-current.ammo[0]!=used)return {};
   }else{
    if(Stores::word(shot+0x57)!=current.owner.aircraft)return {};
    if(weapon==Weapon::Rocket){
     // The last salvo also removes the empty pods. Count the rockets once.
     if(prev.rockets<=current.rockets)return {};
     used=prev.rockets-current.rockets;
    }else{
     for(unsigned j=0;j<current.slots;++j)
      if(prev.ammo[j]!=current.ammo[j] &&
         std::memcmp(mem+current.base+j*35+26,data.name,8))return {};
    }
    if(!used || used>8)return {};
   }
   const bool pair=used>1 && weapon!=Weapon::Cannon && weapon!=Weapon::Rocket;
   return {weapon,used,Uint16(data.low+(pair?6800:0)),data.high,data.duration+(pair?25u:0u)};
  }
  return {};
 }
};
// Track nearby missiles between frames. A projectile can disappear in the
// step before damage appears on the F-22. Proximity alone never triggers vibration.
struct Impact {
 struct Threats {
  unsigned shooters[8]={},count=0;
  bool from(unsigned shooter)const{
   for(unsigned i=0;i<count;i++)if(shooters[i]==shooter)return true;
   return false;
  }
  void scan(const Byte* seg,unsigned player){
   using inspection::word;
   // Bound both levels of the simulator's near-pointer lists, even on a
   // corrupt cycle. Coordinates are signed 24.8 fixed point.
   unsigned budget=512;
   for(unsigned group=word(seg+0x5713);group && group<=65536-13 && budget;group=word(seg+group+9)){
    --budget;
    for(unsigned p=word(seg+group+11);p && p<=65536-4 && budget;p=word(seg+p+2)){
     --budget;
     if(p>65536-89 || word(seg+p)!=0x2842)continue;
     const unsigned owner=word(seg+p+0x57);
     if(!owner || owner==player || from(owner))continue;
     bool close=true;
     for(unsigned j=18;j<30;j+=4){
      std::int32_t a,b;
      std::memcpy(&a,seg+p+j,4);std::memcpy(&b,seg+player+j,4);
      auto delta=std::int64_t(a)-b;
      if(delta< -96*256 || delta>96*256){close=false;break;}
     }
     if(close){shooters[count++]=owner;if(count==8)return;}
    }
   }
  }
 } nearby,prior;
 inspection::Reading last{};
 unsigned missileOwner=0,lastMissile=0;
 Uint32 started=0,length=0;
 bool active(Uint32 now)const{return now-started<length;}
 Kick sample(const Byte* mem,size_t size,unsigned frame,Uint32 now){
  inspection::Reading jet;
  if(!jet.read(mem,size)){*this={};return {};}
  const auto seg=mem+inspection::ds;
  const auto shooter=inspection::word(seg+jet.player+111);
  const auto prev=last;
  const bool incoming=nearby.from(shooter)||prior.from(shooter);
  last=jet;prior=nearby;nearby={};nearby.scan(seg,jet.player);
  if(prev.player!=jet.player || prev.model!=jet.model || prev.body!=jet.body || prev.cap!=jet.cap){
   prior={};missileOwner=length=0;return {};
  }
  unsigned points=0;
  for(unsigned k=0;k<jet.damage.size();++k){
   if(jet.damage[k]<prev.damage[k]){prior={};missileOwner=length=0;return {};}
   points+=jet.damage[k]-prev.damage[k];
  }
  if(!points || !shooter || shooter==jet.player || shooter>65536-81 || seg[shooter+80]!=255)return {};
  // A Sidewinder can apply a second batch of damage 6-8 frames later.
  // Group that follow-up only for the same attacker. Individual cannon
  // impacts remain distinct, including multiple hits in one burst.
  if(shooter==missileOwner && frame-lastMissile<=10)return {};
  bool missile=incoming||nearby.from(shooter);
  if(missile){lastMissile=frame;missileOwner=shooter;}
  started=now;
  length=missile?320u:95u;
  return {Weapon::None,points,Uint16(missile?54500:33000),Uint16(missile?33000:42000),length};
 }
};
// The CD flight controller points at the engine control block. Both the
// player and the controller carry backlinks. No keyboard input is sampled.
struct FlightEvents {
 struct State {
  unsigned aircraft=0,controls=0,engine=0,stage=0,gear=0,gearFlags=0;
  bool grounded=false;
  bool read(const Byte* mem,size_t size){
   using inspection::word;
   constexpr unsigned ds=inspection::ds;
   if(!mem||size<ds+65536)return false;
   const auto seg=mem+ds;
   aircraft=word(seg+0x5092);
   if(!aircraft||aircraft>65536-116)return false;
   const auto a=seg+aircraft;
   gear=a[98];gearFlags=a[115]&12;
   if(word(a)!=0x25f6||a[80]!=1||a[83]!=0)return false;
   const auto model=inspection::farptr(a+14);
   if(model+51>size || (std::memcmp(mem+model+43,"F-16",4)&&std::memcmp(mem+model+43,"F-22",4)))return false;
   controls=word(a+81);
   if(!controls||controls>65536-67)return false;
   const auto ctrl=seg+controls;
   if(word(ctrl)!=0x217a||word(ctrl+2)!=aircraft||word(ctrl+32)>1)return false;
   grounded=word(ctrl+32)!=0;
   engine=word(ctrl+65);
   if(!engine||engine>65536-56)return false;
   const auto motor=seg+engine;
   if(word(motor+4)!=controls||word(motor+42)!=0x215e)return false;
   stage=motor[55];
   return stage<=10;
  }
 } last;
 unsigned airborne=0,runway=0;
 bool rolling=false,landed=false;
 enum { Light=1, Contact=2, Liftoff=4, GearUp=8, GearDown=16 };
 void resetContact(){airborne=runway=0;rolling=landed=false;}
 unsigned sample(const Byte* mem,size_t size){
  State current;
  if(!current.read(mem,size)){last={};resetContact();return 0;}
  const State prev=last;last=current;
  if(prev.aircraft!=current.aircraft||prev.controls!=current.controls||prev.engine!=current.engine){
   resetContact();return 0;
  }
  // Military power is 5. Passing through the other burner stages, or
  // starting a flight already in burner, must not give another pulse.
  unsigned bits=prev.stage<=5 && current.stage>5 ? Light : 0;
  // Gear travels between animation step 4 and -1. Wait for the motion
  // flag to clear and the matching lock state before confirming either.
  if((prev.gearFlags&8)&&!(current.gearFlags&8)&&!current.grounded){
   if(current.gear==255&&current.gearFlags==0)bits|=GearUp;
   if(current.gear==4&&current.gearFlags==4)bits|=GearDown;
  }
  // The first departure needs four clear samples. After landing allow
  // extra time to reject a brief bounce (11 samples in the 1B replay).
  if(!current.grounded){
   runway=0;
   if(airborne<45)++airborne;
   if(rolling&&airborne==(landed?16u:4u)){bits|=Liftoff;rolling=false;}
  }else{
   if(!prev.grounded)rolling=false; // A bounce resets the ground run too.
   if(runway<45)++runway;
   if(runway==45)rolling=true;
   if(!prev.grounded && airborne>=45){bits|=Contact;landed=true;rolling=false;}
   airborne=0;
  }
  return bits;
 }
 static Kick effect(unsigned bits){
  if(bits&Contact)return {Weapon::None,0,24500,9300,145};
  if(bits&Liftoff)return {Weapon::None,0,7200,15400,80};
  if(bits&GearUp)return {Weapon::None,0,4600,18800,105};
  if(bits&GearDown)return {Weapon::None,0,20800,4300,175};
  if(bits&Light)return {Weapon::None,0,19000,6300,245};
  return {};
 }
};
struct Feedback {
 Stores last{};
 unsigned visible=0;
 Uint32 since[2]={};
 // A key press needn't produce a launch. Never infer one from input, a
 // new sortie, a refill, a new aircraft, or stale memory after focus loss.
 unsigned sample(const Byte *mem,size_t size,Uint32 now){
  Stores current;
  if(!current.read(mem,size)){visible=0;last={};return 0;}
  unsigned event=0;
  if(current.aircraft==last.aircraft && current.rack==last.rack && current.model==last.model){
   for(unsigned i=0;i<2;++i){
    unsigned bit=1u<<i;
    if(last.count[i]==current.count[i]+1){
     since[i]=now;visible|=bit;event|=bit;
    }else if(now-since[i]>=1450 || last.count[i]!=current.count[i])visible&=~bit;
   }
  }else visible=0;
  last=current;
  return event;
 }
 // Small 5 by 7 dot matrix, drawn *after* the game surface. This never
 // gets sampled as terrain, added to the VGA image or sent to the guest.
 static void glyph(SDL_Renderer *r,int x,int y,char ch){
  static const Byte rows[][7]={
   {31,16,16,30,16,16,16},{16,16,16,16,16,16,31},{14,17,17,31,17,17,17},
   {30,17,17,30,20,18,17},{31,16,16,30,16,16,31},{15,16,16,16,16,16,15},
   {17,17,17,31,17,17,17},
   {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},
   {30,1,1,14,1,1,30},{2,6,10,18,31,2,2},{31,16,30,1,1,17,14},
   {6,8,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},
   {14,17,17,15,1,2,12}};
  static const char alphabet[]="FLARECH0123456789";
  auto at=std::strchr(alphabet,ch);if(!at)return;
  for(int j=0;j<7;++j)for(int i=0;i<5;++i)
   if(rows[at-alphabet][j]&(16>>i)){
    SDL_Rect dot{x+i*3,y+j*3,3,3};SDL_RenderFillRect(r,&dot);
   }
 }
 void draw(SDL_Renderer *r)const{
  if(!visible)return;
  SDL_BlendMode prior;SDL_GetRenderDrawBlendMode(r,&prior);
  SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);
  int y=32;
  for(unsigned i=0;i<2;++i)if(visible&(1u<<i)){
   SDL_Rect plate{28,y,171,39};
   SDL_SetRenderDrawColor(r,3,23,19,192);SDL_RenderFillRect(r,&plate);
   SDL_SetRenderDrawColor(r,159,255,125,255);
   SDL_Rect line{28,y,4,39};SDL_RenderFillRect(r,&line);
   char label[16];std::snprintf(label,sizeof(label),"%s %02u",i?"CHAFF":"FLARE",last.count[i]);
   for(int j=0;j<8;++j)glyph(r,46+j*18,y+9,label[j]);
   y+=44;
  }
  SDL_SetRenderDrawBlendMode(r,prior);SDL_SetRenderDrawColor(r,0,0,0,255);
 }
};
// When WinMM owns the axes, never guess which of several pads to vibrate.
// An explicitly selected flight stick mustn't buzz a spare controller.
inline SDL_GameController *rumblePad(bool routed,unsigned vid,unsigned pid){
 int candidate=-1;
 for(int n=0;n<SDL_NumJoysticks();++n){
  if(!SDL_IsGameController(n))continue;
  if(routed && (!vid || !pid || SDL_JoystickGetDeviceVendor(n)!=vid || SDL_JoystickGetDeviceProduct(n)!=pid))continue;
  if(candidate!=-1)return nullptr;
  candidate=n;
 }
 return candidate<0?nullptr:SDL_GameControllerOpen(candidate);
}
inline bool pulse(SDL_GameController *pad,unsigned event){
 if(!event || !pad || !SDL_GameControllerGetAttached(pad))return false;
 // A quick tick for a flare and a slightly longer, lower pulse for chaff.
 return SDL_GameControllerRumble(pad,event&2?18500:5500,event&1?23500:6000,event&2?135:85)==0;
}
}
