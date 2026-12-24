#!/usr/bin/env python3
"""Flight Deck portable. Python 3.8+, standard library only. No client edits on launch."""
import argparse
import json
import base64
import hashlib
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
PROFILE = ROOT / "profile"
STOCK = "883270cd0038fe571376202233b8abf5efb77889e27f4f0caf97dfab7e529cb5"
FINAL = "a29d8fbcac61436eb4b67b430886122db74cb63568790f99aa4b49d0c05d7c7f"
RAW = "f917f6b79a906fbf187155eaa906f5cb5818551bab2c50c771f2f3ebf3eeab5e"
COOKED = "bcdbf5aae1bf1cb29c84434b3fb5fa7f8f6304bc6c2a02293638938ef820852d"
CD = "c16e55df4680367579c901d0e39180fa8e0b6dc5763e2a45f6c929e5d8b31365"
HARD = "53ce4b9ad861f50fe16b90a014995f5fba268ea622f29225b1d0c92da34189ec"
BASE = ("SCCD.EXE JEMM.OVL LILTRE.TRE MENU.EXE OPTTEST.EXE TOPTTST1.EXE "
        "SC.CFG SCTO1.CFG DOSBOX/DOSBox.exe DOSBOX/SDL.dll DOSBOX/SDL_net.dll").split()
EXTRA = "F1.DAT INSTALL.EXE MAURITAN.PAK MKTERR.EXE OPTDFLT.CFG OPTIONS.CFG README.TXT".split()
TEMPLATES = ("neptune", "triton", "xboxone", "xbox360", "ps4", "ps5", "switch_pro", "steamcontroller_gordon")
TEMPLATE_FILES = ["SC_Flight_Keyboard_controller_"+m+".vdf" for m in TEMPLATES] + [
    "SC_Flight_Joystick_controller_"+m+".vdf" for m in TEMPLATES[:-1]]
SUPPORT = ("DECK.COM","STICK.COM","ROUTE.COM","FLIGHT.BAT")
OLD = {
    "DECK.COM":"edfa41f77999f13f214f301a9eb0f54b03540677f9ac4298c28b9139e25a490f",
    "FLIGHT.BAT":"05403e9f01efd94d1de206b214b12c7d0b69fa5f630839ea64cefd323c3dcc50",
    "DOSBOX/dosbox.conf":"8b5799d7f7bc817a837fac6507798488c5e92acd4e23f9819c5c5ea06e807e5f"
}
class Issue(Exception):
    pass

def require(test, why):
    if not test:
        raise Issue(why)

def digest(file):
    sha = hashlib.sha256()
    with file.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()

def match(base, part):
    for name in part.split("/"):
        sub = base / name
        if not sub.exists() and base.is_dir():
            sub = next((p for p in base.iterdir() if p.name.lower() == name.lower()), sub)
        base = sub
    return base

def clients():
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                yield Path(winreg.QueryValueEx(key, "SteamPath")[0])
        except OSError:
            pass
        yield Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Steam"
    else:
        # The installer and the in-game Proton selector must see the same client.
        # -I leaves the kit out of sys.path when this file runs directly.
        if str(ROOT) not in sys.path:
            sys.path.insert(0,str(ROOT))
        from steam_paths import linux_clients
        yield from linux_clients(Path.home())

def libraries(root):
    if str(ROOT) not in sys.path:
        sys.path.insert(0,str(ROOT))
    from steam_paths import library_paths
    yield from library_paths(root)

def detect(root=None):
    if str(ROOT) not in sys.path:
        sys.path.insert(0,str(ROOT))
    from steam_paths import installed_game
    for steam in [root] if root else clients():
        game = installed_game(steam)
        if game:
            return game
    raise Issue('Game not found. Run setup with --game "/path/to/Strike Commander".')

def patch(exe):
    b = bytearray(exe.read_bytes())
    require(hashlib.sha256(b).hexdigest() == STOCK, "Need the original unmodified CD STRIKE.EXE.")
    j = 62
    for i in range(62, 62+7524*4, 4):
        off, seg = struct.unpack_from("<HH", b, i)
        k = 0x8200 + off + 16*seg
        if k in (0x41e54,0x46ed8,0x48274,0x48a82,0x48b55,0xe27f):
            continue
        word = struct.unpack_from("<H", b, k)[0]
        struct.pack_into("<H", b, k, (word + 160) & 65535)
        struct.pack_into("<HH", b, j, off, seg + 160)
        j += 4
    require(j == 0x75b6, "Bad relocation count.")
    d = (ROOT / "changes.bin").read_bytes()
    pos = 0
    while pos < len(d):
        require(pos+6 <= len(d), "Truncated patch.")
        start, n = struct.unpack_from("<IH", d, pos)
        pos += 6
        require(pos+n <= len(d) and start+n <= len(b), "Invalid patch range.")
        for idx in range(n):
            b[start+idx] ^= d[pos+idx]
        pos += n
    require(hashlib.sha256(b).hexdigest() == FINAL, "Patched EXE did not verify.")
    return b

def discs(src, dest):
    for name in "SC.dat SC.iso game.gog game.dat STRIKE.iso SC.bin".split():
        f = match(src, name)
        if f.is_file() and f.stat().st_size in (197502144,171974656):
            kind = digest(f)
            if kind in (RAW, COOKED):
                break
    else:
        raise Issue("The original Steam-compatible CD data track was not found.")
    if kind == RAW:
        data = bytearray()
        with f.open("rb") as raw:
            for _ in range(83972):
                s = raw.read(2352)
                require(len(s)==2352 and s[15]==1, "Bad CD sector.")
                data.extend(s[16:2064])
    else:
        data = bytearray(f.read_bytes())
    require(hashlib.sha256(data).hexdigest() == COOKED, "CD track did not verify.")
    for i in range(9):
        k = 6189103+i*62
        data[k+8:k+16] = data[k:k+8]
        data[k:k+8] = bytes(8)
        if i in (7,8):
            (dest / ("CD.ISO" if i == 7 else "FLOPPY.ISO")).write_bytes(data)

def saves(src, stage):
    # First build only. Overlay slots take precedence over matching base slots.
    for d in (src, match(src, "cloud_saves")):
        if not d.is_dir():
            continue
        for p in d.iterdir():
            name = p.name.upper()
            if p.is_file() and not p.is_symlink() and (p.suffix.upper() in (".SAV",".TO1")
                    or name in ("GENSAVE.TMP","TMPSAV.TMP","MISN2OP.IFF","OP2MISN.IFF")):
                shutil.copyfile(p, stage / name)


