"""Build the optional WinMM SDL 1.2 variant with Zig 0.13.0. No game files required."""
import argparse, shutil, subprocess, os, zipfile
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('upstream',type=Path,help='Checkout of libsdl-org/SDL-1.2')
p.add_argument('zig',type=Path)
p.add_argument('build',type=Path)
p.add_argument('--portable',action='store_true',help='Fixed Deck calibration, including direct Proton shortcuts')
args=p.parse_args()
HERE=Path(__file__).resolve().parent
REV='a201dd2ac2a2bc541ef2cb866efcdc12339826cd'
src=args.upstream.resolve()
if subprocess.check_output(['git','-C',src,'rev-parse','HEAD'],text=True).strip()!=REV:
    raise RuntimeError('Expected SDL-1.2 '+REV)
out=args.build.resolve()
out.mkdir(exist_ok=True,parents=True)
base=out/'source'
for name in ('src','include'):
    shutil.copytree(src/name,base/name,dirs_exist_ok=True)
shutil.copy2(base/'include/SDL_config.h.default',base/'include/SDL_config.h')
for name in ('COPYING','README','CREDITS'):
    if (src/name).exists():shutil.copy2(src/name,base/name)
for name in ('steering.h','replay.c','build_input.py','picker.h','menu_nav.h'):
    shutil.copy2(HERE/name,base/name)
shutil.copy2(HERE/'ports.h' if (HERE/'ports.h').exists() else HERE.parents[1]/'scenery/ports.h',base/'ports.h')
def patch(f,a,b):
    f=base/f
    s=f.read_text('latin1')
    if s.count(a)!=1:raise RuntimeError('Source mismatch '+a)
    f.write_text(s.replace(a,b),encoding='latin1',newline='\n')
f='src/joystick/win32/SDL_mmjoystick.c'
patch(f,'#define MAX_JOYSTICKS', '''#include "ports.h"
#ifdef FD_PORTABLE
#include "SDL_active.h"
#include "picker.h"
#endif
#define MAX_JOYSTICKS''')
patch(f,'maxdevs = joyGetNumDevs();','''maxdevs = joyGetNumDevs();
#ifdef FD_PORTABLE
    if (!fd_active && fd_pick()<0) ExitProcess(0);
#else
    if (fd_read_port()<0) return 0;
#endif''')
patch(f,'joyinfo.dwSize = sizeof(joyinfo);\n\t\tjoyinfo.dwFlags = JOY_RETURNALL;', '''if (fd_active && i != fd_port.port) continue;
        joyinfo.dwSize = sizeof(joyinfo);
        joyinfo.dwFlags = JOY_RETURNALL;''')
patch(f,'result = joyGetPosEx(joystick->hwdata->id, &joyinfo);','''result = joyGetPosEx(joystick->hwdata->id, &joyinfo);
    if(fd_active && result==JOYERR_NOERROR && !fd_identity(&fd_port))result=JOYERR_UNPLUGGED;
#ifdef FD_PORTABLE
    if(fd_active && fd_menu_poll(result==JOYERR_NOERROR?&joyinfo:NULL)){
        joyinfo.dwButtons=0;joyinfo.dwPOV=JOY_POVCENTERED;
    }else
#endif
    if(fd_active && fd_port.profile){
        fd_buttons(result==JOYERR_NOERROR?&joyinfo:NULL);
        joyinfo.dwButtons=0;joyinfo.dwPOV=JOY_POVCENTERED;
    }''')
patch(f,'struct joystick_hwdata\n{','''/* Flight Deck 1.4.4, 2026-12-22. Optional paired-axis steering, first joystick only. */
#include "steering.h"
static int fd_setting(const char *name, int low, int high)
{
    /* Read into a private buffer so later reads cannot change this value. */
    char text[16];
    int value = 0, negative, i;
    DWORD len = GetEnvironmentVariableA(name, text, sizeof(text));
    if (!len || len >= sizeof(text)) return 0;
    negative = text[0] == '-';
    for (i = negative; i < (int)len; ++i) {
        if (text[i] < '0' || text[i] > '9' || value > 6553) return 0;
        value = value * 10 + text[i] - '0';
    }
    if (negative) value = -value;
    return value >= low && value <= high ? value : 0;
}
struct joystick_hwdata
{
    FlightStick steering;
    int centre[2], pitch_zone[2], pitch_edge[2];''')
patch(f,'joystick->hwdata->id = SYS_JoystickID[index];','''joystick->hwdata->id = SYS_JoystickID[index];
    if (index == 0) {
#ifdef FD_PORTABLE
        /* A direct Proton shortcut has no launcher process to set calibration.
           The zero-initialised centres and these limits match the Windows defaults. */
        joystick->hwdata->pitch_zone[0] = joystick->hwdata->pitch_zone[1] = 4096;
        joystick->hwdata->pitch_edge[0] = joystick->hwdata->pitch_edge[1] = 32768;
#else
        /* SDL 1.2 on Windows reuses a single buffer for SDL_getenv().
           Parse each setting before reading the next one. */
        joystick->hwdata->centre[0] = fd_setting("SC_CENTER_X",-12288,11776);
        joystick->hwdata->centre[1] = fd_setting("SC_CENTER_Y",-12288,11776);
        joystick->hwdata->pitch_zone[0] = fd_setting("SC_PITCH_ZONE_UP",512,16384);
        joystick->hwdata->pitch_zone[1] = fd_setting("SC_PITCH_ZONE_DOWN",512,16384);
        joystick->hwdata->pitch_edge[0] = fd_setting("SC_PITCH_EDGE_UP",18432,45056);
        joystick->hwdata->pitch_edge[1] = fd_setting("SC_PITCH_EDGE_DOWN",18432,45056);
#endif
    }''')
