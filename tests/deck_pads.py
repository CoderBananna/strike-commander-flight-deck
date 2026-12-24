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