# A practice launch uses its own working directory and only the game's inventory interface.
MISSIONS = json.loads((ROOT/'Missions.json').read_text('ascii'))
SORTIES = tuple(m['code'] for m in MISSIONS)
TEST5 = {"DECK.COM":"ce30231a0ee9863103d574cf964eb2ad8eb50a0035157280924c036118a77c90"}
TEST6 = {"DECK.COM":"5d15c22935e0b54749e4d94dbf19b49c3f243dca7a43ef31eaa409e56ba79edd"}
TEST11 = {"DECK.COM":"a64ab72150422eb4818e9b775a6d2a3a0b5f25e23e9c116f32738ab83906f8ee"}
TEST10 = {"DECK.COM":"15a22dffe21647983ff8b34092aaac191993a35e07865e82333977bf2a47858d"}
TEST9 = {"DECK.COM":"3ffa4e3078c14e59189e4301ecd3a6e27c6e31783e876d9036c9f2de48e76ad2"}
TEST8 = {"DECK.COM":"c308371e85daa3ebfd8939c3f921b0fd481de52e800c1398cd6ece9bad978bd6"}
TEST8_EARLY = {"DECK.COM":"cabca4c481edb388742bb6888ee89a52299b0fd414f5d6e0835272374d1b06fe"}
TEST7 = {"DECK.COM":"e9a72c589caaf32f336eb3bed251322547a16475d5ea3226bbb596cfe7381322"}
TEST4 = {"DECK.COM":"90b66d91609c9bf7a293516e67d2fac2fcd84b8a9e971013d44ef96b74ae1df3"}
TEST3 = {"DECK.COM":"2bdf74ab0fe04f2ed1740663758097f606780bd7a3f9ff3aba43d1ecdd0dc01e"}
TEST2 = {"DECK.COM":"7b124a798a7a007ec898426f240b536e6f9d2fae8c2d5870884b6bdd05a431de"}
TEST1 = {"DECK.COM":"663028009b0ca4f4068079a907c4dd5a1b36894eae859d7a6b245e348e7c6d48"}
PREVIEW214 = {"DECK.COM":"333982e94c052912aa5b014984327f977d7d2b16747352fb36017f9936aef02a"}
PREV213 = {"DECK.COM":"011d7fabbe50a68f030f9e4cf1dc726e4a2555e02061b9154531d24aedc29d78"}
PREV212 = {"DECK.COM":"0f0ee7f8b94bbb7bd51492ede6d0570b7b27268315f9e6c737f3f696ba82badc"}
PREV211 = {"DECK.COM":"b4d89679cf5ee45490818cda06944c511c896b1989b765ea783d95aaa28a999d",
           "DOSBOX/SDL.dll":"90c3151c62e8d241837effc02f6671911ca51f19bfa739d4c29e25d81a1381a6"}
PREV210 = {"DECK.COM":"62539f84312e45298985da4078dc586f728fb14b86f9128832ae9cb2caef8586",
           "DOSBOX/SDL.dll":"ff8805dab372b7cb053970c016c60129122879bdf49bb613d8b5a7e38c9c1f53"}
PREV205 = {'DECK.COM': '53f57c8f43890e1bf1251f244c8ed2d729c64d5e9f0263cf40e430830b141e95', 'DOSBOX/SDL.dll': 'e5fcfbb787c4c4750d6e8cb8d034a4943f61d0664eb000c15235d1c8fc7b07dc'}
PREV204 = {"DECK.COM":"5f4ff418cef63a7fa65888412ff11eb086c9046727c8866badd2c24c002c1084"}
PREV203 = {"DECK.COM":"61ab5043215077b2ffe2bb3b4e70c32eb8d5ea0de8f26883cedb3ebffa266a88"}
PREV202 = {"DECK.COM":"929e6bfe019ef90441c3885e310db2d3002fd4d214fb7cc44f5004a5148ffedd"}
PREV201 = {"DECK.COM":"c304a47d01e42e45ce7b2fec365b6959076ef83b230519ad94b13134fb35222c"}
PREV200 = {"DECK.COM":"58bb319c23cbce3064da4bf844bb4e9f49bb7c5a6175b84f5eae6861a320d373"}
PREV173 = {"DECK.COM":"bb3b552cd1ab28de99efa01a06c433aaa1c87922347d818a357ae2fd492badce"}
PREV172 = {"DECK.COM":"1eee9b9b456116a284520f4f189c2d49a434c8017a96cf0185e244f1f60e7a63"}
PREV171 = {"DECK.COM":"49d3a0181f736395a581adfa22aeadde8fe32a8dc9a0913d17c6f5596499672e"}
PREV170 = {"DECK.COM":"2063de437e720220b674bd1840a9bd527ba9e788b6f532213fa5e2fbf682d9c5"}
PREV162 = {'DECK.COM': '5e99f1774021fe60c65d87587315e0304f321869f6426998c9dff823421a6cec', 'FLIGHT.BAT': 'a0ef83c697658af360e8397ab99cc05631e2704ea10fe097f29fa422df255e75'}
PREV161 = {"DECK.COM":"14f6cc139f2d381dec573932119e3d7db32b4e4c05fb59d91460d8e3a3422821"}
PREV160 = {"DECK.COM":"a07188d9a467ff757c966f09e6558d2e1cc6d78c4f7f55e2b438255123a7c415"}
PREV150 = {"DECK.COM":"edad06ba0575ec0101732f15224882c7658c847118c834d5be7d1a3d9fda1c6d"}
PREV144 = {'DECK.COM': '0595b0b4f2aca52ac5b7e28367357b774409696de8f7250bf986b0f7a4b019b8', 'ROUTE.COM': '46508cb2ac6905e5fe2816a899a9f348ba4b3fff4bf475a967ec9a6a1894e24d', 'FLIGHT.BAT': '21cd6037fcad1c9380923408df8fcb4e2081c8c570542592cc8e3610c81073bb'}
PREV142 = {
    "FLIGHT.BAT":"edef747f990ea8042d3bb05f79c66c64b0c1bb7a10fd6f7e8cb2cf019dcda805",
    "DECK.COM":"1924b7cde18430e871a7ba4b2fe7cd05abb1e394777b4d644fdcd4516fff5ee1",
    "STICK.COM":"93e62394383df96dd56314a7bab87f3abc80ff5c7449843030469e2f2985030b",
    "DOSBOX/SDL.dll":"69037ebc43755296c0cc292d57d560028d7f2265f7b86ca84e714835c19bbd58"
}
PREV140 = {"DECK.COM":"e49d9017034f4de8ca809592f0fcfaa5c3ea70ef24370f7599a48844d3f22d8e"}
PREV13 = {"DECK.COM":"8d2ef0adb8fcd9159e102a062a08f46fd5a8e83847ff5d3f3841c501e62cb230"}
PREVIEW12 = {"DECK.COM":"f4a90a132135caff3665ac60f10081748b8a816bd3a5f6a3994bc6d7a796d02f"}
PREV11 = {'DECK.COM':'f20c727c8fa851b37a816c7f86e11f0bab0a84c9bef8d028e17bac986d4ecf4b',
          'FLIGHT.BAT':'0848da504a725b04de1f92cc28a4270825e54259061bda480184dd7923ede51b'}
