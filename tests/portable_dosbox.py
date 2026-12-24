"""Drive a real DOSBox and DECK.COM through SDL using simulated WinMM readings.
Usage: python tests/portable_dosbox.py BUILD_DIR ZIG_EXE DOSBOX_DIR
No user profile, game files, network or desktop keyboard events are used.
The test SDL build lives only in a temporary directory.
"""
from pathlib import Path
import sys, shutil, os, subprocess, tempfile

root = Path(__file__).resolve().parents[1]
out, zig, emulator = [Path(a).resolve() for a in sys.argv[1:4]]
# Each symbol is a separate physical action. Lower case is stick only.
fake = r"""
static MMRESULT test_caps(UINT_PTR p, JOYCAPSA *c, UINT size) {
    if (p!=0) return JOYERR_UNPLUGGED;
    memset(c,0,sizeof(*c));
    c->wNumAxes=2; c->wNumButtons=8;
    c->wXmax=c->wYmax=65535;
    c->wCaps=JOYCAPS_HASPOV;
    c->wMid=0x045e;c->wPid=0x028e;
    return 0;
}
static MMRESULT test_sample(UINT p,JOYINFOEX *j){
    static DWORD origin;
    static char actions[64];
    DWORD now=GetTickCount();
    if (p!=0) return JOYERR_UNPLUGGED;
    if (!origin){origin=now;GetEnvironmentVariableA("FD_TEST_PAD",actions,sizeof(actions));}
    j->dwXpos=j->dwYpos=32768;j->dwButtons=0;j->dwPOV=65535;
    if (now-origin>=1700) {
        unsigned ms=now-origin-1700, i;
        for(i=0;actions[i];i++){
            int stick=actions[i]>='a';
            unsigned length=stick?1260:420;
            if(ms>=length){ms-=length;continue;}
            if(ms>=(stick?940:180))break;
            switch(actions[i]){
            case 'A':j->dwButtons=1;break;
            case 'B':j->dwButtons=2;break;
            case 'X':j->dwButtons=4;break;
            case 'Y':j->dwButtons=8;break;
            case 'D':j->dwPOV=18000;break;
            case 'U':j->dwPOV=0;break;
            case 'R':j->dwPOV=9000;break;
            case 'L':j->dwPOV=27000;break;
            case 'r':j->dwXpos=65535;break;
            case 'l':j->dwXpos=0;break;
            case 'd':j->dwYpos=65535;break;
            case 'u':j->dwYpos=0;break;
            }
            break;
        }
    }
    return JOYERR_NOERROR;
}
#undef joyGetDevCaps
#define joyGetDevCaps test_caps
#define joyGetDevCapsA test_caps
#define joyGetPosEx test_sample
#define joyGetNumDevs() 1
"""
with tempfile.TemporaryDirectory(dir=out) as temp:
    test = Path(temp)
    base = test/'src'
    shutil.copytree(out/'source',base)
    driver=base/'src/joystick/win32/SDL_mmjoystick.c'
    text=driver.read_text('latin1')
    assert text.count('#include "ports.h"')==1
    driver.write_text(text.replace('#include "ports.h"',fake+'\n#include "ports.h"'),'latin1')
    env=dict(os.environ, ZIG_GLOBAL_CACHE_DIR=str(out/'zig-cache'),ZIG_LOCAL_CACHE_DIR=str(out/'zig-local'))
    env.update(SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',FD_MENU_PATH=str(test/'FD12.SEL'))
    # Compile using the same source list and flags, without touching release files.
    build=(root/'windows/input/build_input.py').read_text('utf8')
    command=build[build.index('folders='):build.index("(base/'BUILD.txt')")]
    import argparse
    def cc(*cmd):
        subprocess.run([zig,'cc','-target','x86-windows-gnu','-Os','-s','-march=pentium4','-std=gnu99',*cmd],env=env,cwd=base,check=True)
    exec(command,dict(base=base,cc=cc,args=argparse.Namespace(portable=True),out=test))
    for name in ('DOSBox.exe','SDL_net.dll'):
        shutil.copyfile(emulator/name,test/name)
    shutil.copyfile(root/'SC-Deck/DECK.COM',test/'DECK.COM')
    (test/'test.conf').write_text("""[sdl]
fullscreen=false
output=surface
usescancodes=true
[joystick]
joysticktype=2axis
timed=false
buttonwrap=false
[mixer]
nosound=true
[cpu]
cycles=fixed 26500
[autoexec]
mount c .
c:
deck.com
if errorlevel 4 echo harder>HARD.TXT
exit
""",encoding='ascii')
    prefs=test/'FDHINT.DAT'
    prefs.write_bytes(b'FCM\x00')
    for keys,want,hard in [('DADRAXAA',8,True),('DADBUAA',0,False),('drdrrr',1,False),('drdlurr',0,False),('D'*5+'A'+'DA'*6+'U'*11+'AA',0,True),('AA',0,True)]:
        route=test/'FD12.SEL'
        harder=test/'HARD.TXT'
        for file in [route,harder]:
            if file.exists():file.unlink()
        subprocess.run([test/'DOSBox.exe','-noconsole','-conf','test.conf'],cwd=test,
            env=dict(env,FD_TEST_PAD=keys),creationflags=subprocess.CREATE_NO_WINDOW,
            check=True,timeout=16)
        # DOS opens a redirected output before IF tests the exit code.
        result=harder.read_bytes().strip() if harder.exists() else b''
        assert route.read_bytes()==bytes([want]) and result==(b'harder' if hard else b''),(keys,route.read_bytes(),result)
        if keys in ('D'*5+'A'+'DA'*6+'U'*11+'AA','AA'):
            assert prefs.read_bytes()==b'FCM\xff',prefs.read_bytes()
        print('OK',keys,'mission',want,'harder',hard,flush=True)
