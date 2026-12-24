"""Exercise the one-line installer's exact Python payload against local release fixtures."""
from contextlib import redirect_stdout
import re
import threading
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


def simulate(home, data, digest=None, blocked=False, running=False, fail=False, events=None, desktop='kdialog', answer=0, retention="single"):
    steam(home)
    asset = dict(name='Flight-Deck-2.1.4-preview.1-Steam-Deck.zip', size=len(data), state='uploaded',
                 digest='sha256:' + (digest or hashlib.sha256(data).hexdigest()))
    metadata = dict(tag_name='v2.1.4-preview.1', assets=[asset], draft=False, prerelease=True)
    def reply(url):
        if url == installer['API']:
            return io.BytesIO(json.dumps(metadata).encode())
        assert url == installer['DOWNLOADS'] + 'v2.1.4-preview.1/' + asset['name']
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
            assert args == ['/mock/steam','-silent'] and kwargs['start_new_session']
            events.append("start")
            active[0] = True
        return type('Client', (), {'poll':lambda self:0})()
    def command(args, **kwargs):
        if args[0] == 'pgrep':
            return subprocess.CompletedProcess(args, 0 if active[0] else 1)
        if args[0]==desktop:
            assert active[0] or not running, "A prompt was shown while Steam was closed"
            if "--yesno" in args or "--question" in args:
                if desktop=="kdialog":
                    assert args[args.index("--yes-label")+1]=="Close Steam and continue"
                    assert args[args.index("--no-label")+1]=="Cancel"
                else:
                    assert "--ok-label=Close Steam and continue" in args
                    assert "--cancel-label=Cancel" in args
                # Real confirmation buttons return a status, no selected row.
                return subprocess.CompletedProcess(args,answer,"","")
            assert "Close Steam and continue" not in args, "Shutdown must not use an OK/Cancel list"
            if any("Keep a spare copy" in s for s in args):
                assert args[-4:] == ["single","Keep one installation (save space)","backup","Keep a dated backup as well"]
                if retention=="cancel":
                    return subprocess.CompletedProcess(args,1,"","")
                return subprocess.CompletedProcess(args,0,retention+"\n","")
            key="update" if any("Manage Flight Deck" in s for s in args) else "manual"
            return subprocess.CompletedProcess(args,0,key+"\n","")
        assert args[:2] == [sys.executable, '-I'] and args[2]=='flight.py'
        assert not active[0]
        if args[3]=='setup':
            events.append("setup")
            if fail is True:return subprocess.CompletedProcess(args,1,'','Setup fixture failed')
            (kwargs['cwd']/'ran').write_text('called')
        if args[3]=='templates' and fail=='templates':
            return subprocess.CompletedProcess(args,1,'','Template fixture failed')
        return subprocess.CompletedProcess(args,0,'','')

    with patch.dict(installer, get=reply,gui=lambda:desktop,message=lambda *args:None), patch.object(subprocess, 'run', command):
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
    simulate(home, good, retention='backup')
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

# Running another update should not need another permanent copy of the discs.
with TemporaryDirectory() as tmp:
    home=Path(tmp)
    simulate(home,good)
    deck=home/'SC-Deck'
    old=home/'SC-Deck-backup-previous'
    old.mkdir()
    (old/'important').write_bytes(b'keep me')
    files=['profile/PILOT.SAV','profile/MISSION.TO1','Roland/MT32_PCM.ROM','Projects/My mission.json']
    for name in files:
        (deck/name).parent.mkdir(exist_ok=True)
        (deck/name).write_bytes(name.encode())
    for desktop in ('kdialog','zenity'):
        events=[]
        try:
            simulate(home,good,running=True,events=events,desktop=desktop,retention='cancel')
        except installer['Cancelled']:
            assert not events
        else:raise AssertionError("Backup menu didn't cancel")
        simulate(home,good,running=True,desktop=desktop)
        assert list(home.glob('SC-Deck-backup-*'))==[old]
        assert all((deck/n).read_bytes()==n.encode() for n in files)
        assert (old/'important').read_bytes()==b'keep me'
    (deck/'DECK.COM').write_bytes(b'old menu')
    rejected(home,good,fail='templates')
    rollback,=set(home.glob('SC-Deck-backup-*'))-{old}
    assert (rollback/'DECK.COM').read_bytes()==b'old menu'
    assert all((rollback/n).read_bytes()==n.encode() for n in files)
    real_manager=installer['install_manager']
    def damaged(staged):
        real_manager(staged)
        (staged/'profile/PILOT.SAV').write_bytes(b'changed')
    with patch.dict(installer,install_manager=damaged):
        rejected(home,good)
    assert (deck/files[0]).read_bytes()==files[0].encode()
    assert set(home.glob('SC-Deck-backup-*'))=={old,rollback}
print("Verified single-copy updates, previous backup retention, cancellation and failure recovery.")

# An interrupted flight can leave a valid STICK.COM backup in Preview 10.
# A is an existing calibration, B was absent before the temporary controls.
options=bytes(range(15))+b'\x02'+bytes(range(16,50))
original_a=bytes(range(34))
controls=b'FD14\x03\x01'+original_a+b'\0'+bytes(34)
def interrupted(deck):
    profile=deck/'profile'
    profile.mkdir(exist_ok=True)
    for name,value in [('FDJOY.BAK',controls),('OPTIONS.CFG',options),
                       ('JOYA.DAT',bytes(34)),('JOYB.DAT',bytes(34)),
                       ('PILOT.SAV',b'campaign'),('PILOT.TO1',b'tactical')]:
        (profile/name).write_bytes(value)
    return profile