THASH='b7735d241116d87e3c46fe539faed4200a28e8f267e93e197db2869da8721cbe'
def new_files(p):
    require(digest(p/'SCCD.EXE')=='5dbfe18c528f51b9b1b0c989c1578cb297ba56c64038be7ca9d903dd88e93d01','Unknown CD loader.')
    stock=bytearray((p/'SCCD.EXE').read_bytes())
    turn=bytearray((p/'STRIKE.EXE').read_bytes())
    d=(ROOT/'moves.bin').read_bytes()
    i=0
    while i<len(d):
        start,n=struct.unpack_from('<IH',d,i)
        i+=6
        require(i+n<=len(d) and start+n<=len(turn),'Invalid pilot data.')
        for j in range(n):
            turn[start+j]^=d[i+j]
        i+=n
    require(hashlib.sha256(turn).hexdigest()==THASH, 'Pilot code failed verification.')
    def loader(experiment,practice):
        v=stock.copy()
        if experiment:v[0x1096:0x10a0]=b'turn12.exe'
        if practice:
            v[0x9c8:0x9cb]=b'\xe9\xfd\x00'
            v[0xad7:0xad9]=b'\xd2\x01'
        return bytes(v)
    folder=p/'DRILL12'
    require(not folder.is_symlink() and (not folder.exists() or (folder/'FD12.TAG').is_file()),'Unexpected practice directory.')
    data={p/'AI12.EXE': loader(True,False),p/'TURN12.EXE':turn,
          folder/'FD12.TAG':b'Flight Deck practice',folder/'SORTIE.EXE':loader(False,True),
          folder/'AI12.EXE':loader(True,True),folder/'TURN12.EXE':turn}
    for f in ('SC.CFG','JEMM.OVL','LILTRE.TRE','SCTO1.CFG','OPTDFLT.CFG','F1.DAT','STRIKE.EXE'):
        if (p/f).is_file():
            data[folder/f]=(p/f).read_bytes()
    with (p/'CD.ISO').open('rb') as f:
        for m in MISSIONS:
            require(re.fullmatch(r'[A-Z0-9]{2,3}',m['code']) and re.fullmatch(r'[A-Z0-9]{1,8}\.PAK',m['pack']),'Invalid mission record.')
            data[folder/(m['code']+'.INV')]=base64.b64decode(m['stores'],validate=True)
            if folder/m['pack'] not in data:
                f.seek(m['offset'])
                data[folder/m['pack']]=f.read(m['length'])
                require(len(data[folder/m['pack']])==m['length'],'Terrain read failed.')
    return data
def install_missions(p):
    data=new_files(p)
    # A forced exit during a Tactical Operations sortie can leave the temporary
    # copy set to the expansion. Only restore that exact, recognised config.
    cfg=p/'DRILL12'/'SC.CFG'
    other=p/'DRILL12'/'SCTO1.CFG'
    if (cfg in data and other in data and cfg.is_file() and not cfg.is_symlink()
            and cfg.read_bytes()==data[other] and data[other]!=data[cfg]):
        cfg.write_bytes(data[cfg])
    for path,b in data.items():
        require(not path.is_symlink() and (not path.exists() or path.read_bytes()==b),'Preserving unexpected file '+path.name)
    for path,b in data.items():
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            with path.open('xb') as out:out.write(b)
def open_manual():
    import webbrowser
    uri=(ROOT/'Manual.html').resolve().as_uri()
    if os.name=='posix':
        subprocess.run(['xdg-open',uri],check=True)
    else:
        require(webbrowser.open(uri),'Open Manual.html in your browser.')

def flight_card(report):
    fields=report.split(":")
    if len(fields)!=6:return ""
    port,vid,pid,kind,x,y=map(int,fields)
    if kind:return ("","extreme","t16000","hotasx","generic")[kind]
    # Steam often exposes the built-in pad as a virtual 360 controller.
    if (vid,pid)==(0x45e,0x28e):return ""
    return {(0x54c,0x5c4):"ps4",(0x54c,0x9cc):"ps4",(0x54c,0xce6):"ps5",
            (0x54c,0xdf2):"ps5",(0x57e,0x2009):"switch_pro",
            (0x28de,0x1205):"neptune"}.get((vid,pid),"xboxone" if vid==0x45e else "")

def open_controls(printing=False,page=0,card=""):
    import webbrowser
    sys.path.insert(0,str(ROOT))
    from operations import device
    uri=(ROOT/'Controls.html').resolve().as_uri()+'?device='+(card or device())+('#print'+str(page) if printing else '')
    if os.name=='posix':
        subprocess.run(['xdg-open',uri],check=True)
    else:
        require(webbrowser.open(uri),'Open Controls.html in your browser.')


def portable_driver():
    # Install only inside the private DOSBox copy. A direct Proton shortcut
    # gets the same zero centre, zone and pitch limits as flight.py play.
    base=ROOT/"Steering"
    if not base.exists() and (ROOT.parent/"Build/PortableSteering").is_dir():
        base=ROOT.parent/"Build/PortableSteering"
    driver=base/"SDL.dll"
    require(driver.is_file() and not driver.is_symlink() and
            digest(driver)=="c3183f8aee9cc7eeddd03d33b3b64802a0f4ab3bed925b912fe7df7726b2b843",
            "Missing or changed portable joystick driver. Extract the complete Steam Deck release.")
    return driver

def verify(p, deep=True):
    require(p.is_dir() and not p.is_symlink() and (p / "BUILD.TXT").is_file()
            and (p/"BUILD.TXT").read_text("ascii").strip()==FINAL, "Unknown profile. Back it up and move it aside first.")
    for f in BASE + ["OPTIONS.CFG","DOSBOX/dosbox.conf"]:
        require((p/f).is_file(), "Profile is missing "+f)
    require(digest(p/"STRIKE.EXE")==FINAL, "Profile executable changed. Back up your profile.")
    for file, val in [("CD.ISO",CD),("FLOPPY.ISO",HARD)]:
        require((p/file).stat().st_size==171974656 and (not deep or digest(p/file)==val), "Damaged disc "+file)
    require(digest(p/'TURN12.EXE')==THASH and digest(p/'DRILL12/TURN12.EXE')==THASH,'Check the practice files with setup.')
    if deep:
        for path,b in new_files(p).items():
            require(path.read_bytes()==b,'Practice verification failed in '+path.name)
    require(digest(p/"DOSBOX/SDL.dll")==digest(portable_driver()),"Steering driver mismatch. Run Setup.sh.")
    for file in SUPPORT:
        require(digest(p/file)==digest(ROOT/file), "Menu version mismatch. Keep your saves and use a fresh folder.")

def config(base=".."):
    require(base.isascii() and len(base)<135 and not re.search(r'["%\r\n&<>|^]',base),
            "Use a short plain folder name such as /home/deck/SC-Deck.")
    return ("""[sdl]
fullscreen=true
fullresolution=desktop
output=opengl
autolock=true
waitonerror=false
usescancodes=true
mapperfile=deck11.map
[dosbox]
machine=svga_s3
memsize=16
[render]
frameskip=0
aspect=true
scaler=normal2x
[cpu]
core=auto
cputype=auto
cycles=fixed 26500
[sblaster]
sbtype=sb16
sbbase=220
irq=5
dma=1
hdma=5
[midi]
mididevice=default
[joystick]
joysticktype=2axis
timed=false
autofire=false
swap34=false
buttonwrap=false
[dos]
keyboardlayout=none
[ipx]
ipx=false
[autoexec]
@echo off
mount c "%s"
c:
flight.bat
exit
""" % base).replace("\n","\r\n").encode("ascii")

