"""Read-only, allowlisted facts. Neither a terminal transcript nor a crash dump."""
import base64
import datetime as dt
import os
import platform
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import traceback

TRIAL = "The Fixer Upper 2.1.4 Preview 1"
ISSUE = "https://github.com/CoderBananna/strike-commander-flight-deck/issues/new"
events = []
context = {}
REPORT_TEMPLATE = ""  # set by packaged installer or Rumble Lab


def sample(path, default=""):
    try:
        with open(path, "rb") as stream:
            return stream.read(512).decode("ascii", "ignore").strip()
    except (OSError, ValueError):
        return default


def number(path, base=16):
    try:
        return int(sample(path), base) & 65535
    except ValueError:
        return 0


def bit(path, index):
    try:
        chunks = sample(path).split()
        word = 64 if sys.maxsize > 2**32 else 32
        return bool(int(chunks[-1-index//word],16) & (1 << (index % word)))
    except (IndexError, ValueError):
        return False


def gamepads():
    # Xbox virtual pads and the built-in pad may both be present. Never
    # read button states or input streams here. Only query capabilities.
    result = []
    for p in sorted(Path("/sys/class/input").glob("event[0-9]*")):
        if not re.fullmatch("event[0-9]+", p.name):
            continue
        dev = p/"device"
        cap = dev/"capabilities"
        if not any(bit(cap/"key", n) for n in (0x120, 0x130, 0x131, 0x133, 0x134,0x220,0x2c0)):
            continue
        path = Path("/dev/input")/p.name
        try:
            # Session identity only. A new controller can reuse an event
            # number, even with the same VID and PID as the old one.
            identity=(path.stat().st_ino,p.resolve().name,dev.resolve().name)
        except OSError:
            continue
        result.append(dict(node=path, vid=number(dev/"id/vendor"), pid=number(dev/"id/product"),
                           identity=identity, read=os.access(path,os.R_OK),
                           bus={3:"USB",5:"Bluetooth",6:"virtual"}.get(number(dev/"id/bustype"),"other"),
                           write=os.access(path, os.W_OK | os.R_OK), rumble=bit(cap/"ff",80),
                           sticks=bit(cap/"abs",0) and bit(cap/"abs",1), hat=bit(cap/"abs",16)))
    return result


def model():
    return {"Jupiter":"LCD", "Galileo":"OLED"}.get(sample("/sys/class/dmi/id/product_name"),"unknown")


def free_space(home):
    try:
        gb = shutil.disk_usage(home).free/2**30
        return next((s for n,s in [(0.5,"<512MiB"),(2,"<2GiB"),(10,"<10GiB")] if gb<n),"10+GiB")
    except OSError:
        return "?"


def describe(home=None):
    home = home or Path.home()
    kernel = re.match(r"\d+(\.\d+){0,2}", platform.release())
    dist = re.search(r'(?m)^ID="?([a-z0-9_-]{1,24})"?$',sample("/etc/os-release"))
    system = dist[1] if dist and dist[1] in ("steamos","pop","bazzite","cachyos","arch","fedora","ubuntu","debian","linuxmint") else "Linux"
    steam = any(sample(f)=="steam" for f in Path("/proc").glob("[0-9]*/comm"))
    roots = [home/".local/share/Steam",home/".steam/steam",home/".var/app/com.valvesoftware.Steam/data/Steam"]
    def yes(b):
        return "yes" if b else "no"
    def app(name):
        return bool(shutil.which(name))
    lines = ["%s %s %dbit  Python %d.%d  Deck %s" % (system,kernel[0] if kernel else "?",64 if sys.maxsize>2**32 else 32,*sys.version_info[:2],model()),
             "Steam running %s, native %s, Flatpak %s, Steam launch %s" % tuple(map(yes,
             [steam,any(p.is_dir() for p in roots[:2]),roots[2].is_dir(),bool(os.getenv("SteamAppId") or os.getenv("SteamGameId"))]))]
    nodes = [p for p in Path("/sys/class/hidraw").glob("hidraw*")
             if "hid_id=0003:000028de:00001205" in sample(p/"device/uevent").lower().splitlines()]
    lines.append("Deck HID %d, read/write %d, hid_steam %s" % (len(nodes),sum(os.access("/dev/"+n.name,os.R_OK|os.W_OK) for n in nodes),yes(Path("/sys/module/hid_steam").exists())))
    pads = gamepads()
    lines.append("Gamepads %d" % len(pads))
    for p in pads[:6]:
        lines.append("%s %04x:%04x %s FF%d RW%d XY%d hat%d" % (p["node"].name,p["vid"],p["pid"],p["bus"],p["rumble"],p["write"],p["sticks"],p["hat"]))
    dest = context.get("dest", home/"SC-Deck")
    profile = dest/"profile"
    lines.append("Home free %s, kit %s, profile %s" % (free_space(home),yes((dest/"flight.py").is_file()),yes(profile.is_dir())))
    if (dest/"flight.py").is_file() and not (dest/"flight.py").is_symlink():
        with (dest/"flight.py").open("rb") as stream:
            version=re.search(r'(?m)^VERSION\s*=\s*"(\d{1,3}\.\d{1,3}\.\d{1,3})"',stream.read(65536).decode("utf8","ignore"))
        lines.append("Kit %s, layouts %d, pending controls %s" % (version[1] if version else "?",len(list((dest/"Layouts").glob("SC_Flight_*.vdf"))),yes((profile/"FDJOY.BAK").is_file())))
    if "linux_clients" in globals():
        clients=list(linux_clients(home))
        client=context.get("client") or (clients[0] if len(clients)==1 else None)
        lines.append("Steam folders %d" % len(clients))
        if client:
            libs=list(library_paths(client))
            protons=[p for lib in libs for p in (lib/"steamapps/common").glob("Proton */proton") if p.is_file()]
            lines.append("Libraries %d, game %s, Proton %d runnable %d" % (len(libs),yes(installed_game(client)),len(protons),sum(os.access(p,os.X_OK) for p in protons)))
            lines.append("Shortcut %s, templates %d" % (yes(integration_found(home,dest,client)),len(list((client/"controller_base/templates").glob("SC_Flight_*.vdf")))))
    for name,sig in (("FDLOOK.DAT",(b"FDG",)),("FDHINT.DAT",(b"FCM",b"FCL"))):
        try:
            if not (profile/name).is_file() or (profile/name).is_symlink():
                continue
            with (profile/name).open("rb") as stream:
                data = stream.read(5)
            if len(data)==4 and data[:3] in sig:
                lines.append("%s %02x" % (name,data[3]) + (((" Strong"," Standard"," Deck pads"," Auto")[data[3]>>2 & 3]) if name=="FDLOOK.DAT" else ""))
        except OSError:
            pass
    return lines


def step(label):
    if label in ("SCAN","LOCAL","FOUND","SELECT","TASK","STEAM","FOLDER","USER","GAME","INPUT","LATEST","ZIP","BUSY","OK","REPAIR","CHECK","BACKUP","WARN","ERROR","LAB","MEDIA","PLAY"):
        events.append(label)
        del events[:-12]


def failure(exc):
    # Values such as exception messages, URLs and filenames often include
    # private details. Map them to known causes and include the source line.
    lines = []
    for _ in range(4):
        if exc is None:
            break
        frames = traceback.extract_tb(exc.__traceback__)
        point = next((f for f in reversed(frames) if f.filename in ("Flight Deck setup",globals().get("__file__")) or Path(f.filename).name in ("lab.py","diagnostics.py","deck_pads.py")),None)
        kind = type(exc).__name__
        kind = kind if re.fullmatch(r"[A-Za-z]{1,36}",kind) else "Failure"
        code = getattr(exc,"code",None) or getattr(exc,"errno",None)
        hint = next((tag for keyword,tag in (("dns","DNS"),("resolve","DNS"),("name resolution","DNS"),("certificate","TLS"),
            ("checksum","hash"),("sha-256","hash"),("space","disk"),("permission","access"),("controller","input"),
            ("joystick","input"),("game","game"),("steam","steam"),("timeout","timeout"),("timed out","timeout"),
            ("download","download"),("zip","archive"),("shortcut","shortcut")) if keyword in str(exc).lower()),"")
        lines.append("%s%s %s%s" % (kind, " %d"%code if type(code) is int else "",hint,
            " L%d"%point.lineno if point else ""))
        exc = exc.__cause__ or getattr(exc,"reason",None) or exc.__context__
        if not isinstance(exc, BaseException):
            break
    return " > ".join(lines)


def report(component, error=None, details=()):
    lines = [TRIAL+" / "+component,dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")]
    if error:
        lines.append("Error "+failure(error))
    if events:
        lines.append("Steps "+" ".join(events))
    lines.extend(details)
    try:
        lines.extend(describe())
        if component!="Rumble Lab":
            lines.append("Tools "+", ".join(k for k in ("kdialog","zenity","xdg-open","steam","flatpak","ffmpeg") if shutil.which(k)))
            lines.append("Session "+("Wayland" if os.getenv("WAYLAND_DISPLAY") else "X11" if os.getenv("DISPLAY") else "console"))
            if context.get("mode") in ("digital","analog","analogue"):
                lines.append("Controls "+context["mode"])
    except Exception:
        lines.append("Some system checks unavailable")
    return "\n".join(lines).encode("ascii","replace").decode("ascii")


def save_report(text, name="diagnostic"):
    folder = Path.home()/".local/state/strike-commander-flight-deck"
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    doc = REPORT_TEMPLATE.replace("__REPORT__",base64.b64encode(text.encode("ascii")).decode("ascii"))
    for suffix,body in ((".txt",text),(".html",doc)):
        path = folder/(name+suffix)
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
            f.write(body.encode("utf8"))
        os.replace(f.name,path)
    return path


def show_report(error=None):
    text = report("Launch" if "--play" in sys.argv else "Linux setup",error)
    print("\n"+text+"\n\n"+ISSUE, flush=True)
    try:
        path=save_report(text,"last-error" if error else "system")
        print("Read, copy or photograph your report at",path, flush=True)
        if error and choose("Your report is saved on this device.", [("read","Open report and QR code"),("exit","Close")])!="read":
            return
        subprocess.Popen(["xdg-open",path.as_uri()],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    except Exception:
        print("You can also copy the report from this terminal.",flush=True)
