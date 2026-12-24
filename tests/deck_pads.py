"""No real HID devices. Check wire format, event routing, cleanup and fallback."""
import importlib.util
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("pads",root/"SC-Deck/deck_pads.py")
pads=importlib.util.module_from_spec(spec)
spec.loader.exec_module(pads)
assert pads.PATTERNS == {
    1:(1600,2400,32,3), 2:(2100,2400,32,3), 3:(2200,2300,46,4),
    4:(1800,2700,48,3), 5:(2100,2600,32,3), 6:(1500,2200,36,3),
    7:(1500,2100,40,3), 8:(1900,2400,28,3)}
for event in (1,6,7):
    on,off,n,gain = pads.PATTERNS[event]
    assert 125000 <= (on+off)*n <= 150000 and gain == 3
with patch.object(sys,"platform","linux"):
    for model in ("Jupiter","Galileo","other"):
        with patch.object(Path,"read_text",return_value=model+"\n"):
            assert pads.is_deck()==(model!="other")
with tempfile.TemporaryDirectory() as temp, patch.object(pads,"is_deck",return_value=True):
    inputs=Path(temp)
    def node(i,vendor,pid,button=0x130):
        folder=inputs/("event"+str(i))/"device"
        (folder/"capabilities").mkdir(parents=True,exist_ok=True)
        (folder/"id").mkdir(exist_ok=True)
        bits=64 if sys.maxsize>2**32 else 32
        (folder/"capabilities/key").write_text(hex(1<<(button%bits))+" 0"*(button//bits))
        (folder/"id/vendor").write_text(vendor)
        (folder/"id/product").write_text(pid)
    node(0,"0000","0000",30) # keyboard
    assert not pads.solo_deck(inputs)
    node(1,"28de","11ff")
    assert pads.solo_deck(inputs)
    node(2,"28de","1205")
    assert pads.solo_deck(inputs)
    for vendor,product,button in (("28de","11ff",0x130),("045e","028e",0x134),("046d","c215",0x120)):
        node(3,vendor,product,button)
        assert not pads.solo_deck(inputs)
    (inputs/"event3/device/id/vendor").unlink()
    assert not pads.solo_deck(inputs)
for solo in (False,True):
    with patch.object(pads,"solo_deck",return_value=solo):
        assert [pads.enabled(s) for s in (0,4,8,12)]==[False,False,True,solo]
with patch.object(pads,"solo_deck",side_effect=[True,False]), patch.object(pads,"send") as send, \
     patch.object(time,"monotonic",side_effect=[4,6]):
    from unittest.mock import Mock
    with patch.object(struct,"unpack_from",side_effect=[(1,),(2,)]):
        pads.listen(1,None,Mock(wait=Mock(return_value=False)),[0,False],auto=True)
    send.assert_called_once_with(1,1)
for cue in range(1,9):
    calls=[]
    def ioctl(fd, op, data):
        assert fd==45 and op==0xc0414806 and len(data)==65
        calls.append(bytes(data))
        return 65
    pads.send(45,cue,ioctl)
    assert len(calls)==2
    for index,p in enumerate(calls):
        tag,cmd,size,side,on,off,count,gain=struct.unpack("<BBBBHHHb",p[:11])
        assert (tag,cmd,size,side)==(0,0x8f,8,index)
        assert on and off and 0<count and (on+off)*count<=250000 and 0<=gain<=6 and p[11:]==bytes(54)
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    env=dict(os.environ,FD_DECK_TAPS="stale")
    with patch.object(pads,"open_pad",side_effect=OSError("absent")):
        with pads.bridge(root,env,str) as ready:
            assert not ready and "FD_DECK_TAPS" not in env
    signals=[]
    def signal(fd,event):
        signals.append(event)
        if event==8:raise OSError("unplugged")
    with patch.object(pads,"open_pad",side_effect=lambda:os.open(os.devnull,os.O_RDONLY)),patch.object(pads,"send",signal):
        with pads.bridge(root,env,str) as ready:
            assert ready
            if len(sys.argv)>1:
                subprocess.run([sys.argv[1]],env=env,check=True,timeout=6)
            else:
                with Path(env["FD_DECK_TAPS"]).open("r+b",buffering=0) as writer:
                    for seq in range(1,9):
                        writer.seek(4)
                        writer.write(struct.pack("<I",seq*256+seq))
                        time.sleep(.12)
            assert signals==list(range(1,9)),signals
        assert not list(root.iterdir()) and "FD_DECK_TAPS" not in env
if sys.platform.startswith("linux"):
    import fcntl
    from unittest.mock import MagicMock
    dev=MagicMock()
    (dev/"device/uevent").read_text.return_value="HID_ID=0003:000028DE:00001205\n"
    dev.name="hidraw49"
    with patch.object(Path,"glob",return_value=[dev]),patch.object(os,"open",return_value=99), \
         patch.object(os,"close") as close,patch.object(pads.select,"select",return_value=([99],[],[])), \
         patch.object(fcntl,"ioctl",return_value=struct.pack("<IHH",3,0x28de,0x1205)):
        with patch.object(os,"read",return_value=bytes([1,0,9,64])+bytes(60)):
            assert pads.open_pad()==99
        close.assert_not_called()
        with patch.object(os,"read",return_value=bytes(64)):
            try:pads.open_pad()
            except OSError:pass
            else:raise AssertionError("Wrong interface accepted")
        close.assert_called_once_with(99)
print("All eight Deck effects, two independent pads, detach, absent and cleanup OK.")