def update(p):
    # Update only official portable menu files and configuration, never the pilot.
    require(not p.is_symlink() and not (p/"DOSBOX").is_symlink() and
            (p/"BUILD.TXT").is_file() and (p/"BUILD.TXT").read_text("ascii").strip()==FINAL
            and digest(p/"STRIKE.EXE")==FINAL, "Unknown profile. Back it up before updating.")
    planned = {f:(ROOT/f).read_bytes() for f in SUPPORT}
    planned["DOSBOX/dosbox.conf"]=config()
    planned["DOSBOX/SDL.dll"]=portable_driver().read_bytes()
    previous_config = hashlib.sha256(config().replace(b"output=opengl",b"output=overlay")).hexdigest()
    prior = (OLD,PREV11,PREVIEW12,PREV13,PREV140,PREV142,PREV144,PREV150,PREV160,PREV161,PREV162,PREV170,PREV171,PREV172,PREV173,PREV200,PREV201,PREV202,PREV203,PREV204,PREV205,PREV210,PREV211,PREV212,PREV213,PREVIEW214,TEST1,TEST2,TEST3,TEST4,TEST5,TEST6,TEST7,TEST8,TEST8_EARLY,TEST9,TEST10,TEST11,{"DOSBOX/dosbox.conf":previous_config})
    changes=[]
    for f,data in planned.items():
        file=p/f
        require(not file.is_symlink(), "Unexpected link at "+f)
        if file.is_file():
            if file.read_bytes()==data:
                continue
            require(digest(file) in {version.get(f) for version in prior},
                    "Preserving custom "+f+". Use a new folder or restore the stock file.")
        else:
            require(f in ("STICK.COM","ROUTE.COM") and not file.exists(), "Missing profile file "+f)
        changes.append((file,data))
    if changes:
        require(not (p/"FDJOY.BAK").exists(), "Exit the game normally before updating the menu.")
        require(digest(p/'CD.ISO')==CD and digest(p/'FLOPPY.ISO')==HARD,'Disc check failed.')
        install_missions(p)
        for file,data in changes:
            with tempfile.NamedTemporaryFile(dir=file.parent,delete=False) as temp:
                temp.write(data)
            os.replace(temp.name,file)
        print("Updated portable menu and controls. Your pilot is unchanged.")

def setup(src=None, steam=None, fresh=False, saves_from=None):
    if PROFILE.exists():
        require(not saves_from and not fresh, "Profile already exists. To initialise different saves use a fresh kit folder.")
        update(PROFILE)
        install_missions(PROFILE)
        verify(PROFILE)
        print("Existing profile verified. Saves and preferences retained.")
        return
    src = src.resolve() if src else detect(steam)
    require(src.is_dir() and src != PROFILE and src not in PROFILE.parents and PROFILE not in src.parents,
            "Keep this kit outside the game folder.")
    print("Reading", src, flush=True)
    exe = match(src, "STRIKE.EXE")
    require(exe.is_file() and exe.stat().st_size == 745920, "Select the original game folder with STRIKE.EXE.")
    if saves_from is not None:
        require(saves_from.is_dir(), "The chosen pilot folder was not found.")
    game = patch(exe)
    require(shutil.disk_usage(ROOT).free > 380000000, "Free at least 380 MB.")
    for file in BASE:
        require(match(src,file).is_file(), "Missing "+file+". Requires the Steam-compatible CD edition.")
    with tempfile.TemporaryDirectory(prefix=".sc-stage-", dir=ROOT) as temp:
        stage = Path(temp) / "profile"
        (stage/"DOSBOX").mkdir(parents=True)
        for f in BASE+EXTRA:
            a = match(src, f)
            if a.is_file():
                shutil.copyfile(a, stage/f)
        if not (stage/"OPTIONS.CFG").exists() and (stage/"OPTDFLT.CFG").is_file():
            shutil.copyfile(stage/"OPTDFLT.CFG",stage/"OPTIONS.CFG")
        require((stage/"OPTIONS.CFG").is_file() and (stage/"OPTIONS.CFG").stat().st_size==50,
                "This edition needs the 50-byte game options file.")
        (stage/"STRIKE.EXE").write_bytes(game)
        if not fresh:
            saves(saves_from if saves_from is not None else src,stage)
        for f in SUPPORT:
            shutil.copyfile(ROOT/f,stage/f)
        require(digest(stage/"DOSBOX/SDL.dll")==PREV142["DOSBOX/SDL.dll"],"Expected the bundled Steam SDL driver. Use an unmodified installation.")
        shutil.copyfile(portable_driver(),stage/"DOSBOX/SDL.dll")
        (stage/"DOSBOX/dosbox.conf").write_bytes(config())
        discs(src,stage)
        (stage/"BUILD.TXT").write_text(FINAL+"\n","ascii")
        install_missions(stage)
        verify(stage)
        stage.rename(PROFILE)
    print("Verified both Prideaux modes and Flight Deck Portable 2.1.4.", PROFILE)

# Only replace exact stock 1.4.0 mouse layouts. Keep all customised copies.
PREVIOUS_LAYOUTS = {
    "SC_Flight_Joystick_controller_neptune.vdf": "d1d041caf7955468e463be232ad9c4a5cfb5d82cb2a187afb93ba664035383ed",
    "SC_Flight_Joystick_controller_triton.vdf": "70078b10721644b861583df5c172895594352d58292a5a184397e9a5953d95c0",
    "SC_Flight_Keyboard_controller_neptune.vdf": "e2d0f98ba179446d50297b0c0287d6558b0a36b5c763796a87adc795534c71fe",
    "SC_Flight_Keyboard_controller_steamcontroller_gordon.vdf": "5ccc4c4b0a380026ed612aedab1f5518397d7e8098310ced54261f1e9f4514a8",
    "SC_Flight_Keyboard_controller_triton.vdf": "200f081435eafb5248ea1ebbb2482cf885a0918782bffd8ec5b10ea2f6562398"
}

def templates(action,steam):
    dirs = [s/"controller_base/templates" for s in ([steam] if steam else clients())]
    dest = next((d for d in dirs if d.is_dir()), None)
    require(dest, "No Steam template folder found. Use --steam with the Steam client directory.")
    pairs = []
    for name in TEMPLATE_FILES:
        f = ROOT/"Layouts"/name
        out = dest/name
        require(f.is_file() and not out.is_symlink(), "Missing source or linked destination for "+name)
        before = out.read_bytes() if out.exists() else None
        update = False
        if before is not None:
            prior = before.replace(b"\r\n",b"\n")
            update = prior != f.read_bytes().replace(b"\r\n",b"\n")
            if update:
                require(action=="install" and hashlib.sha256(prior).hexdigest()==PREVIOUS_LAYOUTS.get(name),
                        "Preserving a different template at "+str(out))
        pairs.append((f,out,before,update))
    for f,out,before,update in pairs:
        if action=="install" and before is None:
            with out.open("xb") as w:
                w.write(f.read_bytes())
        elif action=="install" and update:
            with tempfile.NamedTemporaryFile(dir=dest,delete=False) as t:
                t.write(f.read_bytes())
            try:
                require(not out.is_symlink() and out.read_bytes()==before, "Layout changed during setup.")
                os.replace(t.name,out)
            finally:
                Path(t.name).unlink(missing_ok=True)
        elif action=="remove" and before is not None and not out.is_symlink() and out.read_bytes()==before:
            out.unlink()
    print("Templates:", action, dest, "\nRestart Steam. Apply the matching layout in the game's controller settings.")