def restored(deck):
    p=deck/'profile'
    assert not (p/'FDJOY.BAK').exists()
    assert (p/'OPTIONS.CFG').read_bytes()==options[:15]+b'\x03'+options[16:]
    assert (p/'JOYA.DAT').read_bytes()==original_a and not (p/'JOYB.DAT').exists()
    assert (p/'PILOT.SAV').read_bytes()==b'campaign' and (p/'PILOT.TO1').read_bytes()==b'tactical'
    saved=next((deck/'Recovered controls').iterdir())
    assert (saved/'FDJOY.BAK').read_bytes()==controls and (saved/'OPTIONS.CFG').read_bytes()==options
    assert (saved/'JOYA.DAT').read_bytes()==(saved/'JOYB.DAT').read_bytes()==bytes(34)

for keep in ("single","backup"):
    with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
        home=Path(tmp)
        simulate(home,good)
        deck=home/'SC-Deck'
        profile=interrupted(deck)
        (deck/'flight.py').write_text('VERSION = "2.1.2"  # Preview 10\n')
        before=installer['kit_inventory'](deck)
        with patch.dict(installer,check_flight=lambda dest:None):
            # Even after restoration in the working folder, a failed kit check
            # must leave the current profile (including FDJOY.BAK) untouched.
            rejected(home,good,fail=True,retention=keep)
            assert installer['kit_inventory'](deck)==before
            events=[]
            simulate(home,good,running=True,retention=keep,events=events)
            assert events==['close','setup','start']
            restored(deck)
            assert len(list(home.glob('SC-Deck-backup-*')))==int(keep=='backup')
            if keep=='backup':
                assert next(home.glob('SC-Deck-backup-*/profile/FDJOY.BAK')).read_bytes()==controls

with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
    home=Path(tmp)
    simulate(home,good)
    deck=home/'SC-Deck'
    p=interrupted(deck)
    proc=home/'proc'
    (proc/'self').mkdir(parents=True)
    (proc/'self/comm').touch()
    task=proc/str(os.getpid()+1)
    task.mkdir()
    real_check=installer['check_flight']
    def check(dest):
        with patch.object(os,'getuid',return_value=task.stat().st_uid,create=True):
            real_check(dest,proc)
    with patch.dict(installer,check_flight=check):
        for name,argv in [('DOSBox.exe',b''),('Air.exe',b''),('python3',os.fsencode(deck/'Scenery/Engine/Air.exe'))]:
            (task/'comm').write_text(name)
            (task/'cmdline').write_bytes(b'proton\0'+argv+b'\0')
            events=[]
            rejected(home,good,running=True,events=events)
            assert not events and (p/'FDJOY.BAK').read_bytes()==controls
        (task/'comm').write_text('konsole')
        for bad in [controls[:-1],controls+b'!',b'fake'+controls[4:],
                    controls[:4]+b'\x04'+controls[5:],controls[:5]+b'\x02'+controls[6:],
                    controls[:40]+b'\x02'+controls[41:]]:
            (p/'FDJOY.BAK').write_bytes(bad)
            rejected(home,good,running=True,events=events)
            assert not events and (p/'FDJOY.BAK').read_bytes()==bad
        (p/'FDJOY.BAK').write_bytes(controls)
        (p/'OPTIONS.CFG').write_bytes(options[:-1])
        rejected(home,good,running=True,events=events)
        assert not events and (p/'FDJOY.BAK').read_bytes()==controls
        (p/'OPTIONS.CFG').write_bytes(options)
        def flight_started(staged):
            (task/'comm').write_text('Air.exe')
        with patch.dict(installer,install_manager=flight_started):
            rejected(home,good,retention='backup')
        assert (p/'FDJOY.BAK').read_bytes()==controls and (p/'JOYA.DAT').read_bytes()==bytes(34)
print("Verified interrupted flights, live game guards, malformed controls, rollback and both backup choices.")

# Air.exe temporarily selects the Roland driver in both config files. A
# campaign uses the main pair. Jump to Mission uses a generated pair instead.
music={"SC.CFG":b"=base.tre\r\n-ma\r\n-ds25\r\n","SCTO1.CFG":b"=addon.tre\r\n-ma\r\n-ds25\r\n"}
def session(home,mode):
    simulate(home,good)
    deck=home/'SC-Deck'
    p=interrupted(deck)
    drill=p/'DRILL12'
    drill.mkdir()
    (drill/'FD12.TAG').write_bytes(b'Flight Deck practice')
    (p/'FDHINT.DAT').write_bytes(b'FCM\xfb')
    for d in (p,drill):
        for n,data in music.items():
            (d/n).write_bytes(data)
    active=p if mode=='campaign' else drill
    if mode=='tactical':
        (active/'SC.CFG').write_bytes(music['SCTO1.CFG'])
    for n in music:
        (active/n).rename(active/(n+'.fd-roland'))
        (active/n).write_bytes((active/(n+'.fd-roland')).read_bytes().replace(b'-ma',b'-mr'))
    return deck,p,active

