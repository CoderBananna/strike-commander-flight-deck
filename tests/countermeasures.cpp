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
 SDL_JoystickDetachVirtual(v);assert(!pulse(pad,1));
 SDL_GameControllerClose(pad);
 SDL_Quit();
 std::puts("OK: virtual gamepad, two distinct pulses, automatic stop, disconnect");
}