def winpath(p):
    return "Z:"+str(p).replace("/","\\")

def rewritten(argv, p):
    # Only accept a separate, recognised game token after Proton's launch verb.
    verbs = [i for i,a in enumerate(argv) if a in ("waitforexitandrun","run") and i and
             Path(argv[i-1]).name.lower() in ("proton","proton.py")]
    require(len(verbs)==1, "No recognised Proton command. Enable compatibility in Steam or use the shortcut method.")
    i = verbs[0]+1
    require(i<len(argv) and argv[i].replace("\\","/").rsplit("/",1)[-1].lower() in
            ("strike commander.exe","dosbox.exe"), "Unexpected game launcher. See the shortcut method.")
    return argv[:i]+[str(p/"DOSBOX/DOSBox.exe"),"-conf",winpath(p/"DOSBOX/portable.conf"),"-noconsole"]


VERSION = "2.1.4"
WEBSITE = "https://coderbananna.github.io/strike-commander-flight-deck/#download"
RELEASES = "https://github.com/CoderBananna/strike-commander-flight-deck/releases"
LATEST = "https://api.github.com/repos/CoderBananna/strike-commander-flight-deck/releases/latest"


def release_status(data, installed=VERSION):
    bad = ("Latest version unavailable", "Unexpected release information. Check the GitHub releases page.")
    if not isinstance(data, dict) or data.get("draft") is not False or data.get("prerelease") is not False:
        return bad
    tag = data.get("tag_name")
    if not isinstance(tag, str) or not re.fullmatch(r"[vV]?[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}", tag):
        return bad
    other = tag.lstrip("vV")
    remote = tuple(map(int, other.split(".")))
    local = tuple(map(int, installed.split(".")))
    message = ("Update available. Open the website in Desktop Mode." if remote > local else
               "You have the latest stable release." if remote == local else
               "Your version is ahead of the latest stable release.")
    return "Latest on GitHub    " + other, message


def check_updates():
    # The only network operation. Called by the explicit command or the menu request.
    import http.client
    import urllib.error
    import urllib.request
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None
    request = urllib.request.Request(LATEST, headers={
        "User-Agent":"StrikeCommanderFlightDeck/" + VERSION, "Accept":"application/vnd.github+json"})
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=8) as response:
            if response.status != 200:
                raise ValueError()
            body = response.read(524289)
            if len(body) > 524288:
                raise ValueError()
            return release_status(json.loads(body))
    except urllib.error.HTTPError as e:
        reason = ("GitHub is limiting requests. Try again later." if e.code in (403,429)
                  else "GitHub did not return a release. Try again later.")
    except (OSError, ValueError, RecursionError, EOFError, http.client.HTTPException):
        reason = "Could not reach GitHub. Check your connection or try later."
    return "Latest version unavailable", reason


def desktop_updates():
    title, summary = check_updates()
    text = "Installed    " + VERSION + "\n" + title + "\n\n" + summary
    print(text + "\n" + WEBSITE + "\n" + RELEASES)
    if os.name=="posix" and shutil.which("kdialog") and (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
        result = subprocess.run(["kdialog", "--title", "Flight Deck updates", "--yes-label", "Project website",
                                 "--no-label", "Close", "--yesno", text])
        if result.returncode == 0:
            subprocess.run(["xdg-open",WEBSITE],check=True)


def serve_updates(slot, done, check=check_updates):
    # DOSBox has no internet access. Watch only this local, per-launch mailbox.
    # No URL, command, executable, game path or pilot data crosses the boundary.
    while not done.wait(0.35):
        slot.seek(8)
        if slot.read(1) != b"?":
            continue
        slot.seek(8)
        slot.write(b"*")
        try:
            lines = check()
            body = "".join(s[:66].ljust(66) for s in lines).encode("ascii")
        except Exception:
            body = b"Could not check for updates. Try again later.".ljust(132)
        if done.is_set():
            return
        slot.seek(9)
        slot.write(body)
        slot.seek(8)
        slot.write(b"!")


def run_menu(cmd, directory, env):
    # Exclusive creation prevents stale requests being serviced after a restart.
    import threading
    path = directory / "FDUPD.DAT"
    try:
        slot = path.open("x+b", buffering=0)
    except OSError:
        # A custom file or a concurrent launch must not stop the game.
        return subprocess.run(cmd, env=env)
    done = threading.Event()
    identity = os.fstat(slot.fileno())
    worker = None
    try:
        slot.write(b"FDCHK162-" + b" " * 132)
        def service():
            try:
                serve_updates(slot, done)
            finally:
                slot.close()
        worker = threading.Thread(target=service, daemon=True)
        worker.start()
        return subprocess.run(cmd, env=env)
    finally:
        done.set()
        if worker is not None and worker.is_alive():
            worker.join(0.1)
        if worker is None or not worker.is_alive():
            slot.close()
        try:
            if os.path.samestat(path.lstat(), identity):
                path.unlink()
        except (OSError, ValueError):
            pass

def feedback_flags(profile, initialise=False):
    # Keep launch preferences separate from the route byte and pilot saves.
    # Bit 2 tells the host to leave the original picture selected this time.
    path=profile/"FDHINT.DAT"
    # Older menus wrote zero even when the user hadn't touched a switch.
    # Apply the new defaults once, keeping their choice of music. After
    # that even a saved zero is intentional. FDLOOK holds picture (0..2)
    # and rumble (0 Strong, 4 Standard, 8 Deck pads, 12 Auto).
    marker=profile/"FDLOOK.DAT"
    fresh=not path.exists() and not path.is_symlink()
    if fresh:
        data=b"FCM\x7b"
    else:
        require(not path.is_symlink() and path.is_file() and path.stat().st_size==4 and path.stat().st_nlink==1,
                "Unexpected feedback preference file. Check FDHINT.DAT.")
        data=path.read_bytes()
        require(len(data)==4 and data[3]!=4 and (data[:3]==b"FCM" or (data[:3]==b"FCL" and data[3]&128)),
                "Invalid feedback preferences. Check FDHINT.DAT.")
    if initialise:
        first=not marker.exists()
        display_options(profile)
        if fresh or first:
            data=data[:3]+bytes([(data[3]&128)|0x7b])
            with tempfile.NamedTemporaryFile(dir=profile,delete=False) as temp:
                temp.write(data)
            os.replace(temp.name,path)
        if first:
            # A previously saved Strong can be a deliberate choice. Keep it.
            if str(ROOT) not in sys.path:
                sys.path.insert(0,str(ROOT))
            import deck_pads
            strength = 12 if deck_pads.is_deck() else 0
            with marker.open("xb") as stream:stream.write(b"FDG"+bytes([strength|2]))
    return data[3]

def display_options(profile):
    path=profile/"FDLOOK.DAT"
    if not path.is_symlink() and not path.exists():return 2
    require(not path.is_symlink() and path.is_file() and path.stat().st_size==4 and path.stat().st_nlink==1,
            "Unexpected display preference file. Check FDLOOK.DAT.")
    data=path.read_bytes()
    require(len(data)==4 and data[:3]==b"FDG" and data[3] in (0,1,2,4,5,6,8,9,10,12,13,14),
            "Invalid display preferences. Check FDLOOK.DAT.")
    return data[3]

# Full control + PCM dumps accepted by the bundled Munt engine. Prefer the
# original MT-32 revision when a personal archive contains several machines.
ROLAND_PAIRS = (
    ('mt32', '1.07', 'a73a06c23ed38370e58a11fb1b86f7ea4c547061a60d7aa62bae446235fd2dff', 'd9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238'),
    ('mt32', '2.07', 'a1ee6ac3190bb94daeae1785b1c4b0f91dc1648880ecef0772df794f20673dfb', 'd9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238'),
    ('mt32', '2.06', '91332e9baeb64971433497a5060b5f5aa5324a8bdf2db8e24a049386cf32bc7c', 'd9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238'),
    ('mt32', '2.04', 'a5339b966142dd2ca0e49b7c4cc1307510a753ea3331c85355706d306ac01d86', 'd9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238'),
    ('mt32', '1.06', '1942ad350727dad28f986f89f473e5fb86b17aabf9c9b91fd1382ad6767b83a6', 'd9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238'),
    ('mt32', '1.05', 'a476d2f8273c06ffba54f6c828eb8184b44d89a6aed38a26dfd9096a2c8cc11a', 'd9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238'),
    ('mt32', '1.04', 'c0ea149eaadc48049572ec429e45f90ab1bb75f1ed07000c636fc0124b64da23', 'd9164063f293410cf33f2f64cdcea6893b44723fe41938e07ec9aef58b406238'),
    ('cm32l', '1.02', '08d68695e5bff6bbcbb751d6e4453db9f5ead0b5f41e86480798a04376dfe090', '0dc50190bb7ea3fb212c970346b771a511772b528801e7eda6d27efda8c40698'),
    ('cm32l', '1.00', 'c8aea5fb1b28183523601bbc5fd7e2f48397c1cb26f8687d240333c2190e83e2', '0dc50190bb7ea3fb212c970346b771a511772b528801e7eda6d27efda8c40698'),
)

def roland_files(profile, family):
    folder=profile/"Roland"
    if folder.is_symlink() or family not in ("mt32","cm32l"):return None
    files=[folder/(family.upper()+suffix+".ROM") for suffix in ("_CONTROL","_PCM")]
    if all(not p.is_symlink() and p.is_file() and p.stat().st_size<=1048576 for p in files):
        ids=tuple(map(digest,files))
        for row in ROLAND_PAIRS:
            if row[0]==family and row[2:]==ids:return row,files
    return None

def sound_choice(profile):
    if not feedback_flags(profile)&128:return "adlib"
    return "cm32l" if (profile/"FDHINT.DAT").read_bytes()[:3]==b"FCL" else "mt32"

def choose_roms():
    # Only offer a native chooser when an unconfigured device was selected.
    # Desktop Mode is the reliable place to pick files. Game Mode users can
    # drop the ZIP into the Roland folder before launching instead.
    if not sys.platform.startswith("linux") or not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):return []
    title="Choose a Roland ZIP or select the control and PCM ROMs together"
    if shutil.which("kdialog"):
        args=["kdialog","--title",title,"--getopenfilename",str(Path.home()),"*.rom *.ROM *.zip *.ZIP","--multiple","--separate-output"]
    elif shutil.which("zenity"):
        args=["zenity","--file-selection","--multiple","--separator=\n","--title="+title]
    else:return []
    result=subprocess.run(args,capture_output=True,text=True)
    return [] if result.returncode else [Path(s) for s in result.stdout.splitlines()]