for mode in ('campaign','practice','tactical'):
    with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
        home=Path(tmp)
        deck,p,active=session(home,mode)
        previous={f.name:f.read_bytes() for f in active.glob('SC*.CFG*')}
        with patch.dict(installer,check_flight=lambda dest:None):
            simulate(home,good,running=True)
        restored(deck)
        for d in (p,p/'DRILL12'):
            for n,data in music.items():
                assert (d/n).read_bytes()==data and not (d/(n+'.fd-roland')).exists()
        recovery=next((deck/'Recovered settings').iterdir())/active.relative_to(p)
        assert all((recovery/n).read_bytes()==data for n,data in previous.items())
        assert (p/'FDHINT.DAT').read_bytes()==b'FCM\xfb'
        assert not installer['flight_settings'](p)

with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
    home=Path(tmp)
    deck,p,active=session(home,'campaign')
    (p/'FDJOY.BAK').unlink()  # Sound recovery must also work by itself.
    current=p/'SC.CFG'
    selected=current.read_bytes()
    with patch.dict(installer,check_flight=lambda dest:None):
        for broken in (selected+b'# changed',selected.replace(b'-ds25',b'-ds20'),b''):
            current.write_bytes(broken)
            before=installer['kit_inventory'](deck)
            events=[]
            rejected(home,good,running=True,events=events)
            assert not events and installer['kit_inventory'](deck)==before
        # Interrupt the switch between Air.exe's two file renames.
        current.write_bytes(selected)
        current.rename(p/'SC.CFG.fd-new')
        simulate(home,good)
        assert current.read_bytes()==music['SC.CFG'] and not (p/'SC.CFG.fd-new').exists()
        assert not installer['flight_settings'](p)
        # A stray practice copy should never be promoted to campaign settings.
        drill=p/'DRILL12'
        (drill/'SC.CFG').write_bytes(b'custom practice settings')
        (drill/'FD12.TAG').write_bytes(b'unrecognised')
        assert not installer['flight_settings'](p)
        (drill/'FD12.TAG').write_bytes(b'Flight Deck practice')
        before=installer['kit_inventory'](deck)
        rejected(home,good,fail=True)
        assert before==installer['kit_inventory'](deck)
        simulate(home,good,retention='backup')
        assert current.read_bytes()==(drill/'SC.CFG').read_bytes()==music['SC.CFG']
        assert next((deck/'Recovered settings').glob('*/DRILL12/SC.CFG')).read_bytes()==b'custom practice settings'
assert installer['roland_config'](b'-Mtest\nother\r-mb') is None
assert installer['roland_config'](b'\r-Mtest\nother\r')==b'\r-mr\nother\r'
print("Verified campaign and practice sound recovery, interrupted renames and mismatched settings.")

# A stopped flight leaves a joystick file, temporary Roland settings and
# possibly an abandoned menu update request. Recover offline before flying.
with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
    home=Path(tmp)
    for mode in ("campaign","practice","tactical"):
        case=home/mode
        deck,p,active=session(case,mode)
        slot=p/"FDUPD.DAT"
        slot.write_bytes(b"FDCHK162?"+b" "*132)
        with patch.dict(installer,check_flight=lambda dest:None):
            installer["settle_flight"](deck)
            restored(deck)
            assert not slot.exists() and not installer["flight_settings"](p)
            slot.write_bytes(b"custom")
            before=installer["kit_inventory"](deck)
            installer["settle_flight"](deck)
            assert installer["kit_inventory"](deck)==before
            interrupted(deck)
            installer["settle_flight"](deck)
            assert len(list((deck/"Recovered controls").iterdir()))==1
            # Simulate termination midway through a restore. A second pass
            # must still work, without writing to the user's saves.
            interrupted(deck)
            replace=os.replace
            def interrupt(src,dst):
                if Path(dst).name=="JOYA.DAT":raise OSError("stopped")
                return replace(src,dst)
            with patch.object(os,"replace",interrupt):
                try:installer["settle_flight"](deck)
                except OSError as exc:assert str(exc)=="stopped"
                else:raise AssertionError("Expected interrupted recovery")
            assert (p/"FDJOY.BAK").is_file()
            installer["settle_flight"](deck)
            assert (p/"JOYA.DAT").read_bytes()==original_a and not (p/"FDJOY.BAK").exists()
            assert slot.read_bytes()==b"custom"
print("Verified repeated Steam exits, interrupted recovery and stale menu requests.")

# Real directory trees under a disposable Home. Never run any backed-up code.
# Cleanup must work with Steam open and no connection or extra staging space.
def cleanup_fixture(home, name='SC-Deck'):
    simulate(home,good)
    current=home/'SC-Deck'
    if current.name!=name:
        current.rename(home/name)
        current=home/name
    (current/'profile').mkdir()
    (current/'profile/PILOT.SAV').write_bytes(b'current')
    (current/'profile/CD.ISO').write_bytes(b'stand-in'*1024)
    (current/'profile/EXTRA.TO1').write_bytes(b'tactical')
    return current

def cleanup_copy(dest, serial, kind='backup'):
    folder=dest.with_name(dest.name+'-'+kind+'-20261224-172300-%06d'%serial)
    shutil.copytree(dest,folder)
    (folder/'profile/PILOT.SAV').write_text('older %d'%serial)
    (folder/'profile/PILOT.fdname').write_text('Earlier pilot')
    (folder/'profile/TMPSAV.TM1').write_bytes(b'session')
    (folder/'profile/MISN2OP.IFF').write_bytes(b'state')
    (folder/'profile/Roland').mkdir()
    (folder/'profile/Roland/test.ROM').write_bytes(b'dummy')
    (folder/'my mission.json').write_text('{}')
    return folder

