"""Optional SteamOS integration for the existing Strike Commander app.
Use only in Desktop Mode with Steam fully closed. No Steam credentials are used.
"""
from pathlib import Path
import argparse
import getpass
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from urllib import request, parse

ROOT = Path(__file__).resolve().parent
APP = "3067110"
CONTROL = "controller_neptune"
GAME = ("UserLocalConfigStore", "Software", "Valve", "Steam", "apps", APP)
CONFIG = ("controller_config",)
SUFFIXES = ("p", "", "_hero", "_logo")
TYPES = ("grids", "grids", "heroes", "logos")
DIMS = ("600x900", "920x430,460x215", "", "")


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def offline():
    require(Path("/proc").is_dir(), "Run on SteamOS in Desktop Mode.")
    for path in Path("/proc").glob("[0-9]*/comm"):
        try:
            if path.read_text().strip() == "steam":
                raise ValueError("Exit Steam completely and try again.")
        except (OSError, UnicodeError):
            pass


def section(text, names):
    """Locate just the requested VDF object. Keep all unrelated bytes and ordering."""
    path, found = [], []
    target = tuple(k.lower() for k in names)
    key = None
    start = None
    entries = {}
    for m in re.finditer(r'//[^\n]*|"(?:[^"\\]|\\.)*"|[{}]|\S+', text):
        t = m.group()
        if t.startswith("//") or t == "\ufeff":
            continue
        if t == "{":
            require(key, "Unexpected opening brace in Steam settings.")
            path.append(key[0])
            if tuple(path) == target:
                start, entries = m.end(), {}
            key = None
        elif t == "}":
            require(key is None and path, "Incomplete Steam settings.")
            if tuple(path) == target:
                found.append((start, m.start(), entries))
            path.pop()
        else:
            require(t.startswith('"') and t.endswith('"'), "Unrecognised Steam settings format.")
            if key is None:
                key = (t[1:-1].lower(), m.start())
            else:
                if tuple(path) == target:
                    entries.setdefault(key[0], []).append((key[1], m.end(), t))
                key = None
    require(not path and key is None and len(found) <= 1, "Ambiguous Steam settings.")
    return found[0] if found else None


def put_setting(text, names, field, value, original=None):
    node = section(text, names)
    require(node, "Run the original game in Steam once, then exit Steam.")
    start, end, values = node
    old = values.get(field.lower(), [])
    require(len(old) <= 1, "Duplicate Steam setting.")
    if old:
        begin, finish, data = old[0]
        if original is not None:
            require(data == value, "Your Steam setting changed. Kept the current value.")
            insert = original
            if not insert and not text[text.rfind('\n', 0, begin)+1:begin].strip():
                begin = text.rfind('\n', 0, begin)+1
                if text[finish:finish+2] == '\r\n':
                    finish += 2
                elif text[finish:finish+1] == '\n':
                    finish += 1
            return text[:begin]+insert+text[finish:], None
        require(data == '""' or data == value, "Custom Steam launch options found. Kept them unchanged. Use manual setup or clear the options first.")
        return text[:begin]+'"'+field+'"\t\t'+value+text[finish:], text[begin:finish]
    if original is not None:
        return text, None
    nl = "\r\n" if "\r\n" in text else "\n"
    return text[:start]+nl+'\t'*len(names)+'"'+field+'"\t\t'+value+text[start:], ""


