"""Exercise the compiled filter without a game, driver or physical controller."""
from pathlib import Path
from subprocess import run
from sys import argv
exe = Path(argv[1]).resolve()
def feed(events,*args):
    rows = ''.join(f"{ms} {x} {y}\n" for ms,x,y in events)
    result = run([exe,*args], input=rows, text=True, capture_output=True, check=True)
    return [tuple(map(int,row.split())) for row in result.stdout.splitlines()]

for sign in (-1,1):
    for swap in (False,True):
        def pair(x,y):
            return (y,x*sign) if swap else (x*sign,y)
        for step in (4,8,16,24,33):
            def sequence(*points):
                return feed([(i*step,*pair(*p)) for i,p in enumerate(points)])
            assert sequence((32000,7100), (21100,15345), (0,0)) == [pair(32000,0), pair(21100,0),(0,0)]
            assert sequence((32000,4100), (-32000,0), (0,0))[1]==pair(-32000,0)
            assert sequence((32000,4100), (24100,23800))[1]==pair(24100,23800)
            assert sequence((2000,1200))[0]==pair(2000,1200)
            assert sequence((32000,0), (-9000,0), (0,0))[-2:]==[(0,0),(0,0)]
            assert sequence((32000,0), *[(17200,14500)]*16)[-1] == pair(17200,14500)
            assert all(q==pair(25600,25600) for q in sequence(*[(25600,25600)]*10))
assert feed([(4294967290,32767,0),(8,20100,-15100),(25,0,0)]) == [(32767,0),(20100,0),(0,0)]
print("OK  Both axes and signs, 4-33 ms polling, diagonal input, snap-back, reversals, timer wrap")

# Compare the assisted transfer to the directional filter without a pitch curve.
# Keep timestamps separated so each input stands on its own.
for sign in (-1,1):
    for roll in (-32768,-17200,0,17200,32767):
        events=[(t*100,roll,sign*mag) for t,mag in enumerate(range(0,32768,37))]
        assisted=feed(events,'--pitch')
        normal=feed(events)
        assert all(x==u for (x,y),(u,v) in zip(assisted,normal))
        pitch=[sign*y for x,y in assisted]
        assert pitch==sorted(pitch) and pitch[-1]>32700
        assert all(y==0 for (_,_,raw),(_,y) in zip(events,assisted) if abs(raw)<4096)
    v=feed([(0,32767,sign*6750),(200,32767,sign*12780),(400,0,sign*32767),(500,0,0)],'--pitch')
    assert v[0]==(32767,0) and v[1][0]==32767 and 10000<sign*v[1][1]<12000
    assert v[2]==(0,sign*32767) and v[3]==(0,0)
print('OK  Pitch deadzone, monotonic travel, banking, full deflection, centre and roll preservation')
