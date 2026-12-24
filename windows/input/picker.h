/* SPDX-License-Identifier: LGPL-2.1-or-later.
   Portable Flight Deck. Run in Proton, so this lists the actual Windows
   controllers DOSBox can open, not unrelated Linux input event devices. */
#include "menu_nav.h"
typedef struct {
    FDPort list[16];
    unsigned count,index,buttons[16];
    int x,y,done,selected;
    FDNav pad[16];
    FDLastPress mirror[4];
} FDPicker;
static const char *fd_modes[]={"Steam Input / axes only","Logitech Extreme 3D Pro","T.16000M FCS","T.Flight HOTAS X","Generic joystick"};
static void fd_preference(FDPort *p,int save){
    HKEY k;
    char name[48];
    DWORD size,type;
    struct {unsigned model;int dx,dy;} prefs;
    if(RegCreateKeyExA(HKEY_CURRENT_USER,"Software\\Strike Commander Flight Deck\\Controllers",0,NULL,0,KEY_READ|KEY_WRITE,NULL,&k,NULL))return;
    snprintf(name,sizeof(name),"%04x-%04x-%u",p->vid,p->pid,p->ordinal);
    size=sizeof(prefs);
    if(save){
        prefs.model=p->profile;prefs.dx=p->dx;prefs.dy=p->dy;
        RegSetValueExA(k,name,0,REG_BINARY,(BYTE*)&prefs,size);
        RegSetValueExA(k,"Flight",0,REG_SZ,(BYTE*)name,(DWORD)strlen(name)+1);
    }else if(!RegQueryValueExA(k,name,NULL,&type,(BYTE*)&prefs,&size)&&type==REG_BINARY&&size==sizeof(prefs)
             &&prefs.model<=4&&prefs.dx>=-12288&&prefs.dx<=12288&&prefs.dy>=-12288&&prefs.dy<=12288){
        p->profile=prefs.model;p->dx=prefs.dx;p->dy=prefs.dy;
    }
    RegCloseKey(k);
}
static int fd_choose(FDPicker *u,unsigned i,unsigned mask){
    int press=(mask&~u->buttons[i])!=0;
    u->buttons[i]=mask;
    if(press){
        if(mask&2)u->done=-1;
        else {if(!u->selected)u->index=i;u->done=1;}
    }
    return press;
}
static int fd_delta(DWORD pos,unsigned lo,unsigned hi){
    if(hi<=lo)return 0;
    return (int)(((double)pos-lo)*65536/(hi-lo+1))-32768;
}
static void fd_centre(FDPort *p,const FDPicker *u){
    if(abs(u->x)<=12288 && abs(u->y)<=12288){p->dx=u->x;p->dy=u->y;}
}
static LRESULT CALLBACK fd_window(HWND w,UINT message,WPARAM key,LPARAM lp){
    FDPicker *u=(FDPicker*)GetWindowLongPtrA(w,GWLP_USERDATA);
    FDPort *p;
    if(!u)return DefWindowProcA(w,message,key,lp);
    p=&u->list[u->index];
    if(message==WM_CLOSE){u->done=-1;return 0;}
    if(message==WM_KEYDOWN){
        /* The Steam layouts send power keys from the D-pad. */
        if(key==VK_OEM_PLUS||key==VK_ADD)key=VK_UP;
        if(key==VK_OEM_MINUS||key==VK_SUBTRACT)key=VK_DOWN;
        if(key=='5')key=VK_LEFT;
        if(key=='0')key=VK_RIGHT;
        if(key>=VK_LEFT&&key<=VK_DOWN &&
           !fd_once(&u->mirror[key-VK_LEFT],(lp&0x02000000u)?2:1,GetTickCount()))return 0;
        switch(key){
        case VK_UP:u->selected=1;u->index=(u->index+u->count-1)%u->count;break;
        case VK_DOWN:u->selected=1;u->index=(u->index+1)%u->count;break;
        case VK_LEFT:case VK_RIGHT:p->profile=(p->profile+(key==VK_LEFT?4:1))%5;break;
        case 'C':fd_centre(p,u);break;
        case 'R':p->dx=p->dy=0;break;
        case VK_RETURN:u->done=1;break;
        case VK_ESCAPE:u->done=-1;break;
        }
        InvalidateRect(w,NULL,FALSE);return 0;
    }
    if(message==WM_LBUTTONUP){
        int y=HIWORD(lp);
        if(y<169)u->index=(u->index+1)%u->count;
        else if(y<236)p->profile=(p->profile+1)%5;
        else if(y<320)fd_centre(p,u);
        else u->done=1;
        InvalidateRect(w,NULL,FALSE);return 0;
    }
    if(message==WM_PAINT){
        PAINTSTRUCT ps;HDC dc=BeginPaint(w,&ps);
        RECT box;char s[180];
        HFONT font=CreateFontA(-23,0,0,0,600,0,0,0,0,0,0,0,0,"Segoe UI");
        HGDIOBJ old=SelectObject(dc,font);
        HBRUSH bg=CreateSolidBrush(RGB(11,28,43));
        GetClientRect(w,&box);FillRect(dc,&box,bg);DeleteObject(bg);
        SetBkMode(dc,TRANSPARENT);
#define FD_LINE(y,col,str) SetTextColor(dc,col);TextOutA(dc,30,y,str,(int)strlen(str))
        FD_LINE(24,RGB(255,190,73),"FLIGHT DECK     /     CHOOSE YOUR CONTROLLER");
        FD_LINE(68,RGB(221,237,246),"D-pad or hat to select. A / 1 confirms. B / 2 cancels.");
        snprintf(s,sizeof(s),"Up / Down    %u of %u    |    %s    (#%u)",u->index+1,u->count,p->name,p->port+1);
        FD_LINE(124,RGB(132,230,214),s);
        snprintf(s,sizeof(s),"Left / Right    %s",fd_modes[p->profile]);
        FD_LINE(186,RGB(132,230,214),s);
        snprintf(s,sizeof(s),"Stick    X  %+d     Y  %+d",(u->x-p->dx)/512,(u->y-p->dy)/512);
        FD_LINE(244,RGB(255,255,255),s);
        FD_LINE(278,RGB(170,200,215),"C   Set centre      R   Reset centre");
        FD_LINE(340,RGB(255,190,73),"A / Enter   Save and fly                   B / Esc   Cancel");
#undef FD_LINE
        SelectObject(dc,old);DeleteObject(font);EndPaint(w,&ps);return 0;
    }
    return DefWindowProcA(w,message,key,lp);
}
static int fd_pick(void){
    FDPicker u={0};char saved[64]={0},name[48],out[MAX_PATH];DWORD len=sizeof(saved);
    unsigned i,k;JOYINFOEX j;JOYCAPSA c;
    RegGetValueA(HKEY_CURRENT_USER,"Software\\Strike Commander Flight Deck\\Controllers","Flight",RRF_RT_REG_SZ,NULL,saved,&len);
    for(i=0;i<16;i++){
        FDPort *p=&u.list[u.count];
        j.dwSize=sizeof(j);j.dwFlags=JOY_RETURNALL;
        if(joyGetPosEx(i,&j)||joyGetDevCapsA(i,&c,sizeof(c))||c.wXmax<=c.wXmin||c.wYmax<=c.wYmin)continue;
        p->port=i;p->vid=c.wMid;p->pid=c.wPid;p->profile=fd_profile(p->vid,p->pid);
        for(k=0;k<u.count;k++)if(fd_match(&u.list[k],&c))p->ordinal++;
        snprintf(p->name,sizeof(p->name),"%.22s  %04X:%04X",c.szPname,p->vid,p->pid);
        snprintf(name,sizeof(name),"%04x-%04x-%u",p->vid,p->pid,p->ordinal);
        if(!strcmp(name,saved))u.index=u.count;
        fd_preference(p,0);
        u.buttons[u.count++]=j.dwButtons;
    }
    if(!u.count)return 0;
    if(u.count>1||GetEnvironmentVariableA("FD_CONFIGURE",name,sizeof(name))){
        WNDCLASSA cls={0};MSG msg;HWND win;
        cls.lpfnWndProc=fd_window;cls.hInstance=GetModuleHandleA(NULL);cls.lpszClassName="FD21Controller";
        cls.hCursor=LoadCursor(NULL,IDC_ARROW);
        RegisterClassA(&cls);
        win=CreateWindowExA(WS_EX_TOPMOST,cls.lpszClassName,"Flight Deck | Controllers",WS_POPUP|WS_BORDER,
            (GetSystemMetrics(SM_CXSCREEN)-740)/2,(GetSystemMetrics(SM_CYSCREEN)-400)/2,740,400,NULL,NULL,cls.hInstance,NULL);
        if(!win)return -1;
        SetWindowLongPtrA(win,GWLP_USERDATA,(LONG_PTR)&u);
        ShowWindow(win,SW_SHOW);SetForegroundWindow(win);
        while(!u.done){
            while(PeekMessageA(&msg,NULL,0,0,PM_REMOVE)){TranslateMessage(&msg);DispatchMessageA(&msg);}
            for(i=0;i<u.count&&!u.done;i++){
                FDPort *p=&u.list[i];
                j.dwSize=sizeof(j);j.dwFlags=JOY_RETURNALL;
                if(joyGetPosEx(p->port,&j)||joyGetDevCapsA(p->port,&c,sizeof(c))||!fd_match(p,&c))continue;
                if(GetForegroundWindow()==win){
                    int hat=(c.wCaps&JOYCAPS_HASPOV)!=0;
                    unsigned key=fd_step(&u.pad[i],fd_action(hat?0:(j.dwButtons&12),j.dwPOV,hat),GetTickCount());
                    if(key)fd_window(win,WM_KEYDOWN,key,0x02000000u);
                    fd_choose(&u,i,hat?j.dwButtons:(j.dwButtons&~12u));
                }else {u.buttons[i]=j.dwButtons;memset(&u.pad[i],0,sizeof(FDNav));}
                if(i==u.index){
                    u.x=fd_delta(j.dwXpos,c.wXmin,c.wXmax);u.y=fd_delta(j.dwYpos,c.wYmin,c.wYmax);
                }
            }
            InvalidateRect(win,NULL,FALSE);Sleep(32);
        }
        DestroyWindow(win);UnregisterClassA(cls.lpszClassName,cls.hInstance);
        if(u.done<0||!fd_identity(&u.list[u.index]))return -1;
        fd_preference(&u.list[u.index],1);
    }
    fd_port=u.list[u.index];fd_active=1;
    len=GetEnvironmentVariableA("FD_REPORT",out,sizeof(out));
    if(len && len<sizeof(out)){
        HANDLE f=CreateFileA(out,GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
        if(f!=INVALID_HANDLE_VALUE){
            char line[96];DWORD sent;
            int n=snprintf(line,sizeof(line),"%u:%u:%u:%u:%d:%d",fd_port.port,fd_port.vid,fd_port.pid,fd_port.profile,fd_port.dx,fd_port.dy);
            WriteFile(f,line,n,&sent,NULL);CloseHandle(f);
        }
    }
    return 1;
}