def controller(text, template, remove):
    node = section(text, CONFIG)
    require(node, "Unrecognised Steam Input configuration.")
    existing = section(text, CONFIG+(APP,))
    if existing:
        if not remove:
            return text, False
        start, end, fields = existing
        if len(fields) != 1 or len(fields.get('template', [])) != 1 or fields['template'][0][2] != json.dumps(template):
            return text, False
        keypos = text.rfind('"'+APP+'"', 0, start)
        require(keypos > 0, "Cannot safely locate template.")
        end += 1
        if text[keypos-1:keypos] == '\t':
            keypos -= 1
        if text[end:end+2] == '\r\n':
            end += 2
        elif text[end:end+1] == '\n':
            end += 1
        return text[:keypos]+text[end:], True
    if remove:
        return text, False
    nl = "\r\n" if "\r\n" in text else "\n"
    line = nl.join(['\t"'+APP+'"', '\t{', '\t\t"template"\t\t"'+template+'"', '\t}', ''])
    return text[:node[1]]+line+text[node[1]:], True


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url, limit, key=None):
    headers = {"User-Agent": "StrikeCommanderFlightDeck/1.6.0"}
    if key:
        headers["Authorization"] = "Bearer "+key
    with request.build_opener(NoRedirect).open(request.Request(url, headers=headers), timeout=7) as r:
        data = r.read(limit+1)
        require(len(data) <= limit, "Image too large")
        return data


def artwork(key, index):
    query = "types=static&nsfw=false&humor=false"
    if DIMS[index]:
        query += "&dimensions="+DIMS[index]
    url = "https://www.steamgriddb.com/api/v2/"+TYPES[index]+"/game/5247485?"+query
    for item in json.loads(fetch(url, 1500000, key))["data"][:4]:
        addr = item.get("url", "")
        u = parse.urlparse(addr)
        if item.get("nsfw") or item.get("humor") or u.scheme != "https" or not u.netloc.endswith(".steamgriddb.com") or "@" in u.netloc:
            continue
        if not u.path.endswith((".jpg", ".png", ".jpeg")):
            continue
        data = fetch(addr, 12000000)
        if data.startswith(b'\x89PNG\r\n\x1a\n') and data.endswith(b'IEND\xaeB\x60\x82'):
            return ".png", data
        if data.startswith(b'\xff\xd8\xff') and data.endswith(b'\xff\xd9'):
            return ".jpg", data
    return None


def read(p):
    require(not p.is_symlink() and not p.parent.is_symlink(), "Unexpected link at "+str(p))
    return p.read_bytes() if p.exists() else None


def replace(p, old, data):
    require(read(p) == old, "Steam changed files. Please retry after closing Steam.")
    if data is None:
        p.unlink()
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        temp = Path(f.name)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    try:
        require(read(p) == old, "Steam settings changed during setup.")
        os.replace(temp, p)
    finally:
        if temp.exists():
            temp.unlink()