def cleanup_run(home, dest, *replies, confirm_hook=None):
    answers=iter(replies)
    def never(*a, **kw):raise AssertionError("Cleanup shouldn't download, launch a kit or change Steam")
    def pick(question,options):
        key=next(answers)
        assert key in dict(options), (key,question,options)
        if question.startswith('Old backups'):
            assert options[0][0]=='back' and 'KiB' in options[1][1]
        if question.startswith('Remove permanently?') and confirm_hook:
            confirm_hook()
        return key
    with patch.dict(installer,choose=pick,gui=lambda:None,integrate=never,download=never,
                    pause_steam=never,run_kit=never,steam_running=lambda:True):
        install(home,["--folder",str(dest)])
    assert next(answers,None) is None

with TemporaryDirectory() as tmp,redirect_stdout(io.StringIO()):
    home=Path(tmp).resolve()
    dest=cleanup_fixture(home)
    old=cleanup_copy(dest,1)
    other=cleanup_copy(dest,2,'removed')
    before=installer['kit_inventory'](dest)
    cleanup_run(home,dest,'backups','back','exit')
    cleanup_run(home,dest,'backups','all','cancel','exit')
    assert old.exists() and other.exists() and not list(home.glob('*-saved-files-*'))
    cleanup_run(home,dest,'backups','0','yes')
    assert not old.exists() and other.exists() and installer['kit_inventory'](dest)==before
    recovery,=home.glob('SC-Deck-saved-files-*')
    rescued=recovery/old.name/'profile'
    assert (rescued/'PILOT.SAV').read_text()=='older 1'
    assert (rescued/'PILOT.fdname').read_text()=='Earlier pilot'
    assert (rescued/'EXTRA.TO1').read_bytes()==b'tactical'
    assert (rescued/'TMPSAV.TM1').read_bytes()==b'session'
    assert (rescued/'MISN2OP.IFF').read_bytes()==b'state'
    assert (rescued/'Roland/test.ROM').read_bytes()==b'dummy'
    assert (rescued.parent/'my mission.json').is_file() and not (rescued/'CD.ISO').exists()
    newer=cleanup_copy(dest,3)
    cleanup_run(home,dest,'backups','all','yes',confirm_hook=lambda:cleanup_copy(dest,4))
    assert not other.exists() and not newer.exists()
    assert len(list(home.glob('SC-Deck-backup-*')))==1
    assert len(list(home.glob('*-saved-files-*/*/profile/PILOT.SAV')))==3
    assert installer['kit_inventory'](dest)==before

with TemporaryDirectory() as tmp,redirect_stdout(io.StringIO()):
    home=Path(tmp).resolve()
    dest=cleanup_fixture(home,'My [SD] kit')
    old=cleanup_copy(dest,1)
    marker=installer['records'](home)/'12/installed.json'
    marker.parent.mkdir(parents=True,exist_ok=True)
    marker.write_text(json.dumps({'shortcut':{'exe':'"'+str(old/'Flight Deck.sh')+'"'}}))
    bad=cleanup_copy(dest,2)
    (bad/'STRIKE.EXE').touch()
    invalid=cleanup_copy(dest,3).rename(home/'My [SD] kit-backup-20260230-172300-000003')
    unrelated=home/'My [SD] kit-backup-20261224-172300-000005'
    unrelated.mkdir()
    if os.name=='posix':
        (home/'My [SD] kit-backup-20261224-172300-000006').symlink_to(dest)
        linked=cleanup_copy(dest,7)
        (linked/'link').symlink_to(dest/'profile')
    eligible=cleanup_copy(dest,8)
    before=installer['kit_inventory'](dest)
    try:
        cleanup_run(home,dest,'backups','0','yes',confirm_hook=lambda:(eligible/'extra').touch())
    except ValueError as err:assert 'changed' in str(err)
    else:raise AssertionError("A changed backup was removed")
    with patch('shutil.copyfileobj',side_effect=OSError('no space')):
        try:cleanup_run(home,dest,'backups','0','yes')
        except OSError as err:assert 'no space' in str(err)
        else:raise AssertionError("Backup lost after save copy failed")
    assert (eligible/'profile/PILOT.SAV').read_text()=='older 8'
    assert not list(home.glob('*-saved-files-*')) and not list(home.glob('.flight-deck-recovery-*'))
    cleanup_run(home,dest,'backups','0','yes')
    assert not eligible.exists() and all(p.exists() for p in (old,bad,invalid,unrelated))
    if os.name=='posix':assert (linked/'link').is_symlink()
    assert installer['kit_inventory'](dest)==before
print("Verified backup selection, cancellation, both campaigns, older saves, custom folders and failure safety.")