def import_roms(profile,sources):
    import zipfile
    folder=profile/"Roland"
    require(not folder.is_symlink(),"Check the Roland folder. Links aren't supported.")
    folder.mkdir(exist_ok=True)
    (folder/"soundfonts").mkdir(exist_ok=True)
    require(0<len(sources)<=128,"Choose one ROM ZIP or select a control and PCM pair.")
    sizes=(65536,131072,524288,1048576)
    images={}
    for src in sources:
        require(not src.is_symlink() and src.is_file(),"Choose regular ROM files.")
        if src.suffix.lower()==".rom":
            if src.stat().st_size in sizes:
                data=src.read_bytes()
                images[hashlib.sha256(data).hexdigest()]=data
            continue
        require(src.suffix.lower()==".zip" and src.stat().st_size<=33554432 and len(sources)==1,"Choose one ROM ZIP under 32 MB.")
        try:
            with zipfile.ZipFile(src) as z:
                require(len(z.infolist())<=128,"Too many entries in the ROM ZIP.")
                for entry in z.infolist():
                    if not entry.filename.lower().endswith(".rom") or entry.file_size not in sizes:continue
                    with z.open(entry) as stream:data=stream.read(entry.file_size+1)
                    require(len(data)==entry.file_size,"Invalid ROM length.")
                    key=hashlib.sha256(data).hexdigest()
                    if any(key in row[2:] for row in ROLAND_PAIRS):images[key]=data
        except (zipfile.BadZipFile,RuntimeError,NotImplementedError) as e:
            raise Issue("Check your ROM ZIP. "+str(e)) from e
    for family,version,control,pcm in ROLAND_PAIRS:
        if control not in images or pcm not in images or roland_files(profile,family):continue
        targets=[(folder/(family.upper()+suffix+".ROM"),key) for suffix,key in [("_CONTROL",control),("_PCM",pcm)]]
        for p,key in targets:
            require(not p.is_symlink() and (not p.exists() or (p.is_file() and p.stat().st_size==len(images[key]) and digest(p)==key)),
                    "Back up your existing Roland files before changing ROMs.")
        for p,key in targets:
            if not p.exists():
                with p.open("xb") as f:f.write(images[key])

    return next((family for family,_,control,pcm in ROLAND_PAIRS
                 if control in images and pcm in images and roland_files(profile,family)),None)

def roland_pair(profile):
    family=sound_choice(profile)
    if roland_files(profile,family):return family
    folder=profile/"Roland"
    require(not folder.is_symlink(),"Check the Roland folder.")
    folder.mkdir(exist_ok=True)
    sources=[p for p in folder.iterdir() if p.suffix.lower()==".zip"]
    if len(sources)!=1:sources=choose_roms()
    if sources:import_roms(profile,sources)
    require(roland_files(profile,family),"Choose a complete "+family.upper()+" ROM ZIP or control and PCM files in Desktop Mode. You can also put one ZIP in "+str(folder)+" or choose AdLib.")
    return family


