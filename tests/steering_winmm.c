/* Windows WinMM test fixture. Build with the generated SDL source and SDL.lib.
 * Feed raw signed SDL axis pairs and timestamps on stdin. No controller required.
 * Only the hardware samples, clock and event delivery are simulated.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <mmsystem.h>
#include <stdio.h>
static unsigned int ms;
static int raw_x, raw_y;
static MMRESULT fixture_read(UINT id,LPJOYINFOEX r) {
    r->dwXpos=raw_x+32768;
    r->dwYpos=raw_y+32768;
    r->dwZpos=r->dwRpos=r->dwUpos=r->dwVpos=32768;
    r->dwButtons=0; r->dwPOV=JOY_POVCENTERED;
    return JOYERR_NOERROR;
}
#define joyGetPosEx fixture_read
#define timeGetTime() ms
#include "src/joystick/win32/SDL_mmjoystick.c"
#undef main
int SDL_PrivateJoystickAxis(SDL_Joystick *j,Uint8 a,Sint16 v){j->axes[a]=v;return 1;}
int SDL_PrivateJoystickButton(SDL_Joystick *j,Uint8 b,Uint8 s){return 0;}
int SDL_PrivateJoystickHat(SDL_Joystick *j,Uint8 h,Uint8 v){return 0;}
int main(void) {
    SDL_Joystick j={0};
    Sint16 axes[2]={0};
    j.axes=axes;
    SYS_Joystick[0].wXmax=SYS_Joystick[0].wYmax=65535;
    SYS_Joystick[0].wNumAxes=2;
    /* DOSBox reads several settings before joystick startup. */
    SDL_getenv("SDL_VIDEODRIVER");
    if (SDL_SYS_JoystickOpen(&j)!=0) return 1;
    printf("%d %d %d %d %d %d\n",j.hwdata->centre[0],j.hwdata->centre[1],
        j.hwdata->pitch_zone[0],j.hwdata->pitch_zone[1],j.hwdata->pitch_edge[0],j.hwdata->pitch_edge[1]);
    while (scanf("%u%d%d",&ms,&raw_x,&raw_y)==3){
        if(raw_x<-32768 || raw_x>32767 || raw_y<-32768 || raw_y>32767)return 2;
        SDL_SYS_JoystickUpdate(&j);
        printf("%d %d\n",axes[0],axes[1]);
    }
    SDL_SYS_JoystickClose(&j);
    return 0;
}
