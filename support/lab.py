"""The Fixer Upper. On-demand controller tests, no root, daemon or grabs."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import struct
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0,str(HERE))
import diagnostics as diag
import deck_pads

# (strong, weak, milliseconds) from scenery/countermeasures.h::pulse.
# In Flight Deck SDL sends these through Proton. Here the Linux FF device
# gets the same magnitudes directly. Steam's translation can differ.
FF = {}
NAMES = {}
for row in (HERE/"pulses.csv").read_text("ascii").splitlines():
    key,title,low,high,duration=row.split(",")
    FF[key]=int(low),int(high),int(duration)
    NAMES[key]=title
STOCK = dict(zip(("cannon","stores","damage","burner","landing","liftoff","gear up","gear down"),
                 [deck_pads.PATTERNS[n] for n in range(1,9)]))
SIDES = {"left":(1,), "right":(0,), "both":(1,0)}
LABELS = ("unrated","nothing","faint","good","too much")
LIMIT = 12


def motors(low,high,ms):
    if (any(type(x) is not int for x in (low,high,ms)) or
            not (0<=low<=100 and 0<=high<=100 and low+high and 40<=ms<=400)):
        raise ValueError("Check the motor levels and duration.")
    return (low*65535+50)//100,(high*65535+50)//100,ms


def device_info(device):
    # The local picker gets a friendly name. Reports only use numeric IDs.
    label=diag.sample(Path("/sys/class/input")/device["node"].name/"device/name")
    return dict(name=" ".join(label.split())[:56] or "Controller",node=device["node"].name,
                code="%04x:%04x"%(device["vid"],device["pid"]),bus=device["bus"],
                rumble=device["rumble"],write=device["write"],read=device["read"])


def live_input(device):
    # Read only the selected controller's joystick buttons, hats and axes.
    # No evdev event stream, keyboard keys, serials or raw logs.
    from fcntl import ioctl
    node=device["node"]
    fd=os.open(node,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        if os.fstat(fd).st_ino!=device["identity"][0]:
            raise OSError("Device changed")
        _,vid,pid,_=struct.unpack("<HHHH",ioctl(fd,0x80084502,bytes(8)))
        if (vid,pid)!=(device["vid"],device["pid"]):
            raise OSError("Device changed")
        allowed=ioctl(fd,0x80084523,bytes(8)) # EVIOCGBIT(EV_ABS,8)
        axes=[]
        for index,name in enumerate(("X","Y","Z","RX","RY","RZ","Throttle","Rudder","Wheel","Gas","Brake")):
            if allowed[index//8] & (1<<(index%8)):
                v,a,b,*_=struct.unpack("<6i",ioctl(fd,0x80184540+index,bytes(24)))
                if a<b:
                    axes.append([name,round(100*(v-a)/(b-a))])
        directions=[]
        for index,strings in ((16,("left","right")),(17,("up","down"))):
            if allowed[2] & (1<<(index-16)):
                v=struct.unpack_from("<i",ioctl(fd,0x80184540+index,bytes(24)))[0]
                if v:
                    directions.append(strings[int(v>0)])
        keymap=ioctl(fd,0x80604521,bytes(96))
        keys=ioctl(fd,0x80604518,bytes(96))
        buttons=[n for group in (range(288,320),range(544,548),range(704,744)) for n in group
                 if keymap[n//8] & (1<<(n%8))]
        pressed=[i+1 for i,n in enumerate(buttons) if keys[n//8] & (1<<(n%8))]
        return dict(axes=axes,hat=directions,buttons=pressed,count=len(buttons))
    finally:
        os.close(fd)


def custom(hz, gain, ms):
    if any(type(x) is not int for x in (hz,gain,ms)) or not (130<=hz<=320 and -12<=gain<=6 and 40<=ms<=320):
        raise ValueError("Out of range")
    period=round(1_000_000/hz)
    return period//2, period-period//2, max(1,ms*1000//period), gain


def native(pattern,side):
    if sys.platform!="linux":
        raise OSError("No live Steam Deck")
    from fcntl import ioctl
    fd = deck_pads.open_pad()
    sent = 0
    try:
        for pad in SIDES[side]:
            data = struct.pack("<BBBBHHHb",0,0x8f,8,pad,*pattern).ljust(65,b"\0")
            if ioctl(fd,0xc0414806,bytearray(data))<=0:
                raise OSError("No reply")
            sent += 1
    except OSError as exc:
        if sent:
            raise OSError("Second pad failed") from exc
        raise
    finally:
        os.close(fd)


def ff_play(device,values):
    # Linux input.h. Require the original event node, capabilities and
    # vendor/product again after opening. EVIOCSFF allocates our own slot.
    from fcntl import ioctl
    if sys.platform!="linux" or struct.calcsize("P")!=8 or sys.byteorder!="little":
        raise OSError("Requires 64-bit Linux")
    if device not in routes():
        raise OSError("Device changed")
    if not device["rumble"] or not device["write"]:
        raise PermissionError("No rumble access")
    fd=os.open(device["node"],os.O_RDWR|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        _,v,p,_=struct.unpack("<HHHH",ioctl(fd,0x80084502,bytes(8)))
        if ((v,p)!=(device["vid"],device["pid"]) or device not in routes() or
                os.fstat(fd).st_ino!=device["identity"][0]):
            raise OSError("Device changed")
        low,high,ms=values
        effect=bytearray(struct.pack("<HhHHHHHxxHH",0x50,-1,0,0,0,ms,0,low,high).ljust(48,b"\0"))
        ioctl(fd,0x40304580,effect)
        slot=struct.unpack_from("<h",effect,2)[0]
        if slot<0:
            raise OSError("No slot")
        if os.write(fd,struct.pack("<qqHHi",0,0,0x15,slot,1))!=24:
            raise OSError("No start")
        time.sleep((ms+10)/1000)
    finally:
        # Closing the descriptor frees only effects uploaded by this process.
        os.close(fd)


def routes():
    return diag.gamepads()


class Session:
    def __init__(self):
        self.devices=routes()
        self.generation=0
        self.checked={}
        self.results=[]
        self.last=-1
        self.preferred=None
        self.count=0
        self.end=False

    def state(self):
        return dict(pads=[device_info(d) for d in self.devices],generation=self.generation,
                    model=diag.model(),stock=STOCK,ff=FF,names=NAMES,results=self.results,best=self.preferred)

    def device(self,r):
        idx=r["device"]
        if r["generation"]!=self.generation or type(idx) is not int or not 0<=idx<len(self.devices):
            raise ValueError()
        return self.devices[idx]

    def play(self,r):
        if time.monotonic()-self.last<0.7:
            raise ValueError("Give it a second between pulses.")
        name=r["name"]
        if name=="custom" or name in STOCK:
            side=r["side"]
            if side not in SIDES:
                raise ValueError()
            values=custom(r["hz"],r["gain"],r["ms"]) if name=="custom" else STOCK[name]
            description="%s %s %d/%dus x%d %+ddB"%(name,side,*values)
            label=("%d Hz · %+d dB · %d ms"%(r["hz"],r["gain"],r["ms"]) if name=="custom" else name.capitalize())+" · "+side
            action=lambda:native(values,side)
        else:
            dev=self.device(r)
            if name!="mix" and name not in FF:
                raise ValueError()
            values=motors(r["low"],r["high"],r["ms"]) if name=="mix" else FF[name]
            description="FF %s %04x:%04x %s %s %d/%d %dms"%(dev["node"].name,dev["vid"],dev["pid"],dev["bus"],name,*values)
            label=("Pad %d · "%(r["device"]+1))+("Low %d%% · High %d%% · %d ms"%(r["low"],r["high"],r["ms"]) if name=="mix" else NAMES[name])
            action=lambda:ff_play(dev,values)
        self.last=time.monotonic()
        status="sent"
        try:
            action()
        except OSError as exc:
            status=("permission" if isinstance(exc,PermissionError) or "access" in str(exc) else
                    "left only" if "Second pad" in str(exc) else
                    "no live Deck" if "No live" in str(exc) else
                    "reconnect and rescan" if "Device changed" in str(exc) else "rejected")
            if exc.errno:
                status+=" "+str(int(exc.errno))
        self.count+=1
        self.results.append(dict(id=self.count,test=description,label=label,status=status,rating="unrated"))
        self.results=self.results[-LIMIT:]

    def handle(self,r):
        op=r["op"]
        if op=="refresh":
            self.devices=routes()
            self.generation+=1
        elif op=="input":
            dev=self.device(r)
            try:
                values=live_input(dev)
                self.checked[(dev["node"].name,dev["vid"],dev["pid"])]=(len(values["axes"]),values["count"])
                return values
            except OSError:
                return dict(error="Can't read this pad. Reconnect it and choose Rescan.")
        elif op=="play":
            self.play(r)
        elif op=="rate":
            if not self.results or self.results[-1]["id"]!=r["id"] or self.results[-1]["status"]!="sent" or r["rating"] not in LABELS:
                raise ValueError()
            self.results[-1]["rating"]=r["rating"]
            if self.preferred and self.preferred["id"]==r["id"] and r["rating"]!="good":
                self.preferred=None
            if r.get("pin") and r["rating"]=="good":
                self.preferred=self.results[-1]
        elif op=="report":
            hold=r.get("hold")
            rumble=r.get("rumble")
            if hold not in ("grips","pads","both") or rumble not in ("unsure","on","off"):
                raise ValueError()
            lines=["Holding "+hold+", Steam rumble "+rumble,
                   "Favourite "+(self.preferred["test"] if self.preferred else "none")]
            lines+=["Inputs %s %04x:%04x axes %d buttons %d"%(*key,*value)
                    for key,value in list(self.checked.items())[-6:]]
            lines+=["%d %s %s %s"%(a["id"],a["test"],a["status"],a["rating"]) for a in self.results]
            text=diag.report("Rumble Lab",details=lines)
            saved=True
            try:
                diag.save_report(text,"rumble")
            except OSError:
                saved=False
            return dict(text=text,saved=saved)
        elif op=="quit":
            self.end=True
        elif op!="state":
            raise ValueError()
        return self.state()


def serve(doc,session):
    token="/"+secrets.token_urlsafe(24)
    # A speculative browser connection mustn't stall the next test. Serialize
    # commands so simultaneous tabs still share a single cooldown.
    lock=threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def send(self,code,body=b"",mime="application/json"):
            self.send_response(code)
            self.send_header("Content-Type",mime+"; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.send_header("Referrer-Policy","no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path!=token or self.headers.get("Host")!=host:
                return self.send(404)
            self.send(200,doc,"text/html")

        def do_POST(self):
            if self.path!=token or self.headers.get("Host")!=host or self.headers.get("Origin")!=origin or self.headers.get_content_type()!="application/json":
                return self.send(403)
            try:
                size=int(self.headers["Content-Length"])
                if not 0<size<=800:
                    raise ValueError()
                obj=json.loads(self.rfile.read(size))
                if not isinstance(obj,dict):
                    raise ValueError()
                with lock:
                    if session.end:
                        return self.send(410)
                    out=json.dumps(session.handle(obj)).encode("ascii")
                    session.deadline=time.monotonic()+1200
            except (ValueError,KeyError,TypeError,OverflowError):
                return self.send(400)
            self.send(200,out)

    class Local(ThreadingHTTPServer):
        def get_request(self):
            conn,addr=super().get_request()
            conn.settimeout(2)
            return conn,addr

    with Local(("127.0.0.1",0),Handler) as server:
        host="127.0.0.1:"+str(server.server_port)
        origin="http://"+host
        server.timeout=1
        print("Open Rumble Lab on this device at",origin+token,flush=True)
        print("Choose Finish in the browser when you're done. The lab closes after 20 minutes idle.",flush=True)
        try:
            subprocess.Popen(["xdg-open",origin+token],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except OSError:
            pass
        session.deadline=time.monotonic()+1200
        while not session.end and time.monotonic()<session.deadline:
            server.handle_request()


if __name__=="__main__":
    if os.geteuid()==0:
        sys.exit("Run Rumble Lab from your normal account.")
    diag.REPORT_TEMPLATE=(HERE/"report.html").read_text("utf8")
    try:
        serve((HERE/"lab.html").read_bytes(),Session())
    except KeyboardInterrupt:
        pass
    except Exception as error:
        note=diag.report("Rumble Lab",error)
        print(note,diag.ISSUE,flush=True)
        print(diag.save_report(note,"lab-error"),flush=True)
        sys.exit(1)
