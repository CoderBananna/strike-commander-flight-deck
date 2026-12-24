"""Run on Linux with no controller or real Steam installation required."""
from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch
import zipfile

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from tools import fixer
fixer.linux()
source=(root/"site/install.sh").read_text("utf8").split("<<'FLIGHT_DECK_PYTHON'\n")[1].split("\nFLIGHT_DECK_PYTHON")[0]
scope={"__name__":"test"}
exec(compile(source,"Flight Deck setup","exec"),scope)
if sys.platform=="linux":
    subprocess.run(["bash","-n",root/"site/install.sh"],check=True)
data=(fixer.DIST/scope["LAB_NAME"]).read_bytes()
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp)
    (home/"Desktop").mkdir()
    if sys.platform=="linux" and os.geteuid()!=0:
        # Run the full piped script in a disposable home. Simulate KDE
        # selecting a report and then an actual failed download. No network.
        bindir=home/"bin"
        bindir.mkdir()
        for name,body in (("kdialog",'echo "$CHOICE"'),("xdg-open","exit 0")):
            binary=bindir/name
            binary.write_text("#!/bin/sh\n"+body+"\n")
            binary.chmod(0o755)
        script=(root/"site/install.sh").read_bytes()
        for choice,rc,name in (("report",0,"system.html"),("lab",1,"last-error.html")):
            env=dict(HOME=str(home),PATH=str(bindir)+":"+os.environ["PATH"],
                     DISPLAY=":1",CHOICE=choice,https_proxy="http://127.0.0.1:1")
            check=subprocess.run(["bash"],input=script,env=env,cwd=home,capture_output=True,timeout=10)
            assert check.returncode==rc,(check.stdout,check.stderr)
            assert next(home.rglob(name)).is_file()
    offline=(fixer.DIST/f"Flight-Deck-Rumble-Lab-{fixer.VERSION}.sh").read_text("utf8")
    assert "with get(LAB_URL)" not in offline
    local={"__name__":"local"}
    exec(compile(offline.split("<<'FLIGHT_DECK_PYTHON'\n")[1].split("\nFLIGHT_DECK_PYTHON")[0],
                 "Flight Deck setup","exec"),local)
    local["get"]=lambda *a:1/0
    with patch.object(shutil,"which",return_value=None),patch.object(subprocess,"run") as process:
        process.return_value.returncode=0
        local["choose"]=lambda *a:"lab"
        assert not local["tools_menu"](home)
        run_path=Path(process.call_args[0][0][-1])
        assert run_path.is_file() and (run_path.parent/"pulses.csv").is_file()
        local["choose"]=lambda *a:"remove"
        assert not local["tools_menu"](home) and not run_path.exists()
    def run(choice):
        scope["choose"]=lambda *a:choice
        return scope["tools_menu"](home)
    scope["get"]=lambda url:io.BytesIO(b"bad download")
    assert run("exit")==False and run("manage")==True
    try:
        run("lab")
        raise AssertionError()
    except ValueError as e:
        assert "checksum" in str(e)
    def get(url):
        assert url==scope["LAB_URL"]
        return io.BytesIO(data)
    scope["get"]=get
    with patch.object(shutil,"which",return_value=None),patch.object(subprocess,"run") as launch:
        launch.return_value.returncode=0
        assert not run("lab")
        path=Path(launch.call_args[0][0][-1]).parent
        assert path.is_dir() and len(list((home/"Desktop").iterdir()))==1
        scope["get"]=lambda url:1/0
        assert not run("lab")
        (path/"other").touch()
        try:
            run("remove")
            raise AssertionError()
        except ValueError:
            assert (path/"other").exists()
        (path/"other").unlink()
        run("remove")
        assert not path.exists() and not list((home/"Desktop").iterdir())
    with patch.object(Path,"home",return_value=home),redirect_stdout(io.StringIO()):
        scope["choose"]=lambda *a:"exit"
        scope["log"]("USER","private-username-898234")
        scope["show_report"](OSError(13,"private-username-898234"))
        saved=next(home.rglob("last-error.txt"))
        assert "private" not in saved.read_text("utf8") and str(home) not in saved.read_text("utf8")
        assert "PermissionError 13" in saved.read_text("utf8")
        assert "function openReport" in saved.with_suffix(".html").read_text("utf8")
        assert "__REPORT__" not in saved.with_suffix(".html").read_text("utf8")
        if sys.platform=="linux":
            assert saved.stat().st_mode & 0o077 == 0
    with zipfile.ZipFile(io.BytesIO(data)) as bundle:
        bundle.extractall(home/"test")
    sys.path.insert(0,str(home/"test"))
    sys.dont_write_bytecode=True
    import lab
    import diagnostics
    # Separate the input-only case from the dual-channel case. Real
    # friendly names remain available to the local user and out of reports.
    pad=dict(node=Path("/dev/input/event3"),vid=0x045e,pid=0x028e,bus="USB",write=True,read=True,rumble=True,identity=(111,"event3","input3"))
    stick=dict(pad,node=Path("/dev/input/event4"),rumble=False,write=False)
    with patch.object(lab,"routes",return_value=[pad,stick]),patch.object(lab,"ff_play") as play:
        r=lab.Session()
        assert r.state()["pads"][1]["rumble"] is False
        params=dict(op="play",name="mix",device=0,generation=0,low=35,high=100,ms=370)
        r.handle(params)
        play.assert_called_once_with(pad,(22937,65535,370))
        r.handle(dict(op="rate",id=1,rating="good",pin=True))
        with patch.object(lab,"live_input",return_value=dict(axes=[["RX",87]],buttons=[5],count=19,hat=[])):
            assert r.handle(dict(op="input",device=1,generation=0))["buttons"]==[5]
        with patch.object(diagnostics,"save_report"):
            notes=r.handle(dict(op="report",hold="grips",rumble="unsure"))["text"]
            assert "event3 045e:028e USB mix" in notes and "axes 1 buttons 19" in notes and "RX" not in notes
        r.handle(dict(op="refresh"))
        r.last=-1
        try:
            r.handle(params)
            raise AssertionError("A stale selection was accepted")
        except ValueError:
            assert play.call_count==1
    for args in ((-1,1,40),(101,10,100),(0,0,200),(1,2,401),(10,10,39),(0,True,200)):
        try:
            lab.motors(*args)
            raise AssertionError("Invalid level")
        except ValueError:
            pass
    for hz in range(130,321):
        for ms in (40,80,240,320):
            a,b,n,g=lab.custom(hz,6,ms)
            assert 0<(a+b)*n<=320000
    for hz,g,ms in [(0,3,100),(200,7,100),(200,-13,120),(200,1,500),(True,3,100)]:
        try:
            lab.custom(hz,g,ms)
            raise AssertionError()
        except ValueError:
            pass
    r=lab.Session()
    with patch.object(lab,"native",side_effect=PermissionError()):
        r.handle(dict(op="play",name="landing",side="both"))
        assert r.results[-1]["status"]=="permission"
        try:
            r.handle(dict(op="rate",id=1,rating="good",pin=True))
            raise AssertionError()
        except ValueError:
            assert r.preferred is None
    with patch.object(lab,"native") as call:
        r.last=-1
        r.handle(dict(op="play",name="landing",side="left"))
        call.assert_called_once_with((2100,2600,32,3),"left")
        r.handle(dict(op="rate",id=2,rating="good",pin=True))
        try:
            r.handle(dict(op="play",name="landing",side="both"))
            raise AssertionError()
        except ValueError:
            assert call.call_count==1
        for i in range(13):
            r.last=-1
            r.handle(dict(op="play",name="custom",side="right",gain=0,ms=160,hz=200))
        with patch.object(diagnostics,"save_report"):
            s=r.handle(dict(op="report",hold="pads",rumble="on"))["text"]
            assert len(r.results)==12 and "Favourite landing left" in s
    if sys.platform=="linux":
        import fcntl
        # Check the ioctl ABI against the runner's Linux headers.
        check=home/"sizes.c"
        check.write_text('#include <linux/input.h>\n#include <stdio.h>\nint main(){printf("%zu %zu %lx %lx",sizeof(struct ff_effect),sizeof(struct input_event),(long)EVIOCSFF,(long)EVIOCGID);}')
        subprocess.run(["cc",check,"-o",home/"abi"],check=True)
        assert subprocess.check_output([home/"abi"])==b"48 24 40304580 80084502"
    # Run the hardware-free I/O fixtures on Windows build machines too.
    # All file handles, ioctls and writes below are mocked.
    from types import SimpleNamespace
    fcntl=sys.modules.get("fcntl",SimpleNamespace(ioctl=None))
    with patch.dict(sys.modules,{"fcntl":fcntl}),patch.object(sys,"platform","linux"),patch.object(os,"O_NONBLOCK",getattr(os,"O_NONBLOCK",0),create=True),patch.object(os,"O_CLOEXEC",getattr(os,"O_CLOEXEC",0),create=True),patch.object(os,"O_NOFOLLOW",getattr(os,"O_NOFOLLOW",0),create=True):
        with patch.object(lab.deck_pads,"open_pad",return_value=50),patch.object(os,"close"),patch.object(fcntl,"ioctl",return_value=65) as ctl:
            lab.native(lab.STOCK["landing"],"both")
            assert [bytes(c.args[2]) for c in ctl.call_args_list]==[lab.deck_pads.packet(5,p) for p in [1,0]]
        # Simulate axis, hat and one joystick button. The keyboard bit
        # must never appear in the reply.
        def inputs(fd,command,value):
            if command==0x80084502:
                return struct.pack("<HHHH",3,pad["vid"],pad["pid"],1)
            if command==0x80084523:
                return struct.pack("<Q",(1<<16)|1)
            if command==0x80184540:
                return struct.pack("<6i",0,-30000,30000,0,0,0)
            if command==0x80184550:
                return struct.pack("<6i",1,-1,1,0,0,0)
            if command in (0x80604518,0x80604521):
                return ((1<<304)|(1<<32)).to_bytes(96,"little")
            raise AssertionError(command)
        with patch.object(fcntl,"ioctl",side_effect=inputs),patch.object(os,"open",return_value=50),patch.object(os,"close"),patch.object(os,"fstat") as stat:
            stat.return_value.st_ino=111
            assert lab.live_input(pad)==dict(axes=[["X",50]],hat=["right"],buttons=[1],count=1)
            stat.return_value.st_ino=112
            try:
                lab.live_input(pad)
                raise AssertionError("Reused input node accepted")
            except OSError:
                pass
        with patch.object(lab,"routes",return_value=[stick]),patch.object(os,"open") as opened:
            try:
                lab.ff_play(stick,lab.FF["low"])
                raise AssertionError("Input-only joystick allowed to rumble")
            except PermissionError:
                opened.assert_not_called()
        device=dict(vid=0x28de,pid=0x1205,node=Path("/dev/test"),write=True,rumble=True,identity=(110,"test","input2"))
        def ioctl(fd,command,value):
            if command==0x80084502:
                return struct.pack("<HHHH",3,device["vid"],device["pid"],1)
            assert command==0x40304580 and len(value)==48
            assert struct.unpack_from("<HH",value,16)==(5500,23500)
            assert struct.unpack_from("<H",value,10)==(85,)
            struct.pack_into("<h",value,2,3)
        with patch.object(lab,"routes",return_value=[device]),patch.object(os,"open",return_value=50),patch.object(os,"close"),patch.object(os,"write",return_value=24) as write,patch.object(fcntl,"ioctl",side_effect=ioctl),patch.object(os,"fstat") as stat:
            stat.return_value.st_ino=110
            lab.ff_play(device,lab.FF["flare"])
            assert write.call_args.args[1]==struct.pack("<qqHHi",0,0,21,3,1)
            stat.return_value.st_ino=999
            try:
                lab.ff_play(device,lab.FF["flare"])
                raise AssertionError("device replacement allowed")
            except OSError:
                assert write.call_count==1
print("Passed lab download, optional removal, privacy, recovery, ratings and pulse checks.")
