"""Exercise the one-line installer's exact Python payload against local release fixtures."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch
import zipfile

source = (Path(__file__).resolve().parents[1] / 'site/install.sh').read_text(encoding='utf-8')
payload = source.split("<<'FLIGHT_DECK_PYTHON'\n")[1].split('\nFLIGHT_DECK_PYTHON')[0]
installer = {'__name__':'installer'}
exec(compile(payload, 'site/install.sh', 'exec'), installer)
install = installer['install']


def archive(extra=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        entries = [('SC-Deck/Setup.sh', 'printf called > ran'), ('SC-Deck/DECK.COM', 'menu'),
                   ('SC-Deck/flight.py', 'launcher')]
        if extra:
            entries.append((extra, 'refused'))
        for name, text in entries:
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100755 << 16
            z.writestr(info, text.encode())
    return buf.getvalue()


def simulate(home, data, digest=None, blocked=False, running=False, fail=False, events=None):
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
    real_run = subprocess.run
    def command(args, **kwargs):
        if args[0] == 'pgrep':
            return subprocess.CompletedProcess(args, 0 if active[0] else 1)
        assert args == ['bash', './Setup.sh'] and kwargs['cwd'] == home / 'SC-Deck'
        assert not active[0]
        events.append("setup")
        if fail:
            return subprocess.CompletedProcess(args, 1)
        if os.name == 'posix':
            return real_run(args, **kwargs)
        (kwargs['cwd'] / 'ran').write_text('called')
        return subprocess.CompletedProcess(args, 0)

    with patch.dict(installer, get=reply), patch.object(subprocess, 'run', command):
        with patch.object(os, "getuid", return_value=1000, create=True), patch.object(subprocess, "Popen", pop), patch("shutil.which", return_value="/mock/steam"), patch("time.sleep"):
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
    assert not list(home.iterdir())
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
    assert events == ['close'] and not list(Path(tmp).iterdir())
    root = Path(tmp)
    folder = root/'SC-Deck'
    marker = root/'.local/state/strike-commander-flight-deck/12/installed.json'
    conf = root/'.local/share/Steam/userdata/12/config/localconfig.vdf'
    marker.parent.mkdir(parents=True)
    conf.parent.mkdir(parents=True)
    import shlex
    option = json.dumps('python3 -I '+shlex.quote(str((folder/'flight.py').resolve()))+' play %command%')
    marker.write_text(json.dumps(dict(value=option)))
    assert not installer['integration_found'](root,folder)
    conf.write_text('"LaunchOptions"  '+option)
    assert installer['integration_found'](root,folder)
print('Checked Steam shutdown, restart, failed setup, timeout, download failure and integration detection.')