def enhanced_command(cmd,profile,request):
    # Consume only the 12 known choices produced by the DOS menu. Keep the
    # game's existing Proton prefix, input layout, route and profile.
    match = re.fullmatch(rb'(dc|df|ac|af|fc|ff)([12])',request.strip())
    require(match, "Unexpected graphics selection.")
    route,far = match[1].decode("ascii"),match[2]==b"2"
    engine=ROOT/"Scenery"/"Engine"
    require((engine/"Air.exe").is_file(), "Extract the full 64-bit Steam Deck ZIP or choose Original graphics.")
    for row in (engine.parent/"scenery.sha256").read_text('ascii').splitlines():
        sha,name=row.split(" ",1)
        require(re.fullmatch(r"[\w.+-]+",name) and digest(engine/name)==sha,"Scenery component changed. Extract the complete ZIP.")
    require(digest(profile/"CD.ISO")==CD and digest(profile/"FLOPPY.ISO")==HARD,"Check your disc images with Setup.sh.")
    analog=route[0]!="d"
    # A DOS SET variable changes the guest load address in this core. Keep
    # the command environment the same as the verified Windows route.
    selection=profile/"FD12.SEL"
    require(not selection.is_symlink() and selection.is_file() and selection.stat().st_size==1,"Missing mission selection.")
    choice=selection.read_bytes()[0]
    require(choice<154, "Invalid mission selection.")
    slot,ai=choice%77,choice>=77
    boot=["@echo off","mount c .",'imgmount d "'+("CD" if route[1]=="c" else "FLOPPY")+'.ISO" -t iso -fs iso',
          "c:","stick.com R","if errorlevel 1 goto failure",
          "stick.com "+dict(d="D",a="S",f="A")[route[0]],"if errorlevel 1 goto failure"]
    if slot:
        # Put the complete files in place before the emulator mounts C:.
        # Replacing an inventory from inside DOS can leave a cached old size.
        folder=profile/"DRILL12"
        require(folder.is_dir() and not folder.is_symlink() and (folder/"FD12.TAG").is_file(), "Missing practice folder.")
        mission=MISSIONS[slot-1]
        for name,data in [("OP2MISN.IFF",base64.b64decode(mission["stores"],validate=True)),
                          ("SC.CFG",(profile/("SC.CFG" if mission["page"] else "SCTO1.CFG")).read_bytes())]:
            with tempfile.NamedTemporaryFile(dir=folder,delete=False) as tmp:
                tmp.write(data)
            os.replace(tmp.name,folder/name)
        boot+=["cd DRILL12","copy ..\\OPTIONS.CFG OPTIONS.CFG > nul",
               "if exist ..\\JOYA.DAT copy ..\\JOYA.DAT JOYA.DAT > nul",
               "if exist ..\\JOYB.DAT copy ..\\JOYB.DAT JOYB.DAT > nul",
               "ai12.exe" if ai else "sortie.exe","cd .."]
    else:
        boot+=["ai12.exe" if ai else "sccd.exe"]
    boot+=[":undo","stick.com R","if errorlevel 1 goto failure","exit",":failure",
           "echo Check your Flight Deck profile. Keep FDJOY.BAK for recovery.","pause","exit"]
    conf=("[dosbox]\nmemsize=16\nmachine=svga_s3\n[cpu]\ncore=auto\ncycles=fixed 26500\n"
          "[sblaster]\nirq=5\n[midi]\nmididevice=none\n[joystick]\njoysticktype="+("2axis" if analog else "none")+
          "\ntimed=false\n[autoexec]\n"+"\n".join(boot)+"\n")
    flags=feedback_flags(profile)
    module=roland_pair(profile) if flags&128 else None
    if module:
        conf=conf.replace("mididevice=none","mpu401=intelligent").replace("@echo off\n","@echo off\nmixer master 70 > nul\n")
    with tempfile.NamedTemporaryFile(dir=profile,delete=False) as tmp:
        tmp.write(conf.replace("\n","\r\n").encode("ascii"))
    os.replace(tmp.name,profile/"FDVIEW.conf")
    # rewritten() returns exactly four DOSBox arguments including the exe.
    feedback=[arg for bit,arg in [(1,"--cm-hud"),(2,"--cm-rumble"),(4,"--original"),(8,"--weapon-rumble"),(16,"--damage-rumble"),(32,"--burner-rumble"),(64,"--landing-rumble")] if flags & bit]
    if display_options(profile)&12==4:feedback.append("--standard-rumble")
    if flags&64:feedback.append("--gear-rumble")
    if module:feedback+=["--"+module]+(["--sortie"] if slot else [])
    return cmd[:-4]+[str(engine/"Air.exe"),"--deck","--profile",winpath(profile)]+(["--floppy"] if route[1]=="f" else [])+(["--stick"] if analog else [])+(["--full-roll"] if route[0]=="f" else [])+(["--buildings"] if far else [])+feedback


def menu_input(profile, env):
    # DECK.COM writes one route byte on the final confirmation, before
    # launching either game. The portable driver stops translating menu
    # buttons then. Clear only a valid previous request, never a save.
    route = profile / "FD12.SEL"
    if route.exists() or route.is_symlink():
        require(not route.is_symlink() and route.is_file() and route.stat().st_size==1
                and route.read_bytes()[0]<154, "Unexpected FD12.SEL in profile.")
        route.unlink()
    feedback_flags(profile, initialise=True)
    env["FD_MENU_PATH"] = winpath(route)


def play(argv):
    require(os.name=="posix","Use Play on Windows.cmd on Windows.")
    cmd = rewritten(argv, PROFILE)
    conf = config(winpath(PROFILE)).replace(b"flight.bat\r\n",b"flight.bat HOST\r\n")
    if not PROFILE.exists():
        setup()
    if not (PROFILE/"ROUTE.COM").exists() or digest(PROFILE/"DECK.COM") in (PREVIEW12["DECK.COM"],PREV13["DECK.COM"],PREV140["DECK.COM"],PREV142["DECK.COM"],PREV144["DECK.COM"],PREV150["DECK.COM"],PREV160["DECK.COM"],PREV161["DECK.COM"],PREV162["DECK.COM"],PREV170["DECK.COM"],PREV171["DECK.COM"],PREV172["DECK.COM"],PREV173["DECK.COM"],PREV200["DECK.COM"],PREV201["DECK.COM"],PREV202["DECK.COM"],PREV203["DECK.COM"],PREV204["DECK.COM"],PREV205["DECK.COM"],PREV210["DECK.COM"],PREV211["DECK.COM"],PREV212["DECK.COM"],PREV213["DECK.COM"],PREVIEW214["DECK.COM"],TEST1["DECK.COM"],TEST2["DECK.COM"],TEST3["DECK.COM"],TEST4["DECK.COM"],TEST5["DECK.COM"],TEST6["DECK.COM"],TEST7["DECK.COM"],TEST8["DECK.COM"],TEST8_EARLY["DECK.COM"],TEST9["DECK.COM"],TEST10["DECK.COM"],TEST11["DECK.COM"]):
        update(PROFILE)
    verify(PROFILE, False)
    folder = PROFILE/"DOSBOX"
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as temp:
        temp.write(conf)
    os.replace(temp.name,folder/"portable.conf")
    os.chdir(folder)
    marker=PROFILE/'FDPRINT.REQ'
    if marker.is_file() and not marker.is_symlink() and marker.stat().st_size<24:marker.unlink()
    go=PROFILE/"FDGO.REQ"
    if go.exists() or go.is_symlink():
        require(go.is_file() and not go.is_symlink() and go.stat().st_size<16 and re.fullmatch(rb"(dc|df|ac|af|fc|ff)[12]",go.read_bytes().strip()),"Unexpected FDGO.REQ in profile.")
        go.unlink()
    env=dict(os.environ,SDL_VIDEODRIVER="windib")
    env.pop("FD_FLIGHT_PORT",None)
    configure=ROOT/"Choose next launch"
    if configure.is_file() and not configure.is_symlink() and configure.read_bytes()==b"pick":
        env["FD_CONFIGURE"]="1"
        configure.unlink()
    port=""
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        result_path=Path(temp)/"controller.txt"
        env["FD_REPORT"]=winpath(result_path)
        menu_input(PROFILE,env)
        result=run_menu(cmd,PROFILE,env)
        env.pop("FD_MENU_PATH",None)
        if result_path.is_file() and not result_path.is_symlink() and result_path.stat().st_size<80:
            port=result_path.read_text("ascii")
            require(re.fullmatch(r"(?:[0-9]{1,5}:){3}[0-4]:-?[0-9]{1,5}:-?[0-9]{1,5}",port),"Unexpected controller response.")
            env["FD_FLIGHT_PORT"]=port
    env.pop("SDL_VIDEODRIVER",None)
    if not result.returncode and go.is_file():
        require(not go.is_symlink() and go.stat().st_size<16,"Unexpected graphics request.")
        request=go.read_bytes()
        go.unlink()
        enhanced=enhanced_command(cmd,PROFILE,request)
        if "--mt32" in enhanced or "--cm32l" in enhanced:env["FD_ROLAND"]=winpath(PROFILE/"Roland")
        env.pop("FD_DECK_TAPS",None)
        strength = display_options(PROFILE)&12
        if str(ROOT) not in sys.path:
            sys.path.insert(0,str(ROOT))
        import deck_pads
        if feedback_flags(PROFILE)&(8|16|32|64) and deck_pads.enabled(strength):
            with deck_pads.bridge(folder,env,winpath,auto=strength==12) as ready:
                if not ready and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
                    note="Deck pads unavailable. Using Strong instead. Try Test Deck pads in Asset Studio."
                    if shutil.which("kdialog"):subprocess.run(["kdialog","--passivepopup",note,"5"])
                    elif shutil.which("notify-send"):subprocess.run(["notify-send","Flight Deck",note])
                result=subprocess.run(enhanced,cwd=PROFILE,env=env)
        else:
            result=subprocess.run(enhanced,cwd=PROFILE,env=env)
    if marker.is_file() and not marker.is_symlink() and marker.stat().st_size<24 and marker.read_bytes().strip() in [b'print'+bytes([n]) for n in range(48,56)]:
        page=marker.read_bytes().strip()[-1]-48
        marker.unlink()
        open_controls(True,page,flight_card(port))
    if result.returncode:raise Issue('DOSBox exited with code '+str(result.returncode))