# A click on the positive button must work even when stdout is empty.
# The Cancel button and closing the window must leave the client untouched.
for desktop in ("kdialog","zenity"):
    with TemporaryDirectory() as tmp:
        events=[]
        simulate(Path(tmp), good, running=True, desktop=desktop, events=events)
        assert events==["close","setup","start"]
    for status in (1,2,5):
        with TemporaryDirectory() as tmp:
            events=[]
            try:
                simulate(Path(tmp),good,running=True,desktop=desktop,answer=status,events=events)
            except installer["Cancelled"] as e:
                assert "No shutdown request" in str(e)
            else:
                raise AssertionError("Cancellation ignored")
            assert not events and not (Path(tmp)/"SC-Deck").exists()
print("Verified direct Steam confirmation with empty output, cancel and window close on both desktops.")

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
    # Dismiss the local diagnostic before leaving the maintenance menu.
    keys=iter(["update","digital","exit","exit"])
    with patch.object(Path,"home",return_value=home),patch.dict(installer,get=dns,choose=lambda *a:next(keys),message=lambda v,*a:messages.append(v),
                    pause_steam=lambda *a: (_ for _ in ()).throw(AssertionError("Premature shutdown"))),patch("time.sleep"):
        install(home)
    assert len(calls)==3 and 'DNS' in messages[0] and pilot.read_bytes()==b'keep'
    assert "DNS" in (home/".local/state/strike-commander-flight-deck/last-error.txt").read_text("utf8")
    assert not list(home.glob('SC-Deck-backup-*'))
    assert (dest/'Manage Flight Deck.sh').is_file()
    assert (dest/'.flight-deck-manager.py').read_text('utf8')==payload
    events=[]
    choices=iter(["repair","manual","backup"])
    with patch.dict(installer,get=dns,choose=lambda *a:next(choices),message=lambda *a:None,
                    steam_running=lambda:False,run_kit=lambda *args:events.append(args[2])):
        for name in ('STRIKE.EXE','CD.ISO','FLOPPY.ISO','BUILD.TXT','DOSBOX/dosbox.conf','SCCD.EXE',
                     'JEMM.OVL','LILTRE.TRE','MENU.EXE','OPTTEST.EXE','TOPTTST1.EXE','SC.CFG',
                     'SCTO1.CFG','DOSBOX/DOSBox.exe','DOSBOX/SDL_net.dll','OPTIONS.CFG'):
            (dest/'profile'/name).parent.mkdir(exist_ok=True)
            (dest/'profile'/name).touch()
        interrupted(dest)
        (dest/'profile/PILOT.SAV').write_bytes(b'keep')
        with patch.dict(installer,check_flight=lambda dest:None):
            install(home)
        assert not (dest/'profile/FDJOY.BAK').exists() and (dest/'profile/JOYA.DAT').read_bytes()==original_a
    assert len(calls)==3 and events==['setup','verify','templates']
    assert (dest/'profile/DECK.COM').read_bytes()==b'menu' and pilot.read_bytes()==b'keep'
    assert next(home.glob("SC-Deck-backup-*/profile/PILOT.SAV")).read_bytes()==b'keep'
    choices=iter(["repair","manual","single"])
    with patch.dict(installer,get=dns,choose=lambda *a:next(choices),message=lambda *a:None,
                    steam_running=lambda:False,run_kit=lambda *args:None):
        install(home)
    assert len(list(home.glob('SC-Deck-backup-*')))==1 and pilot.read_bytes()==b'keep'
    choices=iter(["uninstall","cancel"])
    with patch.dict(installer,gui=lambda:None,choose=lambda *a:next(choices)):
        try:install(home)
        except installer['Cancelled']:pass
        else:raise AssertionError("Cancellation ignored")
    assert pilot.exists()
    choices=iter(["uninstall","backup","yes"])
    with patch.dict(installer,gui=lambda:None,choose=lambda *a:next(choices),message=lambda *a:None,steam_running=lambda:False):
        install(home)
    assert not dest.exists() and next(home.glob("SC-Deck-removed-*/profile/PILOT.SAV")).read_bytes()==b'keep'
print("Verified DNS retries, offline repair, cancellation and uninstall with backup.")

# Exercise permanent deletion only inside this disposable, simulated Home.
with TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()
    simulate(home,good)
    dest=home/"SC-Deck"
    (dest/"profile").mkdir()
    pilot=dest/"profile/PILOT.SAV"
    pilot.write_bytes(b"pilot")
    for name in ("roland_helper.py","Roland setup.sh"):(dest/name).touch()
    (dest/"flight.py").write_text('VERSION = "2.1.2"  # Preview 10\n')
    assert installer["installed_version"](dest)==" v2.1.2 Preview 10"
    link=home/"Desktop/Flight Deck - Roland setup.desktop"
    desktop=installer["roland_desktop"]
    link.parent.mkdir()
    link.write_text("other program")
    assert "Roland setup.sh" in desktop(home,dest)
    assert link.read_text()=="other program"
    link.unlink()
    assert "desktop" in desktop(home,dest)
    assert link.read_bytes().startswith(b"[Desktop Entry]") and "roland_helper.py" in link.read_text()
    desktop(home,dest,True)
    assert not link.exists()
    desktop(home,dest)
    older=home/"SC-Deck-removed-previous"
    older.mkdir()
    for response in ("cancel","yes"):
        choices=iter(["uninstall","delete",response])
        with patch.dict(installer,gui=lambda:None,choose=lambda *a:next(choices),message=lambda *a:None,steam_running=lambda:False):
            try:install(home)
            except installer["Cancelled"]:
                assert response=="cancel" and pilot.read_bytes()==b"pilot" and link.exists()
            else:
                assert response=="yes" and not dest.exists() and not link.exists()
    assert list(home.glob("SC-Deck-removed-*"))==[older]
    assert (home/".local/share/Steam/steamapps/common/Strike Commander/STRIKE.EXE").exists()