patch(f,'int value, change;', 'int value, change, pair[2], filtered;')
patch(f,'\ttransaxis = joystick->hwdata->transaxis;\n\tfor (i = 0; i < joystick->naxes; i++) {','''\ttransaxis = joystick->hwdata->transaxis;
    filtered = !fd_setting("FD_RAW",0,1) && joystick->index == 0 && joystick->naxes >= 2 &&
               (joyinfo.dwFlags & JOY_RETURNX) && (joyinfo.dwFlags & JOY_RETURNY);
    if (filtered) {
        for (i=0;i<2;++i) {
            pair[i]=(int)(((float)pos[i]+transaxis[i].offset)*transaxis[i].scale)-joystick->hwdata->centre[i]-(i?fd_port.dy:fd_port.dx);
        }
        fd_steer(&joystick->hwdata->steering,timeGetTime(),&pair[0],&pair[1]);
        i = pair[1] < 0 ? 0 : 1;
        pair[1] = fd_pitch(pair[1], joystick->hwdata->pitch_zone[i], joystick->hwdata->pitch_edge[i]);
        for (i=0;i<2;++i) {
            pair[i]+=joystick->hwdata->centre[i];
            if(pair[i]>32767)pair[i]=32767;
            if(pair[i]<-32768)pair[i]=-32768;
        }
    }
    for (i = 0; i < joystick->naxes && i < MAX_AXES; i++) {''')
patch(f,'change = (value - joystick->axes[i]);','''if (filtered && i<2) value=pair[i];
            change = (value - joystick->axes[i]);''')
patch(f,'SetMMerror("joyGetPosEx", result);','''if (joystick->index == 0 && joystick->naxes >= 2) {
            SDL_memset(&joystick->hwdata->steering,0,sizeof(FlightStick));
            for (i=0;i<2;i++) if(joystick->axes[i]!=joystick->hwdata->centre[i])
                SDL_PrivateJoystickAxis(joystick,(Uint8)i,(Sint16)joystick->hwdata->centre[i]);
        }
        SetMMerror("joyGetPosEx", result);''')
patch('include/SDL_config_win32.h','#define SDL_ASSEMBLY_ROUTINES\t1','/* Flight Deck, 2026-12-22: portable C blitters for clang. */')
if args.portable:
    patch('src/video/windib/SDL_dibevents.c','case WM_KEYDOWN: {\n\t\t\tSDL_keysym keysym;',
          'case WM_KEYDOWN: {\n\t\t\tSDL_keysym keysym;\n'
          '            extern int fd_menu_key(unsigned);\n'
          '            if (!(lParam & REPEATED_KEYMASK) && !fd_menu_key((unsigned)wParam)) return 0;')
zig=args.zig.resolve()
os.environ['ZIG_GLOBAL_CACHE_DIR']=str(out/'zig-cache')
os.environ['ZIG_LOCAL_CACHE_DIR']=str(out/'zig-local')
def cc(*args):
    subprocess.run([zig,'cc','-target','x86-windows-gnu','-Os','-s','-march=pentium4','-std=gnu99',*args],cwd=base,check=True)
cc('replay.c','-o',out/'replay.exe')
folders='. audio audio/disk audio/dummy audio/windib audio/windx5 cdrom cdrom/win32 cpuinfo events file joystick joystick/win32 loadso/win32 stdlib thread thread/win32 timer timer/win32 video video/dummy video/wincommon video/windib video/windx5'.split()
files=sorted(str(f.relative_to(base)) for d in folders for f in (base/'src'/d).glob('*.c') if not f.name.startswith('win_ce'))
files+=['src/thread/generic/SDL_syscond.c']
cc('-Iinclude','-I.','-D_GNU_SOURCE','-DBUILD_SDL',*(['-DFD_PORTABLE'] if args.portable else []),'-shared','-Wno-deprecated-declarations','-Wno-incompatible-pointer-types',*files,'-lwinmm','-luser32','-lgdi32','-ladvapi32','-lshell32','-lole32','-luuid','-ldxguid','-o',out/'SDL.dll')
(base/'BUILD.txt').write_text('Flight Deck WinMM SDL 1.2. Original SDL source https://github.com/libsdl-org/SDL-1.2 at '+REV+
    '\nModified sources included. The exact changes are in build_input.py. For a clean rebuild check out that revision and run\npython build_input.py PATH_TO_CLEAN_CHECKOUT PATH_TO_ZIG_0.13.0 OUTPUT_DIRECTORY'+(' --portable' if args.portable else '')+'\nSee COPYING for the GNU LGPL 2.1.\n')
with zipfile.ZipFile(out/'SDL-source.zip','w',zipfile.ZIP_DEFLATED) as z:
    for file in sorted(base.rglob('*')):
        if file.is_file():z.write(file,'SDL-1.2/'+file.relative_to(base).as_posix())
