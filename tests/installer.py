"""Exercise the one-line installer's exact Python payload against local release fixtures."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch
import socket
import shutil
import sys
import urllib.error
import zipfile

source = (Path(__file__).resolve().parents[1] / 'site/install.sh').read_text(encoding='utf-8')
payload = source.split("<<'FLIGHT_DECK_PYTHON'\n")[1].split('\nFLIGHT_DECK_PYTHON')[0]
installer = {'__name__':'installer'}
exec(compile(payload, 'site/install.sh', 'exec'), installer)
install = installer['install']
installer['INSTALLER_SOURCE'] = payload
repo = Path(__file__).resolve().parents[1]
assert payload.split("# BEGIN steam_paths.py\n")[1].split("# END steam_paths.py")[0].strip() == (repo/'SC-Deck/steam_paths.py').read_text('utf8').strip()
def steam(home, relative=".local/share/Steam"):
    root = home/relative
    for folder in ["controller_base/templates","userdata/12/config","steamapps/common/Strike Commander"]:
        (root/folder).mkdir(exist_ok=True,parents=True)
    (root/"userdata/12/config/localconfig.vdf").touch()
    (root/"steamapps/common/Strike Commander/STRIKE.EXE").touch()
    return root



def archive(extra=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        entries = [('SC-Deck/Setup.sh', 'printf called > ran'), ('SC-Deck/DECK.COM', 'menu'),
                   ('SC-Deck/flight.py', 'launcher'), ('SC-Deck/steam_setup.py', 'setup'),
                   ('SC-Deck/shortcuts.py', 'shortcut'), ('SC-Deck/Layouts/example.vdf','layout'),
                   ('SC-Deck/Flight Deck.sh','launch'), ('SC-Deck/Missions.json','[]')]
        if extra:
            entries.append((extra, 'refused'))
        for name, text in entries:
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100755 << 16
            z.writestr(info, text.encode())
    return buf.getvalue()


def simulate(home, data, digest=None, blocked=False, running=False, fail=False, events=None):
    steam(home)
    asset = dict(name='Flight-Deck-1.8.0-Steam-Deck.zip', size=len(data), state='uploaded',
                 digest='sha256:' + (digest or hashlib.sha256(data).hexdigest()))
    metadata = dict(tag_name='v1.8.0', assets=[asset], draft=False, prerelease=False)
    def reply(url):
        if url == installer['API']:
            return io.BytesIO(json.dumps(metadata).encode())
        assert url == installer['DOWNLOADS'] + 'v1.8.0/' + asset['name']
        return io.BytesIO(data)

    if events is None:
        events = []
    active = [blocked or running]
    real_pop = subprocess.Popen
    def pop(args, **kwargs):
        if args[0] != '/mock/steam':
            return real_pop(args, **kwargs)
        if args == ['/mock/steam', '-shutdown']:
            events.append("close")
            active[0] = blocked
        else:
            assert args == ['/mock/steam'] and kwargs['start_new_session']
            events.append("start")
            active[0] = True
        return type('Client', (), {'poll':lambda self:0})()
    def command(args, **kwargs):
        if args[0] == 'pgrep':
            return subprocess.CompletedProcess(args, 0 if active[0] else 1)
        assert args[:2] == [sys.executable, '-I'] and args[2]=='flight.py'
        assert not active[0]
        if args[3]=='setup':
            events.append("setup")
            if fail:return subprocess.CompletedProcess(args,1,'','Setup fixture failed')
            (kwargs['cwd']/'ran').write_text('called')
        return subprocess.CompletedProcess(args,0,'','')

    def pick(question,options):
        if "Found Flight Deck" in question:return "update"
        if "Close any games" in question:return "yes"
        return "manual"
    with patch.dict(installer, get=reply,choose=pick,message=lambda *args:None), patch.object(subprocess, 'run', command):
        with patch.object(os, "getuid",return_value=1000,create=True),patch.object(subprocess,"Popen",pop),patch("shutil.which",return_value="/mock/steam"),patch("time.sleep"):
            install(home)


def rejected(*args, **kwargs):
    try:
        simulate(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError('Installer accepted unsafe input')


with TemporaryDirectory() as tmp:
    home = Path(tmp)
    deck = home / 'SC-Deck'
    good = archive()
    rejected(home, good, blocked=True)
    rejected(home, good, digest='a'*64)
    rejected(home, archive('SC-Deck/../outside'))
    rejected(home, archive('SC-Deck/profile/PILOT.SAV'))
    assert not (home/"SC-Deck").exists() and not list(home.glob(".flight-deck-*"))
    simulate(home, good)
    assert (deck/'ran').read_text() == 'called'
    (deck/'profile').mkdir()
    pilot = deck/'profile/PILOT.SAV'
    pilot.write_bytes(b'test save')
    (deck/'DECK.COM').write_bytes(b'old menu')
    rejected(home, good, digest='b'*64)
    assert pilot.read_bytes() == b'test save' and (deck/'DECK.COM').read_bytes() == b'old menu'
    simulate(home, good)
    backup, = home.glob('SC-Deck-backup-*')
    assert (backup/'DECK.COM').read_bytes() == b'old menu'
    assert (deck/'DECK.COM').read_bytes() == b'menu'
    assert (backup/'profile/PILOT.SAV').read_bytes() == pilot.read_bytes() == b'test save'
    assert (deck/'ran').read_text() == 'called'

with TemporaryDirectory() as tmp:
    home = Path(tmp)
    (home/'SC-Deck').mkdir()
    rejected(home, good)
print('Checked setup, backup, saves, Steam guard, unfamiliar folder, hashes and archive paths.')

for running, fail, expected in [(True, False, ["close","setup","start"]),
                                (True, True, ["close","setup","start"]),
                                (False, False, ["setup"])]:
    with TemporaryDirectory() as tmp:
        events = []
        (rejected if fail else simulate)(Path(tmp), good, running=running, fail=fail, events=events)
        assert events == expected, events
with TemporaryDirectory() as tmp:
    events = []
    rejected(Path(tmp), good, running=True, digest='e'*64, events=events)
    assert not events
    rejected(Path(tmp), good, blocked=True, events=events)
    assert events == ['close'] and not (Path(tmp)/'SC-Deck').exists()
    root = Path(tmp)
    folder = root/'SC-Deck'
    marker = root/'.local/state/strike-commander-flight-deck/12/installed.json'
    conf = root/'.local/share/Steam/userdata/12/config/shortcuts.vdf'
    marker.parent.mkdir(parents=True)
    conf.parent.mkdir(parents=True,exist_ok=True)
    option = '"'+str((folder/'Flight Deck.sh').resolve())+'"'
    marker.write_text(json.dumps(dict(shortcut=dict(exe=option))))
    assert not installer['integration_found'](root,folder)
    conf.write_bytes(b'Strike Commander - Flight Deck\0'+option.encode()+b'\0')
    assert installer['integration_found'](root,folder)
print('Checked Steam shutdown, restart, failed setup, timeout, download failure and shortcut detection.')

# A DNS failure must never shut Steam down, move the pilot or start a download
# loop without a way out. Repair must consume only the existing files.
with TemporaryDirectory() as tmp:
    home=Path(tmp)
    simulate(home,good)
    dest=home/'SC-Deck'
    (dest/'profile').mkdir()
    pilot=dest/'profile/PILOT.SAV'
    pilot.write_bytes(b'keep')
    calls=[]
    messages=[]
    def dns(url):
        calls.append(url)
        raise urllib.error.URLError(socket.gaierror(-3,"Temporary failure in name resolution"))
    keys=iter(["update","digital","cancel"])
    with patch.dict(installer,get=dns,choose=lambda *a:next(keys),message=lambda v,*a:messages.append(v),
                    pause_steam=lambda *a: (_ for _ in ()).throw(AssertionError("Premature shutdown"))),patch("time.sleep"):
        try:install(home)
        except installer['Cancelled']:pass
        else:raise AssertionError("Cancel ignored")
    assert len(calls)==3 and 'DNS' in messages[0] and pilot.read_bytes()==b'keep'
    assert not list(home.glob('SC-Deck-backup-*'))
    assert (dest/'Manage Flight Deck.sh').is_file()
    assert (dest/'.flight-deck-manager.py').read_text('utf8')==payload
    events=[]
    choices=iter(["repair","manual"])
    with patch.dict(installer,get=dns,choose=lambda *a:next(choices),message=lambda *a:None,
                    steam_running=lambda:False,run_kit=lambda *args:events.append(args[2])):
        for name in ('STRIKE.EXE','CD.ISO','FLOPPY.ISO','BUILD.TXT','DOSBOX/dosbox.conf','SCCD.EXE',
                     'JEMM.OVL','LILTRE.TRE','MENU.EXE','OPTTEST.EXE','TOPTTST1.EXE','SC.CFG',
                     'SCTO1.CFG','DOSBOX/DOSBox.exe','DOSBOX/SDL_net.dll','OPTIONS.CFG'):
            (dest/'profile'/name).parent.mkdir(exist_ok=True)
            (dest/'profile'/name).touch()
        install(home)
    assert len(calls)==3 and events==['setup','verify','templates']
    assert (dest/'profile/DECK.COM').read_bytes()==b'menu' and pilot.read_bytes()==b'keep'
    assert next(home.glob("SC-Deck-backup-*/profile/PILOT.SAV")).read_bytes()==b'keep'
    choices=iter(["uninstall","cancel"])
    with patch.dict(installer,choose=lambda *a:next(choices)):
        try:install(home)
        except installer['Cancelled']:pass
        else:raise AssertionError("Cancellation ignored")
    assert pilot.exists()
    choices=iter(["uninstall","yes"])
    with patch.dict(installer,choose=lambda *a:next(choices),message=lambda *a:None,steam_running=lambda:False):
        install(home)
    assert not dest.exists() and next(home.glob("SC-Deck-removed-*/profile/PILOT.SAV")).read_bytes()==b'keep'
print("Verified DNS retries, offline repair, cancellation and uninstall with backup.")

# Several different filesystems and Steam variants, without mounting any disks.
for rel,kind in [(".local/share/Steam","Steam"),(".steam/debian-installation","Steam"),
                 (".var/app/com.valvesoftware.Steam/data/Steam","Flatpak"),
                 ("snap/steam/common/.local/share/Steam","Snap")]:
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        client=steam(home,rel)
        (client/'steamapps/common/Strike Commander/STRIKE.EXE').unlink()
        sd=home/'My SD card'
        game=sd/'steamapps/common/Strike Commander CD'
        game.mkdir(parents=True)
        (game/'strike.exe').touch()
        (sd/'steamapps/appmanifest_3067110.acf').write_text('"installdir" "Strike Commander CD"')
        (client/'steamapps/libraryfolders.vdf').write_text('"path" "/missing card"\n"path" "'+sd.as_posix()+'"')
        assert list(installer['linux_clients'](home,{}))==[client.resolve()]
        assert installer['client_kind'](client)==kind
        assert installer['installed_game'](client)==game.resolve()
        assert installer['steam_users'](client)==['12']
        with patch("shutil.which",side_effect=lambda cmd:'/bin/'+cmd):
            assert installer['steam_command'](client)[0]=={'Steam':'/bin/steam','Flatpak':'/bin/flatpak','Snap':'/bin/snap'}[kind]
        expected={"Steam":home,"Flatpak":home/".var/app/com.valvesoftware.Steam/data",
                  "Snap":home/"snap/steam/common"}[kind]
        assert installer['default_folder'](home,client)==expected/'SC-Deck'
        if os.name=='posix':
            (home/'.steam').mkdir(exist_ok=True)
            (home/'.steam/root').symlink_to(client,target_is_directory=True)
            assert list(installer['linux_clients'](home,{}))==[client.resolve()]
            (home/'.steam/root').unlink()
        other=steam(home,'other/Steam')
        assert other in list(installer['linux_clients'](home,{'XDG_DATA_HOME':str(home/'other')}))
        assert installer['select_client'](home,None,other)==other
        with patch.dict(os.environ,STEAM_DIR=str(other)),patch.dict(installer,choose=lambda *a:"1"):
            assert installer['select_client'](home,None)==client
        (client/'userdata/42/config').mkdir(parents=True)
        (client/'userdata/42/config/localconfig.vdf').touch()
        with patch.dict(installer,choose=lambda *a:"1"):
            assert installer['select_user'](home,client,home/'SC-Deck',None)=='42'
print("Verified Steam, Debian, Flatpak, Snap, XDG paths, custom folders, SD library, aliases and account choice.")

# Check how the same menu reaches KDE, GNOME and a plain Linux terminal.
for desktop in ("kdialog","zenity"):
    with patch.dict(installer, gui=lambda:desktop):
        for status in (0,1):
            with patch.object(subprocess,"run",return_value=subprocess.CompletedProcess([],status,"repair","")) as ui:
                try:
                    assert installer["choose"]("Which kit?",[("repair","Repair")])=="repair" and not status
                except installer["Cancelled"]:
                    assert status==1
                args=ui.call_args.args[0]
                assert args[0]==desktop and ("--menu" if desktop=="kdialog" else "--list") in args
with patch.dict(installer,gui=lambda:None),patch("builtins.open",side_effect=[io.StringIO(),io.StringIO("2\n")]):
    assert installer["choose"]("Choose",[("cancel","Back"),("check","Check")])=="check"
print("Verified KDialog, Zenity and terminal selection and cancellation.")

# Exercise the actual shell, Python -I, local manager, menu and Steam writer
# on Linux. The placeholder game cannot fly. No Steam login or internet needed.
if sys.platform.startswith("linux") and os.geteuid()!=0:
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        client=steam(home)
        dest=home/'SC-Deck'
        dest.mkdir()
        for name in ['steam_setup.py','shortcuts.py','Flight Deck.sh','Setup.sh']:
            shutil.copy2(repo/'SC-Deck'/name,dest/name)
        (dest/'Layouts').mkdir()
        (dest/'DECK.COM').touch()
        (dest/'Missions.json').write_text('[]')
        (dest/'flight.py').write_text('import sys\nfrom pathlib import Path\n'
            'def clients(): return []\n'
            'assert __name__ != "__main__" or sys.argv[1] in ("setup","verify","templates")\n'
            'if sys.argv[1]=="templates":\n'
            ' p=Path(sys.argv[-1])/"controller_base/templates"\n'
            ' (p/"SC_Flight_Joystick_controller_neptune.vdf").write_text("test")\n')
        bindir=home/'bin'
        bindir.mkdir()
        mock=bindir/'kdialog'
        mock.write_text('#!/bin/bash\ncase "$*" in *"--menu Found"*) echo "$ACTION";; '
            '*"--menu Repair"*) echo analogue;; *"--menu Remove"*) echo yes;; esac\n')
        mock.chmod(0o755)
        env=dict(os.environ,HOME=str(home),PATH=str(bindir)+':'+os.environ["PATH"],DISPLAY=':99',ACTION='repair')
        subprocess.run(['bash',str(repo/'site/install.sh')],env=env,check=True,timeout=30)
        assert installer['integration_found'](home,dest,client,'12')
        env['ACTION']='remove'
        subprocess.run(['bash',str(dest/'Manage Flight Deck.sh')],env=env,check=True,timeout=30)
        assert not installer['integration_found'](home,dest,client,'12') and dest.exists()
        print("Verified Bash, simulated KDE menu, offline manager and real Steam shortcut writer on Linux.")