print("Verified desktop shortcut ownership, uninstall cancellation, deletion and older backup retention.")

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

# Konsole normally has 80 columns, but a split terminal may have far fewer.
# Capture the actual escape sequences. Do not depend on the CI runner's TTY.
class Konsole(io.StringIO):
    def isatty(self):
        return True

    def write(self, text):
        if " 50%" in text:
            half.set()
        return super().write(text)

half = threading.Event()
ansi = re.compile(r"\x1b\[[0-9;]*m")
for columns in (38, 67, 69, 80, 120):
    out = Konsole()
    with patch.dict(os.environ, TERM="xterm-256color", COLUMNS=str(columns), NO_COLOR=""), redirect_stdout(out):
        installer["intro"]()
        banner = ansi.sub("",out.getvalue())
        assert max(map(len,banner.splitlines())) < columns
        assert "/\\" in banner and "STRIKECOMMANDER" in banner.replace(" ","")
        if columns==80:
            with installer["activity"]("Download the kit", 1024) as progress:
                progress(512)
                assert half.wait(4), "No redraw during transfer"
                progress(1024)
        with installer["activity"]("Size test", 1024) as progress:
            progress(1024)
        with installer["activity"]("An operation with a long name "*6):
            pass
    text = out.getvalue()
    assert "\033[" in text and "100%" in text
    assert all(len(frame)<columns for frame in ansi.sub("", text).splitlines() if frame.startswith("  ") and "[OK" not in frame)
with patch.dict(os.environ, TERM="xterm", NO_COLOR="1"),redirect_stdout(Konsole()) as out:
    installer["intro"]()
    assert "\033" not in out.getvalue()
with redirect_stdout(io.StringIO()) as out, TemporaryDirectory() as tmp:
    simulate(Path(tmp),good)
    lines=out.getvalue()
    assert "\r" not in lines and "\033" not in lines
    assert "Flight Deck v2.1.4-preview.1" in lines and "100%" in lines and "Verified file size" in lines
with redirect_stdout(io.StringIO()) as out, TemporaryDirectory() as tmp:
    rejected(Path(tmp), good, digest="0"*64)
    assert "Verified file size" not in out.getvalue() and "[READY" not in out.getvalue()
print("Verified ASCII art, live byte counts, colour opt-out, plain logs, and failed checksums.")

# Keep the actual labels short enough for a Deck. The maintenance window must
# not grow with the length of a home folder. The full path is still logged.
for app in ("kdialog","zenity"):
    with TemporaryDirectory() as tmp:
        dest=Path(tmp)/("a"*72)
        dest.mkdir()
        (dest/"flight.py").write_text('VERSION = "2.1.0"\n')
        with patch.dict(installer, gui=lambda:app),redirect_stdout(io.StringIO()) as out:
            with patch.object(subprocess,"run",return_value=subprocess.CompletedProcess([],0,"repair\n","")) as ui:
                assert installer["action_for"](installer["installed_version"](dest))=="repair"
                args=ui.call_args.args[0]
                assert str(dest) not in " ".join(args)
                assert any("Installed on this device   Flight Deck v2.1.0" in a for a in args)
                assert "Cancel" not in args and max(len(line) for a in args for line in a.splitlines())<=48
                assert args[-14:-12]==["update","Install 2.1.4 Preview 1 from GitHub"]
                assert "Rumble Lab and diagnostic reports" in args
                assert args[-2:]==["exit","Exit without changes"]
                if app=="kdialog":
                    assert args[args.index("--geometry")+1]=="600x444"
                else:
                    assert "--width=600" in args and "--height=444" in args
# Reopening the menu after Check is not a second discovery or download.
with TemporaryDirectory() as tmp:
    home=Path(tmp)
    simulate(home,good)
    (home/'SC-Deck/flight.py').write_text('VERSION = "2.0.0"\n')
    for decision in ("exit",installer["Cancelled"]()):
        replies=iter(["check",decision])
        def pick(*args):
            answer=next(replies)
            if isinstance(answer,Exception):raise answer
            return answer
        def unexpected(*args):
            raise AssertionError("Local check and exit must not download or close Steam")
        with patch.dict(installer,choose=pick,health=lambda *a:"checked",message=lambda *a:None,
                        get=unexpected,pause_steam=unexpected),redirect_stdout(io.StringIO()) as out:
            install(home)
        report=out.getvalue()
        assert report.count("v2.0.0")==1 and "[EXIT" in report and "Cancelled" not in report
print("Verified compact Deck menus, installed version, local check and clean exit.")

