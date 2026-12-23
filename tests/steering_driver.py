"""Check the generated WinMM driver and SDL startup settings on Windows.
Run after build_input.py with the output directory and Zig path as arguments.
The test fixture replaces only input samples, time and event delivery.
"""
import os,sys,subprocess
from pathlib import Path

out,zig=(Path(p).resolve() for p in sys.argv[1:3])
portable='--portable' in sys.argv[3:]
exe=out/'verify_joystick.exe'
src=out/'source'
env=dict(os.environ, ZIG_GLOBAL_CACHE_DIR=str(out/'zig-cache'),ZIG_LOCAL_CACHE_DIR=str(out/'zig-local'))
subprocess.run([zig,'cc','-target','x86-windows-gnu','-Os','-s','-march=pentium4','-std=gnu99',
                *(['-DFD_PORTABLE'] if portable else []),'-I'+str(src/'include'),'-I'+str(src),Path(__file__).with_name('steering_winmm.c').resolve(),
                out/'SDL.lib','-lwinmm','-ladvapi32','-luser32','-lgdi32','-o',exe],check=True,env=env)
names=['SC_CENTER_X','SC_CENTER_Y','SC_PITCH_ZONE_UP','SC_PITCH_ZONE_DOWN','SC_PITCH_EDGE_UP','SC_PITCH_EDGE_DOWN']
defaults=(0,0,4096,4096,32768,32768)
def run(events,values=defaults,expected=None):
    cfg=dict(zip(names,map(str,values)))
    if portable and values==defaults:
        for n in names:env.pop(n,None)
        cfg={}
    data=''.join('%d %d %d\n'%(i*100,x,y) for i,(x,y) in enumerate(events))
    replay=subprocess.run([exe],env=dict(env,SDL_VIDEODRIVER='windib',**cfg),
                          input=data,capture_output=True,text=True,check=True)
    rows=[tuple(map(int,line.split())) for line in replay.stdout.splitlines()]
    assert rows[0]==(defaults if portable else expected or values),('Incorrect startup settings',rows[0])
    assert len(rows)==len(events)+1
    return rows[1:]
# Real failure cases include a mild right bias at full forward and a stick
# resting just off centre. The stock SDL event threshold is 255 counts.
for x in (-32768,32767):
    for y in (-32768,32767):
        tests=[(3932,y),(x,6100),(x,-6100),(-650,850),(0,0),(x,y),(x,12780)]
        out_axes=run(tests)
        assert out_axes[:5]==[(0,y),(x,0),(x,0),(-650,0),(0,0)],out_axes
        assert out_axes[5]==(x,y) and 10000<out_axes[6][1]<12000
for bias in [(1024,-2048,4608,5632,29696,34304),(-12288,11776,512,512,18432,20992)]:
    x,y=bias[:2]
    if portable:
        assert run([(0,375)],bias)==[(0,0)]
        continue
    events=[(x,y),(x,y+375),(x,y-375)]
    # At full range the launcher leaves the native two neutral counts in
    # place. Sub-count input is passed through unchanged in this mode.
    got=run(events,bias)
    assert got==(events if bias[2]==512 else [(x,y)]*3)
    assert all(-512<=v-y<512 for u,v in got)
assert run([(0,0)],(32768,'oops',0,-512,0,999999),(0,)*6)==[(0,0)]
print('OK  WinMM startup, independent calibration, invalid settings, axes, neutral, diagonals and banked pitch')
