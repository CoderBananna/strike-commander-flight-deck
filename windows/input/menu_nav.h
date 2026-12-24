/* SPDX-License-Identifier: LGPL-2.1-or-later.
   WinMM controls for Flight Deck's own Proton menu. No global key hooks.
   Flight mode is permanent once the DOS menu has written the sortie byte. */
#ifndef FD_MENU_NAV
#define FD_MENU_NAV
#include "ports.h"
typedef struct {
    DWORD held, next;
    int armed;
} FDNav;

/* A/B first. With a POV hat the next two buttons are X and Y. A stick
   without a hat can use buttons 3 and 4 to walk the entire home menu. */
static unsigned fd_action(DWORD buttons,DWORD pov,int hat){
    if(buttons&2)return VK_ESCAPE;
    if(buttons&1)return VK_RETURN;
    if(hat && pov<36000){
        static const unsigned dirs[]={VK_OEM_PLUS,'0',VK_OEM_MINUS,'5'};
        return dirs[((pov+4500)/9000)%4];
    }
    if(buttons&4)return hat?'W':VK_OEM_MINUS;
    if(buttons&8)return hat?'G':VK_OEM_PLUS;
    if(buttons&16)return VK_OEM_COMMA;
    if(buttons&32)return VK_OEM_PERIOD;
    return 0;
}
static unsigned fd_step(FDNav *s,unsigned key,DWORD now){
    int direction=key==VK_OEM_PLUS||key==VK_OEM_MINUS||key=='5'||key=='0';
    if(!key){s->armed=1;s->held=0;return 0;}
    if(!s->armed)return 0;
    if(s->held==key){
        if(!direction || (LONG)(now-s->next)<0)return 0;
        s->next=now+160;
    }else{
        s->held=key;s->next=now+420;
    }
    if(!direction)s->armed=0; /* One press cannot confirm two pages. */
    return key;
}

/* The same press may also reach the window through Steam's keyboard
   mapping. Suppress only the other source, never two deliberate taps. */
typedef struct {DWORD at;int source;} FDLastPress;
static int fd_once(FDLastPress *s,int source,DWORD now){
    if(s->source && s->source!=source && now-s->at<120)return 0;
    s->source=source;s->at=now;return 1;
}
static int fd_in_menu;
static FDLastPress fd_sent[256];
int fd_menu_key(unsigned key){
    if(!fd_in_menu||key>255)return 1;
    return fd_once(&fd_sent[key],1,GetTickCount());
}

/* Feed the SDL queue DOSBox actually consumes. With Proton the foreground
   Windows handle may be a proxy. No desktop key messages or OS key mapping
   are needed. Supply both the DOS scan and SDL symbol, including for Enter
   which the WinDIB mapper treats specially. */
#ifndef FD_TEST_MENU
static int fd_focused(void){return (SDL_GetAppState()&SDL_APPINPUTFOCUS)!=0;}
static void fd_deliver(unsigned key, unsigned scan, int sym){
    SDL_Event pair[2];
    (void)key;
    SDL_memset(pair,0,sizeof(pair));
    pair[0].key.type=SDL_KEYDOWN; pair[0].key.state=SDL_PRESSED;
    pair[0].key.keysym.sym=(SDLKey)sym;pair[0].key.keysym.scancode=(Uint8)scan;
    pair[1]=pair[0];pair[1].key.type=SDL_KEYUP;pair[1].key.state=SDL_RELEASED;
    SDL_PeepEvents(pair,2,SDL_ADDEVENT,0);
}
#endif
static void fd_dispatch(unsigned key){
    switch(key){
    case VK_ESCAPE:fd_deliver(key,1,27);break;
    case VK_RETURN:fd_deliver(key,28,13);break;
    case VK_OEM_PLUS:fd_deliver(key,13,'=');break;
    case VK_OEM_MINUS:fd_deliver(key,12,'-');break;
    case '0':fd_deliver(key,11,'0');break;
    case '5':fd_deliver(key,6,'5');break;
    case 'W':fd_deliver(key,17,'w');break;
    case 'G':fd_deliver(key,34,'g');break;
    case VK_OEM_COMMA:fd_deliver(key,51,',');break;
    case VK_OEM_PERIOD:fd_deliver(key,52,'.');break;
    }
}
static int fd_menu_poll(JOYINFOEX *j){
    static FDNav state;
    static int checked,has_hat;
    static DWORD last;
    static WCHAR selection[512];
    DWORD now=GetTickCount();
    unsigned key;
    if(!checked){
        DWORD n=GetEnvironmentVariableW(L"FD_MENU_PATH",selection,512);
        JOYCAPSA caps;
        checked=1;
        fd_in_menu=n>0&&n<512;
        has_hat=!joyGetDevCapsA(fd_port.port,&caps,sizeof(caps))&&(caps.wCaps&JOYCAPS_HASPOV);
        last=now-30;
    }
    if(!fd_in_menu)return 0;
    /* Also check immediately before dispatching a key. After a launch
       there are no further file probes, including during combat. */
    if(now-last>=30 || (j && (j->dwButtons || (has_hat && j->dwPOV<36000)))){
        last=now;
        if(GetFileAttributesW(selection)!=INVALID_FILE_ATTRIBUTES || GetLastError()!=ERROR_FILE_NOT_FOUND){
            fd_in_menu=0;return 0;
        }
    }
    if(!j || !fd_focused()){
        memset(&state,0,sizeof(state));return 1;
    }
    key=fd_step(&state,fd_action(j->dwButtons,j->dwPOV,has_hat),now);
    if(key && fd_once(&fd_sent[key],2,now))fd_dispatch(key);
    return 1;
}
#endif