# Keep launch instructions and optional tools in two short groups. No markup
# in the terminal and no unescaped user data in a formatted dialogue.
for mode in ("analogue","digital","manual"):
    welcome,bold=installer["welcome"](mode,"On your desktop Asset Studio on your desktop",True)
    assert len(welcome.splitlines())<=8 and max(map(len,welcome.splitlines()))<=48
    assert "\n\nOn your desktop\n" in welcome
    assert all(word in welcome for word in ("Asset Studio","Roland setup","MT-32","CM-32L","Strike Commander - Flight Deck"))
    assert ("add Flight Deck.sh" in welcome)==(mode=="manual")
    assert "On your desktop" not in installer["welcome"](mode,"Run the script",True)[0]
    assert "Roland setup" not in installer["welcome"](mode,"",False)[0]
    help_text = installer["launch_instructions"](mode)
    assert "Strike Commander - Flight Deck" in help_text and "without the Flight Deck fixes" in help_text
    assert ("add Flight Deck.sh" in help_text)==(mode=="manual")
    summary = "Updated Flight Deck from v2.0.0 to v2.1.0.\n\n"+help_text
    for app in ("kdialog","zenity"):
        with patch.dict(installer, gui=lambda:app), patch.object(subprocess,"run") as ui, redirect_stdout(io.StringIO()):
            installer["message"]("Setup paths", False, summary)
            assert ui.call_args.args[0][-1]==summary
            installer["message"](help_text,False,welcome,"Flight Deck  ·  Ready to fly",bold)
            cmd=ui.call_args.args[0]
            assert "<b>Strike Commander - Flight Deck</b>" in cmd[-1]
            assert ("<br><br>" if app=="kdialog" else "\n\n") in cmd[-1]
            assert "--no-markup" not in cmd
print("Verified the complete Steam launch instructions in both desktop dialogues.")