def shortcut_command(roots, prefix, environment=None):
    """Start our own Proton session without borrowing the store game's prefix."""
    target=os.environ if environment is None else environment
    candidates = []
    for client in roots:
        for library in libraries(client):
            common = library/"steamapps/common"
            for proton in common.glob("Proton */proton"):
                if not proton.is_file() or not os.access(proton, os.X_OK):
                    continue
                version = proton.parent.name[7:]
                if "hotfix" in version.lower():
                    continue
                number = tuple(map(int, re.findall(r"\d+",version)))
                candidates.append((bool(number), number, client, proton))
    require(candidates, "Install Proton Experimental or a current Proton release from Steam Library > Tools, then try again.")
    _, _, client, proton = max(candidates, key=lambda x:x[:2])
    prefix.mkdir(parents=True,exist_ok=True)
    target["STEAM_COMPAT_CLIENT_INSTALL_PATH"]=str(client.resolve())
    target["STEAM_COMPAT_DATA_PATH"]=str(prefix.resolve())
    target["STEAM_COMPAT_INSTALL_PATH"]=str(PROFILE)
    target.pop("WINEPREFIX",None)
    return [str(proton),"waitforexitandrun",str(PROFILE/"DOSBOX/DOSBox.exe")]


def steam_notice():
    if any(os.environ.get(key) for key in ("SteamAppId","SteamGameId","SteamOverlayGameId","SteamClientLaunch")):
        return True
    note=("You opened Flight Deck outside Steam. Controller buttons and rumble may not work as expected. "
          "Use Integrate.sh, then open Strike Commander - Flight Deck in your Steam library. "
          "You can still play with a keyboard or direct joystick.")
    print(note,flush=True)
    if os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY"):
        if shutil.which("kdialog"):
            return subprocess.run(["kdialog","--title","Flight Deck","--yes-label","Play anyway",
                                   "--no-label","Go back","--yesno",note]).returncode==0
        if shutil.which("zenity"):
            return subprocess.run(["zenity","--question","--title=Flight Deck","--width=510",
                                   "--ok-label=Play anyway","--cancel-label=Go back","--text="+note]).returncode==0
    return True

def main(args):
    if args[:1]==["play"] or args==["shortcut"]:
        try:
            if args==["shortcut"]:
                if not steam_notice():return
                play(shortcut_command(clients(),Path.home()/".local/share/strike-commander-flight-deck/proton"))
            else:
                play(args[1:])
        except (Issue,OSError) as e:
            (ROOT/"launch-error.txt").write_text(time.ctime()+"\n"+str(e)+"\n","utf-8")
            if args==["shortcut"] and shutil.which("kdialog"):
                subprocess.run(["kdialog","--title","Flight Deck","--error",str(e)])
            raise
        return
    parser = argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    build=sub.add_parser("setup",help="Build a private copy or verify an existing one")
    build.add_argument("--game",type=Path)
    build.add_argument("--steam",type=Path)
    importing=build.add_mutually_exclusive_group()
    importing.add_argument("--saves-from",type=Path,help="Initial pilot saves and session state from a private profile")
    importing.add_argument("--fresh",action="store_true",help="Skip importing saves on initial setup")
    cards=sub.add_parser("controls",help="Open printable reference cards")
    cards.add_argument("--print",action="store_true")
    cards.add_argument("--page",type=int,choices=range(8),default=0)
    sub.add_parser("manual",help="Read the Flight Deck manual and changelog")
    sub.add_parser("updates",help="Manually check the latest GitHub release")
    sub.add_parser("verify")
    sub.add_parser("manuals",help="Open the source Extras folder").add_argument("--game",type=Path)
    ctl=sub.add_parser("templates",help="Optional. Fully exit Steam first")
    ctl.add_argument("operation",choices=["install","remove"])
    ctl.add_argument("--steam",type=Path)
    opts=parser.parse_args(args)
    if opts.action=="controls":open_controls(opts.print,opts.page)
    elif opts.action=="manual":open_manual()
    elif opts.action=="updates":desktop_updates()
    elif opts.action=="setup":
        setup(opts.game,opts.steam,opts.fresh,opts.saves_from)
    elif opts.action=="verify":
        verify(PROFILE)
        print("Verified Flight Deck 2.1.4, CD and Floppy.")
    elif opts.action=="templates":
        templates(opts.operation,opts.steam)
    elif opts.action=="manuals":
        root=opts.game or detect()
        folder=match(root,"Extras")
        if not folder.is_dir():
            folder=root
        require(folder.is_dir(),"Manuals folder unavailable.")
        if os.name=="nt":
            os.startfile(str(folder.resolve()))
        else:
            subprocess.run(["xdg-open",str(folder.resolve())],check=True)

if __name__=="__main__":
    try:
        main(sys.argv[1:])
    except (Issue,OSError,subprocess.CalledProcessError) as e:
        sys.exit("Flight Deck: "+str(e))
