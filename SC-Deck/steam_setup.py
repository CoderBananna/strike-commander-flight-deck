"""Optional SteamOS integration for the separate Flight Deck shortcut.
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
    require(Path("/proc").is_dir(), "Run on a Linux desktop with Steam closed.")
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


def cloud_layout(text, app, device, expected, record=None, restore=False):
    """Steam Cloud can restore our old keyboard layout while retaining the
    shortcut name. Only change a flat, known Flight Deck template value.
    Preserve personal, workshop and nested bindings, even on repair.
    """
    node = section(text, CONFIG+(app,))
    if not node:
        return text, None
    start,end,_ = node
    binding = re.fullmatch(r'\s*"template"\s*"([^"]+)"\s*',text[start:end],re.I)
    if not binding:
        return text, None
    current = binding[1]
    old_names = {f"SC_Flight_{mode}_controller_{device}.vdf" for mode in ("10","Analogue")}
    previous = (record or {}).get("cloud_original")
    ours = previous in old_names and current == record.get("template") and current in {
        f"SC_Flight_{mode}_controller_{device}.vdf" for mode in ("Joystick","Keyboard")}
    if restore:
        if not ours:
            return text,None
        expected = previous
    elif current not in old_names and not ours:
        return text,None
    return (text[:start+binding.start(1)] + expected + text[start+binding.end(1):],
            previous if previous in old_names else current)


def controller(text, template, remove, app=APP):
    node = section(text, CONFIG)
    require(node, "Unrecognised Steam Input configuration.")
    existing = section(text, CONFIG+(app,))
    if existing:
        if not remove:
            return text, False
        start, end, fields = existing
        if not re.fullmatch(r'\s*"template"\s*'+re.escape(json.dumps(template))+r'\s*',text[start:end],re.I):
            return text, False
        key = re.search(re.escape('"'+app+'"')+r'\s*\{\Z',text[:start],re.I)
        require(key and key.start()>0, "Cannot safely locate template.")
        keypos = key.start()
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
    line = nl.join(['\t"'+app+'"', '\t{', '\t\t"template"\t\t"'+template+'"', '\t}', ''])
    return text[:node[1]]+line+text[node[1]:], True


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url, limit, key=None):
    headers = {"User-Agent": "StrikeCommanderFlightDeck/2.1.4-preview.1"}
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
    import shortcuts
    shortcut_file = conf/"shortcuts.vdf"
    before = {f: read(f) for f in (pad, marker, shortcut_file)}
    old = json.loads(before[marker]) if before[marker] else None
    remove = choice == "remove"
    require(not remove or old, "Flight Deck has no recorded changes for this account.")
    prior = old.get("shortcut") if old else None
    legacy = old and not prior
    script = ROOT/"Flight Deck.sh"
    require(remove or script.is_file(), "Extract the full Steam Deck ZIP and run Setup.sh.")
    changes = {}
    library = ROOT/"Library"
    companion = ROOT/"Asset Studio.sh"
    previous_studio = old.get("studio") if old else None
    if not (legacy and remove):
        vdf = before[shortcut_file]
        # Remove the second entry first. The original game shortcut owns
        # the empty-file marker if we created shortcuts.vdf on this account.
        if remove and previous_studio:
            vdf, _ = shortcuts.update(vdf,companion,previous_studio,True,shortcuts.STUDIO)
        vdf, entry = shortcuts.update(vdf,script,prior,remove,icon=library/"flight-icon.png")
        if not remove:
            require(companion.is_file() and all((library/(app+"-icon.png")).is_file() for app in ("flight","studio")),
                    "Extract the complete kit, including Asset Studio and Library.")
            vdf, studio = shortcuts.update(vdf,companion,previous_studio,False,shortcuts.STUDIO,library/"studio-icon.png")
        changes[shortcut_file] = vdf
    selected = "SC_Flight_"+("Joystick" if choice=="analogue" else "Keyboard")+"_controller_neptune.vdf"
    report = ""
    if legacy:
        # Undo only a previously recorded launch option that still matches.
        before[opts] = read(opts)
        text = (before[opts] or b"").decode("utf-8")
        node = section(text, GAME)
        values = node[2].get("launchoptions", []) if node else []
        if len(values)==1 and values[0][2]==old["value"]:
            changes[opts] = put_setting(text, GAME, "LaunchOptions", old["value"], old["original"])[0].encode()
        elif values:
            report += "Kept your changed launch options on the original game. "
    blank = '"controller_config"\n{\n}\n'
    layout = before[pad].decode("utf-8") if before[pad] is not None else blank
    title = shortcuts.TITLE.lower()
    if old and old.get("cloud_original"):
        if remove:
            layout,_ = cloud_layout(layout,title,"neptune",None,old,restore=True)
    elif old and old["managed"]:
        layout, removed = controller(layout, old["template"], True, APP if legacy else title)
    created = old["padCreated"] if old else before[pad] is None
    art = dict(old["artwork"]) if old else {}
    if not remove:
        require((client/"controller_base/templates"/selected).is_file(), "Run Setup.sh before integrating.")
        layout, prior_name = cloud_layout(layout,title,"neptune",selected,old)
        layout, managed = controller(layout, selected, False, title)
        if not managed and not prior_name:
            report += "Existing custom layout preserved. "
        new_state = dict(shortcut=entry, studio=studio, template=selected, managed=managed, padCreated=created, artwork=art)
        if prior_name:
            new_state["cloud_original"]=prior_name
            report += "Repaired a legacy Flight Deck layout for the built-in controller. "
    # Install sibling device layouts without replacing custom bindings.
    if not remove:new_state["external"]={}
    for model in ("triton","steamcontroller_gordon","xboxone","xbox360","ps4","ps5","switch_pro"):
        mode="Joystick" if choice=="analogue" and model!="steamcontroller_gordon" else "Keyboard"
        template=f"SC_Flight_{mode}_controller_{model}.vdf"
        target=pad.with_name(f"configset_controller_{model}.vdf")
        was=(old or {}).get("external",{}).get(model)
        if remove and not was:continue
        if not remove and not (client/"controller_base/templates"/template).is_file():continue
        before[target]=read(target)
        data=before[target].decode("utf-8") if before[target] is not None else blank
        original=(was or {}).get("cloud_original")
        if original:
            if remove:data,_=cloud_layout(data,title,model,None,was,restore=True)
        elif was:data,_=controller(data,was["template"],True,title)
        owned=was["created"] if was else before[target] is None
        if not remove:
            data,prior_name=cloud_layout(data,title,model,template,was)
            data,managed_extra=controller(data,template,False,title)
            if managed_extra:new_state["external"][model]=dict(template=template,created=owned)
            elif prior_name:new_state["external"][model]=dict(template=template,created=owned,cloud_original=prior_name)
        changes[target]=None if remove and owned and data==blank else data.encode("utf-8")
    changes[pad] = None if remove and created and layout==blank else layout.encode("utf-8")
    grid = conf/"grid"
    for name, expected in list(art.items()):
        require(re.fullmatch(r"[0-9]+(?:p|_hero|_logo)?[.](?:jpg|png|jpeg|webp|gif)", name), "Unexpected artwork name.")
        path = grid/name
        data = read(path)
        if not data or hashlib.sha256(data).hexdigest()!=expected:
            del art[name]
        elif remove or legacy:
            before[path]=data
            changes[path]=None
            del art[name]
    if not remove:
        # Offline artwork for each entry. Only replace a managed fallback
        # from the original game cache. Keep changed and community images.
        for app, record in (("studio",studio),("flight",entry)):
            for i,(suffix, item) in enumerate(zip(SUFFIXES,("portrait","header","hero","logo"))):
                stem = str(record["id"])+suffix
                existing = [grid/(stem+ext) for ext in (".jpg",".png",".jpeg",".webp",".gif")
                            if os.path.lexists(grid/(stem+ext))]
                if existing:
                    if len(existing)!=1 or existing[0].name not in art or app!="flight":continue
                    cached = client/"appcache/librarycache"/(APP+{"":"_header","p":"_library_600x900","_hero":"_library_hero","_logo":"_logo"}[suffix]+existing[0].suffix)
                    if not cached.is_file() or cached.stat().st_size>12000000 or read(cached)!=read(existing[0]):continue
                result = None
                if key and app=="flight":
                    try:result=artwork(key,i)
                    except (OSError,TypeError,KeyError,ValueError,AttributeError):
                        report += "SteamGridDB unavailable. "
                        key=""
                if result:
                    ext,data=result
                else:
                    ext = ".jpg" if (app,item)==("flight","hero") else ".png"
                    data = read(library/(app+"-"+item+ext))
                    require(data and data.startswith(b"\xff\xd8" if ext==".jpg" else b"\x89PNG"),"Missing library artwork. Extract the full kit.")
                path=grid/(stem+ext)
                for old_path in existing:
                    before[old_path]=read(old_path)
                    if old_path!=path:
                        changes[old_path]=None
                        del art[old_path.name]
                before.setdefault(path,None)
                changes[path]=data
                art[path.name]=hashlib.sha256(data).hexdigest()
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
    if remove:
        return report+"Removed Flight Deck integration."
    return report+("In Steam, open Library → Non-Steam and launch\n"+shortcuts.TITLE+
                   "\nOpen "+shortcuts.STUDIO+" for the browser tools."
                   "\nLeave forced compatibility off for this shortcut.\n\n"
                   "The regular Strike Commander entry runs the original\n"
                   "game without the Flight Deck fixes.")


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
