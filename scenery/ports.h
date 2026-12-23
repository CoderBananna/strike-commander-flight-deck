/* SPDX-License-Identifier: LGPL-2.1-or-later. Shared by the portable SDL driver and the scenery host.
   WinMM slots need not be contiguous and may differ from SDL's pad order. */
#ifndef FD_PORTS_H
#define FD_PORTS_H
#include <windows.h>
#include <mmsystem.h>
#include <stdio.h>
#include <string.h>
typedef struct {
    unsigned port,vid,pid,ordinal,profile;
    int dx,dy;
    char name[96];
} FDPort;
static FDPort fd_port;
static int fd_active;
static unsigned fd_profile(unsigned v,unsigned p){
    if(v==0x046d && p==0xc215)return 1;
    if(v==0x044f && p==0xb10a)return 2;
    if(v==0x044f && p==0xb108)return 3;
    return 0;
}
static int fd_match(const FDPort *p,const JOYCAPSA *caps){
    return p->vid==caps->wMid && p->pid==caps->wPid && caps->wXmax>caps->wXmin && caps->wYmax>caps->wYmin;
}
static int fd_identity(const FDPort *p){
    JOYCAPSA c;
    return p->port<16 && !joyGetDevCapsA(p->port,&c,sizeof(c)) && fd_match(p,&c);
}
static int fd_read_port(void){
    char s[120];
    DWORD n=GetEnvironmentVariableA("FD_FLIGHT_PORT",s,sizeof(s));
    if(!n || n>=sizeof(s))return 0;
    if(sscanf(s,"%u:%u:%u:%u:%d:%d",&fd_port.port,&fd_port.vid,&fd_port.pid,
              &fd_port.profile,&fd_port.dx,&fd_port.dy)!=6 ||
        fd_port.profile>4 || abs(fd_port.dx)>12288 || abs(fd_port.dy)>12288 || !fd_identity(&fd_port))return -1;
    fd_active=1;
    return 1;
}
static void fd_output(unsigned key,int down){
    HWND w=GetForegroundWindow();
    DWORD pid=0;
    if(!w || !GetWindowThreadProcessId(w,&pid) || pid!=GetCurrentProcessId())return;
    PostMessageA(w,down?WM_KEYDOWN:WM_KEYUP,key,
        (LPARAM)(1u|(MapVirtualKeyA(key,MAPVK_VK_TO_VSC)<<16)|(down?0:0xc0000000u)));
}
typedef struct {
    unsigned last,held[16],view;
    int ready,power,left,right;
    unsigned tap[2];
    DWORD since[2];
} FDKeys;
static FDKeys fd_keys;
static void fd_release(FDKeys *s,void (*emit)(unsigned,int)){
    unsigned i;
    for(i=0;i<16;i++)if(s->held[i])emit(s->held[i],0);
    if(s->left)emit(VK_OEM_COMMA,0);
    if(s->right)emit(VK_OEM_PERIOD,0);
    if(s->view)emit(s->view,0);
    for(i=0;i<2;i++)if(s->tap[i])emit(s->tap[i],0);
    memset(s,0,sizeof(*s));
}
/* A tap must survive at least one game poll, even in a busy external view. */
static void fd_pulse(FDKeys *s,unsigned k,void (*emit)(unsigned,int)){
    unsigned i=(k==VK_F1);
    if(s->tap[i])emit(s->tap[i],0);
    s->tap[i]=k;s->since[i]=GetTickCount();
    emit(k,1);
}
static void fd_map(FDKeys *s,unsigned model,JOYINFOEX *j,const JOYCAPSA *c,void (*emit)(unsigned,int)){
    static const unsigned normal[]={32,'G','W','T','K','Y','0','B',222,186,'L',0,'A','F',13,27};
    static const unsigned shifted[]={32,'R','Q','N',219,221,'5','F','C','D','A'};
    static const unsigned generic[]={32,'W','T','G','K','Y',222,186,'B','L',13,27};
    static const unsigned views[]={112,113,115,121,116,117,114,118};
    unsigned i,mask=j->dwButtons,hat=(c->wCaps&JOYCAPS_HASPOV)&&j->dwPOV<36000?views[((j->dwPOV+2250)/4500)%8]:0;
    /* T.16000M throttle is the slider. Use Z if exposed as a four-axis stick. */
    int slider=model==2 && (c->wCaps&JOYCAPS_HASU);
    int maximum=slider?c->wUmax:c->wZmax,minimum=slider?c->wUmin:c->wZmin;
    int amount=maximum-(int)(slider?j->dwUpos:j->dwZpos);
    int power=maximum>minimum?amount*10/(maximum-minimum+1):0;
    if(power<0)power=0;
    if(power>9)power=9;
    if(!s->ready){s->ready=1;s->last=mask;s->power=power;return;}
    for(i=0;i<2;i++){
        if(s->tap[i] && (GetTickCount()-s->since[i]>=85 || (i==1 && hat))){
            emit(s->tap[i],0);s->tap[i]=0;
        }
    }
    for(i=0;i<16;i++){
        unsigned bit=1u<<i,k=0;
        if((mask&bit) && !(s->last&bit)){
            if(model==4){if(i<12)k=generic[i];}
            else if(i<11)k=(mask&2048)?shifted[i]:normal[i];
            else if(model==2)k=normal[i];
            if(k){s->held[i]=k;emit(k,1);}
        }else if(!(mask&bit)&&s->held[i]){emit(s->held[i],0);s->held[i]=0;}
    }
    s->last=mask;
    if(s->view!=hat){
        if(s->view)emit(s->view,0);
    for(i=0;i<2;i++)if(s->tap[i])emit(s->tap[i],0);
        if(hat)emit(hat,1);else fd_pulse(s,112,emit);
        s->view=hat;
    }
    if(model==4)return; /* No assumed extra axes on unknown hardware. */
    if((c->wCaps&JOYCAPS_HASR)&&c->wRmax>c->wRmin){
        int span=c->wRmax-c->wRmin,x=(int)j->dwRpos-c->wRmin;
        int l=8*x<3*span,r=8*x>5*span;
        if(l!=s->left){emit(VK_OEM_COMMA,l);s->left=l;}
        if(r!=s->right){emit(VK_OEM_PERIOD,r);s->right=r;}
    }
    if((slider||(c->wCaps&JOYCAPS_HASZ))&&maximum>minimum&&power!=s->power){
        int span=maximum-minimum+1;
        if(amount*100<s->power*10*span-span || amount*100>(s->power+1)*10*span+span){
            s->power=power;
            if(!(mask&64))fd_pulse(s,power==9?'0':'1'+power,emit);
        }
    }
}
static void fd_buttons(JOYINFOEX *j){
    JOYCAPSA c;
    DWORD owner=0;
    if(!fd_port.profile)return;
    GetWindowThreadProcessId(GetForegroundWindow(),&owner);
    if(!j || owner!=GetCurrentProcessId() || joyGetDevCapsA(fd_port.port,&c,sizeof(c)) || !fd_match(&fd_port,&c))
        fd_release(&fd_keys,fd_output);
    else fd_map(&fd_keys,fd_port.profile,j,&c,fd_output);
}
#endif