def configure(client, user, state, choice, key="", guard=offline):
    guard()
    require(user.isdigit() and int(user)>0, "Choose a Steam account.")
    conf = client/"userdata"/user/"config"
    opts = conf/"localconfig.vdf"
    pad = client/"steamapps/common/Steam Controller Configs"/user/"config/configset_controller_neptune.vdf"
    state = state/user
    marker = state/"installed.json"
    before = {f: read(f) for f in (opts, pad, marker)}
    old = json.loads(before[marker]) if before[marker] else None
    remove = choice == "remove"
    require(before[opts], "Run Strike Commander once using Steam first.")
    require(not remove or old, "Flight Deck has no recorded changes for this account.")
    val = json.dumps("python3 -I "+shlex.quote(str(ROOT/"flight.py"))+" play %command%", ensure_ascii=False)
    selected = "SC_Flight_"+("Joystick" if choice=="analogue" else "Keyboard")+"_controller_neptune.vdf"
    current = before[opts].decode("utf-8")
    if old:
        new, unused = put_setting(current, GAME, "LaunchOptions", old["value"], old["original"])
    else:
        new = current
    if not remove:
        new, original = put_setting(new, GAME, "LaunchOptions", val)
        require((client/"controller_base/templates"/selected).is_file(), "Run Setup.sh before integrating.")
    new_state = dict(value=val, original=None if remove else original, template=selected, managed=False,
                     padCreated=old['padCreated'] if old else before[pad] is None,
                     artwork=dict(old["artwork"]) if old else {})
    changes = {opts:new.encode("utf-8")}
    blank = '"controller_config"\n{\n}\n'
    layout = before[pad].decode("utf-8") if before[pad] is not None else blank
    if old and old["managed"]:
        layout, removed = controller(layout, old["template"], True)
    if not remove:
        layout, new_state["managed"] = controller(layout, selected, False)
    changes[pad] = None if remove and new_state["padCreated"] and layout==blank else layout.encode("utf-8")
    report = "Existing custom layout preserved. " if not remove and not new_state['managed'] else ""
    for i,suffix in enumerate(SUFFIXES):
        stem = APP+suffix
        existing = [conf/"grid"/(stem+ext) for ext in (".jpg",".png",".jpeg",".webp",".gif")]
        if remove:
            for p in existing:
                if p.name in old["artwork"]:
                    data=read(p)
                    if data and hashlib.sha256(data).hexdigest()==old["artwork"][p.name]:
                        before[p]=data
                        changes[p]=None
        elif key and not any(p.exists() for p in existing):
            try:
                art=artwork(key,i)
            except (OSError,TypeError,KeyError,ValueError,AttributeError):
                report += "SteamGridDB unavailable. Kept Steam artwork. "
                break
            if art:
                ext,data=art
                p=conf/"grid"/(stem+ext)
                before[p]=None
                changes[p]=data
                new_state['artwork'][p.name]=hashlib.sha256(data).hexdigest()
    changes[marker]=None if remove else json.dumps(new_state,sort_keys=True).encode()
    changed=[p for p in changes if before[p]!=changes[p]]
    if changed:
        backup=state/str(time.time_ns())
        backup.mkdir(mode=0o700,parents=True)
        for p in changed:
            if before[p] is not None:
                (backup/p.name).write_bytes(before[p])
        done=[]
        try:
            for p in changed:
                guard()
                replace(p,before[p],changes[p])
                done.append(p)
                require(read(p)==changes[p],"Steam settings did not verify.")
        except Exception:
            for p in reversed(done):
                replace(p,changes[p],before[p])
            raise
    return report+("Removed Flight Deck launch settings." if remove else "Flight Deck is ready in Strike Commander.")+" Restart Steam."


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("choice",choices=("digital","analogue","remove"))
    parser.add_argument("--steam",type=Path)
    parser.add_argument("--user")
    parser.add_argument("--art",action="store_true")
    args=parser.parse_args()
    offline()
    from flight import clients
    client = args.steam or next((p for p in clients() if (p/"userdata").is_dir()),None)
    require(client,"Steam not found.")
    client=client.resolve()
    gui=bool(shutil.which('kdialog') and (os.getenv('DISPLAY') or os.getenv('WAYLAND_DISPLAY')))
    users=[p.name for p in (client/"userdata").iterdir() if p.name.isdigit() and int(p.name)>0 and (p/"config/localconfig.vdf").is_file()]
    uid=args.user or (users[0] if len(users)==1 else "")
    if not uid and users and gui:
        pick=subprocess.run(["kdialog","--menu","Select your Steam account"]+[x for u in users for x in (u,u)],capture_output=True,text=True)
        if pick.returncode:
            return
        uid=pick.stdout.strip()
    require(uid in users,"Choose your Steam account with --user ACCOUNT_NUMBER.")
    key=""
    if args.art and args.choice!="remove":
        if gui:
            q=subprocess.run(["kdialog","--password","Optional SteamGridDB API key for Strike Commander artwork. Leave blank for Steam art."],capture_output=True,text=True)
            if q.returncode: return
            key=q.stdout.strip()
        else:
            key=getpass.getpass("Optional SteamGridDB API key, or press Enter for Steam art. ").strip()
    print(configure(client, uid, Path.home()/".local/state/strike-commander-flight-deck", args.choice, key))


if __name__=="__main__":
    sys.path.insert(0,str(ROOT))
    try:
        main()
    except (ValueError,OSError,KeyError) as ex:
        sys.exit(str(ex))
