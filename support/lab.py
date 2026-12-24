"""The Fixer Upper. On-demand Deck tests, no root, daemon or device grabs."""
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
FF = {"flare":(5500,23500,85),"chaff":(18500,6000,135),
      "low":(50000,0,240),"high":(0,50000,240),"both":(55000,55000,240)}
STOCK = dict(zip(("cannon","stores","damage","burner","landing","liftoff","gear up","gear down"),
                 [deck_pads.PATTERNS[n] for n in range(1,9)]))
SIDES = {"left":(1,), "right":(0,), "both":(1,0)}
LABELS = ("unrated","nothing","faint","good","too much")
LIMIT = 12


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
    if device not in routes() or not device["write"]:
        raise PermissionError("Reconnect")
    fd=os.open(device["node"],os.O_RDWR|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        _,v,p,_=struct.unpack("<HHHH",ioctl(fd,0x80084502,bytes(8)))
        if (v,p)!=(device["vid"],device["pid"]) or device not in routes():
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
    return [d for d in diag.gamepads() if d["rumble"]]


class Session:
    def __init__(self):
        self.devices=routes()
        self.results=[]
        self.last=-1
        self.preferred=None
        self.count=0
        self.end=False

    def state(self):
        return dict(pads=[("%s  %04x:%04x%s"%(d["node"].name,d["vid"],d["pid"],
                    "" if d["write"] else " (no access)")) for d in self.devices],
                    model=diag.model(),stock=STOCK,ff=FF,results=self.results,best=self.preferred)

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
            action=lambda:native(values,side)
        else:
            idx=r["device"]
            if name not in FF or type(idx) is not int or not 0<=idx<len(self.devices):
                raise ValueError()
            dev=self.devices[idx]
            description="FF %s %04x:%04x %s %d/%d %dms"%(dev["node"].name,dev["vid"],dev["pid"],name,*FF[name])
            action=lambda:ff_play(dev,FF[name])
        self.last=time.monotonic()
        status="sent"
        try:
            action()
        except OSError as exc:
            status=("permission" if isinstance(exc,PermissionError) or "access" in str(exc) else
                    "left only" if "Second pad" in str(exc) else
                    "no live Deck" if "No live" in str(exc) else "rejected")
            if exc.errno:
                status+=" "+str(int(exc.errno))
        self.count+=1
        self.results.append(dict(id=self.count,test=description,status=status,rating="unrated"))
        self.results=self.results[-LIMIT:]

    def handle(self,r):
        op=r["op"]
        if op=="play":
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
