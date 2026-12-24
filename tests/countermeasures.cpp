// No physical controller required. Exercise the actual SDL rumble call on
// an in-memory pad. This test never opens or sends pulses to real hardware.
#define SDL_MAIN_HANDLED
#include "../scenery/countermeasures.h"
#include <cassert>
#include <vector>
using namespace countermeasures;
static int low,high;
// The bundled SDL2-compat 2.32.76 forwards this virtual callback
// to SDL3, which treats a nonzero return as success.
static int SDLCALL receive(void*,Uint16 l,Uint16 h){low=l;high=h;return 1;}
int main(){
 std::vector<Byte> ram(0x180000);
 auto set=[](Byte *p,unsigned n){p[0]=Byte(n);p[1]=Byte(n>>8);};
 auto ds=ram.data()+0x6fc10;
 auto player=ds+0xa500;
 auto model=ram.data()+0x108000+0x1000;
 auto rack=model+0x1000;
 set(ds+0x5092,0xa500);
 set(player,0x25f6);player[80]=1;
 set(player+14,0x1000);set(player+90,0x2000);set(rack+9,0xa500);
 set(rack+58,30);set(rack+60,30);
 std::memcpy(model+43,"F-16DES",8);
 auto copy=ram;
 Feedback f;
 auto check=[&](unsigned time,unsigned mask,unsigned visible){
  assert(f.sample(ram.data(),ram.size(),time)==mask);
  assert(f.visible==visible);
 };
 check(0,0,0);check(8,0,0);assert(ram==copy);
 set(rack+58,29);check(30,1,1);
 set(rack+60,29);check(170,2,3);check(1480,0,2);check(1620,0,0);
 set(rack+9,0xabcd);set(rack+60,28);check(1700,0,0);
 set(rack+9,0xa500);check(1710,0,0);
 set(rack+60,0);check(1750,0,0);
 set(rack+60,1);check(1800,0,0);
 set(rack+60,0);check(1810,2,2);check(2000,0,2);check(4000,0,0);
 std::memcpy(model+43,"F-22",5);
 set(rack+58,60);set(rack+60,60);check(5000,0,0);
 set(rack+58,59);set(rack+60,59);check(0xfffffff0U,3,3);
 check(40,0,3);check(1500,0,0);
 assert(!f.sample(ram.data(),0x109010,1));
 assert(!f.sample(nullptr,0,1));
 set(rack+58,58);check(4500,0,0);
 std::puts("OK: F-16, F-22, timing, simultaneous releases, empty, refill, owner and bounds");
 // Mirror the observed CD rack layout. Exercise baseline, burst, dry fire,
 // paired bombs, rockets including the last salvo, and the smaller F-22 rack.
 auto station=rack+0x1000, projectile=ds+0x9100, label=station+0x1000+43;
 set(rack+52,0x3000);set(rack+56,5);set(rack+17,0x9100);
 set(projectile+14,0x4000);set(projectile+0x57,0xa500);
 for(int j=0;j<9;j++)station[35*j]=Byte(j);
 auto identify=[&](unsigned id,const char *name){
  set(projectile,id);std::memset(label,0,8);
  std::memcpy(label,name,std::strlen(name));
 };
 Ordnance w;
 auto fire=[&](){return w.sample(ram.data(),ram.size());};
 identify(0x3032,"20MM");set(station+19,480);
 assert(!fire().duration);
 set(station+19,475);auto burst=fire();
 assert(burst.weapon==Weapon::Cannon && burst.units==5 && !fire().duration);
 set(station+19,470);assert(fire().duration==66);
 set(station+19,0);assert(!fire().duration);
 std::memcpy(model+43,"F-16DES",8);set(rack+56,9);
 identify(0x27b6,"MK82");
 for(unsigned j:{1,8}){
  set(station+35*j+19,2);std::memcpy(station+35*j+26,label,8);
 }
 assert(!fire().duration);
 set(station+35+19,1);const auto single=fire();
 set(station+35+19,0);set(station+280+19,1);
 copy=ram;const auto pair=fire();assert(copy==ram);
 assert(single.weapon==Weapon::Mk82 && pair.units==2 && pair.low>single.low && !fire().duration);
 set(projectile+0x57,0xa501);set(station+280+19,0);assert(!fire().duration);
 set(projectile+0x57,0xa500);
 identify(0x2842,"M261");set(rack+30,4);set(station+35+19,1);
 assert(!fire().duration);set(rack+30,2);assert(fire().weapon==Weapon::Rocket);
 set(rack+30,0);set(station+35+19,0);assert(fire().units==2 && !fire().duration);
 set(station+35+19,2);assert(!fire().duration);
 identify(0x2842,"SWINDERJ");set(station+35+19,1);assert(!fire().duration);
 std::memcpy(station+35+26,label,8);
 set(station+35+19,0);const auto missile=fire();assert(missile.weapon==Weapon::SidewinderJ);
 set(station+35+19,1);assert(!fire().duration);
 assert(!w.sample(nullptr,0).duration);set(station+35+19,0);assert(!fire().duration);
 assert(!w.sample(ram.data(),0x10b000+35*9-1).duration);
 set(rack+56,10);assert(!fire().duration);
 set(rack+56,9);set(station+35+19,1);assert(!fire().duration);
 set(rack+17,0xfffe);set(station+35+19,0);assert(!fire().duration);
 std::puts("OK: bursts, dry fire, refills, paired bombs, pod depletion, shooter, invalid records and reacquisition");
 // Read only accumulated damage to this aircraft. A nearby enemy shot
 // without damage, a friendly, focus loss, and a restart must stay quiet.
 Impact impact;
 auto body=ram.data()+0x10d000;
 set(player+94,0x5000);set(body+69,0xa500);body[71]=24;
 for(int k=0;k<24;k++){const int idx=k==23?96:k;body[72+k]=Byte(idx);body[idx]=15;}
 auto hit=[&](unsigned frame){return impact.sample(ram.data(),ram.size(),frame,frame*14);};
 set(player+111,0x9600);ds[0x9600+80]=255;
 assert(!hit(1).duration);
 body[24]=7;copy=ram;auto gun=hit(2);
 assert(ram==copy && gun.duration==95 && gun.units==7 && !hit(3).duration);
 assert(impact.active(122)&&!impact.active(123));
 body[26]=2;assert(hit(15).duration==95);
 set(ds+0x5713,0x9900);set(ds+0x9900+11,0x9100);set(projectile+0x57,0x9600);
 identify(0x2842,"SWINDERJ");
 assert(!hit(20).duration);
 set(ds+0x9900+11,0);assert(!hit(21).duration); // projectile gone before damage
 body[25]=10;auto heavy=hit(22);
 assert(heavy.duration==320 && heavy.low>gun.low);
 body[119]=4;assert(!hit(29).duration); // second wave of the same hit
 ds[0x9600+80]=1;body[27]=2;assert(!hit(43).duration);
 ds[0x9600+80]=255;body[27]=0;assert(!hit(44).duration);
 assert(!impact.sample(nullptr,0,45,630).duration);
 body[27]=5;assert(!hit(46).duration);
 set(body+69,0x1000);body[27]=6;assert(!hit(47).duration);
 set(body+69,0xa500);assert(!hit(48).duration);
 set(player+111,0xfffe);body[27]=7;assert(!hit(49).duration);
 set(player+111,0x9600);
 std::memcpy(model+43,"F-22",5);
 const Byte order[]={7,12,0,9,11,1,15,16,17,18,8,5,4,6,2,3,13,96,14};
 body[71]=19;std::memcpy(body+72,order,19);
 assert(!hit(50).duration);body[119]=5;assert(hit(51).duration==95);
 set(ds+0x9900+9,0x9900);set(ds+0x9900+11,0x9100);set(projectile+2,0x9100);
 set(projectile+0x57,0xa500);assert(!hit(52).duration);
 body[119]=6;assert(hit(53).duration==95);
 body[72]=12;body[119]=7;assert(!hit(54).duration);
 std::puts("OK: damage, near miss, multi-stage hit, F-22, reset, owner, cycles and focus change");
 // Seed each aircraft in burner on the ground. Starting a flight,
 // cycling burner stages and short wheel bounces must stay quiet.
 for(const auto *jet:{"F-16","F-22"}){
  std::memcpy(model+43,jet,5);
  auto controls=ds+0xb100;
  auto engine=ds+0xb400;
  set(player+81,0xb100);player[83]=0;
  set(controls,0x217a);set(controls+2,0xa500);set(controls+65,0xb400);
  set(engine+4,0xb100);set(engine+42,0x215e);
  FlightEvents flight;
  auto step=[&](unsigned stage,unsigned weight,unsigned expected){
   engine[55]=Byte(stage);set(controls+32,weight);
   assert(flight.sample(ram.data(),ram.size())==expected);
  };
  step(10,1,0);step(5,1,0);step(6,1,1);
  for(int i=7;i<=10;i++)step(i,1,0);
  step(6,1,0);step(5,1,0);step(10,1,1);
  for(int i=0;i<44;i++)step(5,0,0);
  step(5,1,0);
  for(int i=0;i<45;i++)step(5,0,0);
  step(5,1,2);step(5,1,0);
  for(int i=0;i<50;i++)step(4,0,0);
  set(engine+4,0);step(6,1,0);set(engine+4,0xb100);step(6,1,0);
  step(11,0,0);step(10,1,0);
  assert(!flight.sample(nullptr,0));
 }
 auto burn=FlightEvents::effect(1),land=FlightEvents::effect(2);
 assert(burn.duration==245&&land.duration==145&&!FlightEvents::effect(0).duration);
 std::puts("OK: burner, five stages, ground contact, bounce, invalid data, both aircraft");
 SDL_SetMainReady();
 assert(SDL_Init(SDL_INIT_GAMECONTROLLER|SDL_INIT_TIMER)==0);
 SDL_VirtualJoystickDesc spec{};
 spec.version=SDL_VIRTUAL_JOYSTICK_DESC_VERSION;
 spec.type=SDL_JOYSTICK_TYPE_GAMECONTROLLER;
 spec.naxes=SDL_CONTROLLER_AXIS_MAX;spec.nbuttons=SDL_CONTROLLER_BUTTON_MAX;
 spec.name="Countermeasure test";spec.Rumble=receive;
 int v=SDL_JoystickAttachVirtualEx(&spec);
 assert(v>=0 && SDL_JoystickIsVirtual(v));
 auto pad=SDL_GameControllerOpen(v);assert(pad);
 assert(!pulse(nullptr,1)&&!pulse(pad,0));
 assert(pulse(pad,1)&&high==23500&&low==5500);
 SDL_Delay(130);SDL_GameControllerUpdate();assert(!low&&!high);
 assert(pulse(pad,2)&&low==18500&&high==6000);
 SDL_Delay(200);SDL_GameControllerUpdate();assert(!low&&!high);
 for(const auto &kick:{burst,missile,pair,gun,heavy,burn,land,FlightEvents::effect(4),FlightEvents::effect(8),FlightEvents::effect(16)}){
  assert(!kick.play(nullptr) && kick.play(pad) && low==kick.low && high==kick.high);
  SDL_Delay(kick.duration+60);SDL_GameControllerUpdate();assert(!low&&!high);
  const auto normal=kick.tuned(false),boost=kick.tuned(true);
  assert(normal.low==kick.low&&normal.high==kick.high&&normal.duration==kick.duration);
  assert(boost.low>kick.low&&boost.high>kick.high&&boost.duration>=kick.duration);
  assert(boost.play(pad)&&low==boost.low&&high==boost.high);
  SDL_Delay(boost.duration+60);SDL_GameControllerUpdate();assert(!low&&!high);
 }
 assert(!Kick{}.tuned(true).duration);
 SDL_JoystickDetachVirtual(v);assert(!burst.play(pad));assert(!pulse(pad,1));
 SDL_GameControllerClose(pad);
 SDL_Quit();
 std::puts("OK: virtual gamepad, weapon and countermeasure pulses, automatic stop, disconnect");
}
