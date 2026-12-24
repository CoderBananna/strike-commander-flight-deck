// Build on Windows with -Iscenery -lwinmm -lgdi32 -ladvapi32
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <windows.h>
#include <mmsystem.h>
#include <cassert>
#include <cstdio>
static unsigned connected=1,product=0xb10a;
static MMRESULT fakeCaps(UINT_PTR n,JOYCAPSA *c,UINT){
    if(!connected||n!=3)return JOYERR_UNPLUGGED;
    *c=JOYCAPSA{};
    c->wMid=0x044f;c->wPid=product;
    c->wXmax=c->wYmax=c->wZmax=c->wUmax=c->wRmax=65535;
    c->wCaps=JOYCAPS_HASPOV|JOYCAPS_HASR|JOYCAPS_HASZ;
    return 0;
}
#define joyGetDevCapsA fakeCaps
static bool foreground=true;
static unsigned presses, releases, lastkey;
static HWND front(){return foreground?(HWND)1:NULL;}
static DWORD identity(HWND,LPDWORD p){*p=GetCurrentProcessId();return 1;}
static BOOL posted(HWND h,UINT m,WPARAM key,LPARAM bits){
    assert(h==(HWND)1 && (bits & 0x02000000u));
    if(m==WM_KEYDOWN){presses++;lastkey=(unsigned)key;}else{assert(m==WM_KEYUP);releases++;}
    return TRUE;
}
#define GetForegroundWindow front
#define GetWindowThreadProcessId identity
#define PostMessageA posted
#include "../windows/input/picker.h"
static int keys[256];
static void emit(unsigned k,int on){assert(k<256);keys[k]=on;}
static void neutral(){for(auto k:keys)assert(!k);}
int main(){
    SetEnvironmentVariableA("FD_FLIGHT_PORT",nullptr);assert(!fd_read_port());
    SetEnvironmentVariableA("FD_FLIGHT_PORT","0:1103:45322:2:0:0");assert(fd_read_port()<0);
    SetEnvironmentVariableA("FD_FLIGHT_PORT","3:1103:45322:2:512:-512");assert(fd_read_port()==1);
    assert(fd_port.port==3&&fd_port.dx==512&&fd_port.dy==-512);
    connected=0;assert(!fd_identity(&fd_port));connected=1;
    product=0xb108;assert(!fd_identity(&fd_port));product=0xb10a;
    // Use the same Windows file test as Proton. An unconfirmed menu
    // translates the selected port only until DECK.COM writes its route.
    WCHAR dir[MAX_PATH]={},route[MAX_PATH]={};
    assert(GetTempPathW(MAX_PATH,dir)&&GetTempFileNameW(dir,L"fdt",0,route)&&DeleteFileW(route));
    SetEnvironmentVariableW(L"FD_MENU_PATH",route);
    JOYINFOEX input={};input.dwPOV=65535;
    assert(fd_menu_poll(&input));
    input.dwButtons=1;assert(fd_menu_poll(&input)&&lastkey==VK_RETURN&&presses==1);
    fd_menu_poll(&input);assert(presses==1&&releases==1);
    input.dwButtons=0;fd_menu_poll(&input);
    input.dwPOV=18000;fd_menu_poll(&input);assert(lastkey==VK_OEM_MINUS&&presses==2);
    foreground=false;input.dwButtons=2;fd_menu_poll(&input);foreground=true;
    fd_menu_poll(&input);assert(presses==2);
    input.dwPOV=65535;input.dwButtons=0;fd_menu_poll(&input);
    input.dwButtons=2;fd_menu_poll(&input);assert(presses==3&&lastkey==VK_ESCAPE);
    HANDLE h=CreateFileW(route,GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
    assert(h!=INVALID_HANDLE_VALUE);CloseHandle(h);assert(!fd_menu_poll(&input));
    assert(DeleteFileW(route));assert(!fd_menu_poll(&input)&&presses==3&&releases==3);
    FDNav nav={};
    // Startup button held, a release, one press and a held confirmation.
    assert(!fd_step(&nav,VK_RETURN,0));
    assert(!fd_step(&nav,0,1));
    assert(fd_step(&nav,VK_RETURN,2)==VK_RETURN);
    assert(!fd_step(&nav,VK_RETURN,500)&&!fd_step(&nav,VK_ESCAPE,510));
    fd_step(&nav,0,520);
    for(int degree=0;degree<36000;degree+=9000){
        unsigned want[]={VK_OEM_PLUS,'0',VK_OEM_MINUS,'5'};
        assert(fd_action(0,degree,1)==want[degree/9000]);
    }
    assert(fd_action(1,65535,1)==VK_RETURN&&fd_action(2,65535,0)==VK_ESCAPE);
    assert(fd_action(4,65535,1)=='W'&&fd_action(8,65535,1)=='G');
    assert(fd_action(4,0,0)==VK_OEM_MINUS&&fd_action(8,0,0)==VK_OEM_PLUS);
    assert(fd_step(&nav,'5',550)=='5'&&!fd_step(&nav,'5',900));
    assert(fd_step(&nav,'5',970)=='5'&&!fd_step(&nav,'5',1120));
    assert(fd_step(&nav,'5',1130)=='5');
    FDLastPress last={};
    assert(fd_once(&last,1,500)&&!fd_once(&last,2,530)&&fd_once(&last,1,541));
    assert(fd_once(&last,2,800)&&!fd_once(&last,1,880));
    FDPicker u={};u.count=2;u.buttons[1]=1;
    assert(!fd_choose(&u,1,1)&&!fd_choose(&u,1,0));assert(fd_choose(&u,1,2)&&u.done==-1);
    u.done=0;assert(fd_choose(&u,1,1)&&u.index==1&&u.done==1);
    HWND panel=CreateWindowA("STATIC","",WS_POPUP,0,0,4,4,NULL,NULL,GetModuleHandleA(NULL),NULL);
    assert(panel);SetWindowLongPtrA(panel,GWLP_USERDATA,(LONG_PTR)&u);
    u.done=0;fd_window(panel,WM_KEYDOWN,VK_OEM_PLUS,0);assert(u.index==0);
    fd_window(panel,WM_KEYDOWN,VK_OEM_MINUS,0);assert(u.index==1);
    fd_window(panel,WM_KEYDOWN,'0',0);assert(u.list[1].profile==1);
    fd_window(panel,WM_KEYDOWN,'5',0);assert(u.list[1].profile==0);
    fd_window(panel,WM_KEYDOWN,VK_RETURN,0);assert(u.done==1);
    DestroyWindow(panel);
    u.x=fd_delta(33800,0,65535);u.y=fd_delta(31000,0,65535);fd_centre(&u.list[1],&u);
    assert(u.list[1].dx==1032&&u.list[1].dy==-1768);u.x=32767;fd_centre(&u.list[1],&u);assert(u.list[1].dx==1032);
    assert(fd_profile(0x46d,0xc215)==1&&fd_profile(0x44f,0xb10a)==2&&fd_profile(0x44f,0xb108)==3&&fd_profile(0,0)==0);
    JOYCAPSA c;fakeCaps(3,&c,sizeof(c));
    for(unsigned m=1;m<=4;m++){
        static const unsigned standard[]={32,'G','W','T','K','Y','0','B',222,186,'L',0,'A','F',13,27};
        static const unsigned alternate[]={32,'R','Q','N',219,221,'5','F','C','D','A'};
        static const unsigned basic[]={32,'W','T','G','K','Y',222,186,'B','L',13,27};
        static const unsigned hat[]={112,113,115,121,116,117,114,118};
        JOYINFOEX j={};j.dwPOV=65535;j.dwRpos=j.dwZpos=j.dwUpos=32768;
        FDKeys s={};auto sample=[&](){fd_map(&s,m,&j,&c,emit);};
        j.dwButtons=1;sample();sample();neutral();j.dwButtons=0;sample();
        for(int shift=0;shift<2;shift++){
            if(m==4&&shift)continue;
            for(int i=0;i<(shift?11:m==2?16:12);i++){
                j.dwButtons=(shift?2048:0)|(1<<i);sample();
                unsigned k=m==4?basic[i]:shift?alternate[i]:standard[i];
                if(k)assert(keys[k]);else neutral();
                if(shift){j.dwButtons=1<<i;sample();assert(keys[k]);}
                j.dwButtons=0;sample();neutral();
            }
        }
        for(int i=0;i<8;i++){j.dwPOV=i*4500;sample();assert(keys[hat[i]]);}
        j.dwPOV=65535;sample();assert(keys[112]);s.since[1]-=100;sample();neutral();
        j.dwRpos=0;j.dwZpos=0;sample();
        if(m==4)neutral();else assert(keys[188]&&keys['0']);
        fd_release(&s,emit);neutral();
    }
    puts("OK  sparse slots, mismatched / disconnected devices, identification, centre, four presets, shifted releases, POV and power");
}