# Exercise the actual shell, Python -I, local manager, menu and Steam writer
# on Linux. The placeholder game cannot fly. No Steam login or internet needed.
if sys.platform.startswith("linux") and os.geteuid()!=0:
    # Exercise the actual Steam entry point on Linux. The fake game writes
    # the same tiny session files and blocks on stdin so we can stop it
    # without touching Steam, DOSBox or any running game.
    with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
        home=Path(tmp)
        deck,p,active=session(home,"campaign")
        start=deck/'Flight Deck.sh'
        start.write_text('#!/bin/bash\nset -eu\ncd -- "$(dirname -- "$0")"\nexec python3 -I ./flight.py shortcut\n')
        installer["bind_client"](deck,None)
        assert start.read_bytes()==(repo/'SC-Deck/Flight Deck.sh').read_bytes()
        installer["install_manager"](deck)
        (deck/"flight.py").write_text("""import os,sys,json
from pathlib import Path
def main(args):
    assert args==['shortcut']
    assert str(next(clients()))==json.loads(Path('.flight-deck.json').read_text())['steam']
    p=Path('profile')
    assert not (p/'FDJOY.BAK').exists() and not (p/'FDUPD.DAT').exists()
    assert not (p/'SC.CFG.fd-roland').exists()
    assert b'-ma' in (p/'SC.CFG').read_bytes()
    assert (p/'OPTIONS.CFG').read_bytes()[15]==3
    assert (p/'PILOT.SAV').read_bytes()==b'campaign'
    if os.environ.get('STOP_TEST'):
        (p/'FDUPD.DAT').write_bytes(b'FDCHK162?'+b' '*132)
        (p/'FDJOY.BAK').write_bytes(%r)
        (p/'OPTIONS.CFG').write_bytes(%r)
        (p/'JOYA.DAT').write_bytes(bytes(34))
        (p/'JOYB.DAT').write_bytes(bytes(34))
        original=(p/'SC.CFG').read_bytes()
        (p/'SC.CFG.fd-roland').write_bytes(original)
        (p/'SC.CFG').write_bytes(original.replace(b'-ma',b'-mr'))
        print('flying',flush=True)
        sys.stdin.read()
""" % (controls,options))
        env=dict(os.environ,HOME=str(home),DISPLAY='',WAYLAND_DISPLAY='')
        import select
        for how in ("terminate","kill","return"):
            with subprocess.Popen([start],env=dict(env,STOP_TEST="true"),text=True,
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as running:
                # Flight recovery can also print a short report on startup.
                assert select.select([running.stdout],[],[],10)[0]
                for line in running.stdout:
                    if line.strip()=="flying":break
                else:raise AssertionError("The test flight didn't start")
                attempt=subprocess.run([start],env=env,text=True,capture_output=True,timeout=10)
                assert attempt.returncode!=0 and "already running" in attempt.stderr,attempt
                assert (p/'FDJOY.BAK').exists() and (p/'SC.CFG.fd-roland').exists()
                if how=="return":running.stdin.close()
                else:getattr(running,how)()
                running.wait(timeout=10)
                assert (p/'FDJOY.BAK').exists()==(how!="return")
            retry=subprocess.run([start],env=env,capture_output=True,text=True,timeout=10)
            assert retry.returncode==0,retry
            restored(deck)
            assert not (p/'FDUPD.DAT').exists() and not installer['flight_settings'](p)
    print("Verified Steam shortcut recovery on Linux after SIGTERM, SIGKILL and return, and blocked duplicate launches.")
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        client=steam(home)
        dest=home/'SC-Deck'
        # Use the real Linux process list. This child only waits for EOF on
        # stdin. Its final argument is the path Proton would be launching.
        with subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()",
                               str(dest/"profile/DOSBOX/DOSBox.exe")],stdin=subprocess.PIPE) as game:
            try:
                installer['check_flight'](dest)
            except ValueError as exc:
                assert 'still running under Proton' in str(exc)
            else:
                raise AssertionError("Missed a live game command")
            finally:
                game.stdin.close()
        installer['check_flight'](dest)
        print("Verified the live flight guard on Linux before and after process exit.")
        dest.mkdir()
        shutil.copytree(repo/'SC-Deck/Library',dest/'Library')
        for name in ['steam_setup.py','shortcuts.py','Flight Deck.sh','Setup.sh','Asset Studio.sh',
                     'asset_studio.py','roland_helper.py','Roland setup.sh']:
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
        # Simulate the desktop tools at their executable boundary. In particular
        # no shell confirmation program should have to print the word "yes".
        mock.write_text("""#!/bin/bash
case "$*" in
    *"--menu Uninstall"*) echo backup ;;
    *"--menu Manage"*) echo "$ACTION" ;;
    *"--menu Old backups"*) echo 0 ;;
    *"--menu Repair"*) echo analogue ;;
    *"--menu Keep a spare copy"*) echo single ;;
    *"--yesno "*) echo confirm >> "$HOME/log"; exit "$DECISION" ;;
    *"--warningyesno "*) exit 0 ;;
    *"--msgbox "*) echo "$*" > "$HOME/message"; exit 0 ;;
    *) exit 42 ;;
esac
""")
        mock.chmod(0o755)
        for name,script in [("pgrep",'test -f "$HOME/running"'),
                            ("steam",'''if [[ "$1" == "-shutdown" ]]; then
    echo close >> "$HOME/log"
    mv "$HOME/running" "$HOME/stopped"
else
    mv "$HOME/stopped" "$HOME/running"
    echo start >> "$HOME/log"
fi''')]:
            path=bindir/name
            path.write_text("#!/bin/bash\n"+script+"\n")
            path.chmod(0o755)
        env=dict(os.environ,HOME=str(home),PATH=str(bindir)+':'+os.environ["PATH"],DISPLAY=':99',
                 ACTION='repair',DECISION='1')
        for key in ("STEAM_COMPAT_CLIENT_INSTALL_PATH","STEAM_ROOT","STEAM_DIR","XDG_DATA_HOME"):
            env.pop(key,None)
        (home/'running').touch()
        def launch_installer(script):
            result=subprocess.run(['bash',str(script)],env=env,timeout=30,capture_output=True,text=True)
            assert result.returncode==0,(result.stdout,result.stderr)
            return result
        result=launch_installer(repo/'site/install.sh')
        assert 'No shutdown request' in result.stdout and (home/'running').exists()
        assert (home/'log').read_text().splitlines()==['confirm']
        assert not installer['integration_found'](home,dest,client,'12')
        env['DECISION']='0'
        result=launch_installer(repo/'site/install.sh')
        assert installer['integration_found'](home,dest,client,'12'),result
        assert 'Offline repair' in result.stdout and 'No download' in result.stdout
        assert 'Restarting Steam' in result.stdout and '[READY' in result.stdout
        assert not list(home.glob('SC-Deck-backup-*'))
        console=result.stdout.split('[READY')[-1]
        popup=(home/'message').read_text()
        assert "Steam, open Library → Non-Steam" in console
        assert "without the Flight Deck fixes" in console
        assert "Steam → Library → Non-Steam" in popup
        assert "The original shortcut skips the fixes." in popup
        assert "<br><br><b>On your desktop</b>" in popup
        for output in (console,popup):
            assert "Strike Commander - Flight Deck" in output
            assert "Asset Studio" in output and "Roland setup" in output and "MT-32" in output
        for tool in ("Asset Studio","Roland setup"):
            assert (home/"Desktop"/("Flight Deck - "+tool+".desktop")).is_file()
        import time
        def wait_start(expected):
            for _ in range(150):
                if (home/'log').read_text().splitlines()==expected:break
                time.sleep(0.02)
            assert (home/'log').read_text().splitlines()==expected
            assert (home/'running').is_file()
        wait_start(['confirm','confirm','close','start'])
        env['ACTION']='remove'
        launch_installer(dest/'Manage Flight Deck.sh')
        wait_start(['confirm','confirm','close','start','confirm','close','start'])
        assert not installer['integration_found'](home,dest,client,'12') and dest.exists()
        env["ACTION"]="repair"
        launch_installer(dest/"Manage Flight Deck.sh")
        assert installer["integration_found"](home,dest,client,"12")
        (dest/"profile").mkdir(exist_ok=True)
        (dest/"profile/PILOT.SAV").write_bytes(b"preserve")
        old=cleanup_copy(dest,1)
        env["ACTION"]="backups"
        log_before=(home/'log').read_bytes()
        launch_installer(dest/"Manage Flight Deck.sh")
        assert (home/'log').read_bytes()==log_before and (home/'running').exists()
        assert not old.exists() and (dest/'profile/PILOT.SAV').read_bytes()==b'preserve'
        assert next(home.glob('SC-Deck-saved-files-*/*/profile/PILOT.SAV')).read_text()=='older 1'
        env["ACTION"]="uninstall"
        launch_installer(dest/"Manage Flight Deck.sh")
        assert not dest.exists() and not installer["integration_found"](home,dest,client,"12")
        assert next(home.glob("SC-Deck-removed-*/profile/PILOT.SAV")).read_bytes()==b"preserve"
        assert not list((home/"Desktop").glob("Flight Deck*.desktop"))
        print("Verified repair, confirmation, Steam restart, offline manager, shortcut removal and uninstall with pilot backup on Linux.")
