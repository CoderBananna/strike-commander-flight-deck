"""Desktop Mode companion. Uses the local profile created by Setup.sh."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import hashlib
import json
import secrets
import sys
import time
import webbrowser

ROOT = Path(__file__).resolve().parent
BLOCK = 1024 * 1024
MIME = {'.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript',
        '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.json': 'application/json', '.wasm':'application/wasm'}
STATIC = ('index.html studio.css studio.js workshop.css workshop.js objects.css objects.js '
          'designer.css designer.js compiler.js radio.js inbound.js brief-view.css brief-view.js campaign.js squadron.js campaigns.js campaigns.css maps.css maps.js cinema.css cinema.js music.js music.css score.js media.js theatre.js player.js munt.wasm opl.wasm stats.json mark.svg').split()


LIBRARY = {"Asset Studio.txt","Manual.html","Controls.html","History.html","Briefings.html","Campaign comparison.html",
           "Campaign shots.csv","Designer.jpg","Routes.jpg","StrikeCommander.png"}
MIME.update({".png":"image/png",".jpg":"image/jpeg",".csv":"text/csv; charset=utf-8"})

def verified(profile):
    disc, tree = profile / 'CD.ISO', profile / 'LILTRE.TRE'
    if not disc.is_file() or not tree.is_file() or tree.stat().st_size != 8034056:
        raise ValueError('Run Setup.sh first, or select a prepared Flight Deck profile.')
    digest = hashlib.sha256()
    with disc.open('rb') as f:
        for data in iter(lambda: f.read(BLOCK), b''):
            digest.update(data)
    if digest.hexdigest() != 'c16e55df4680367579c901d0e39180fa8e0b6dc5763e2a45f6c929e5d8b31365':
        raise ValueError('Select a Flight Deck profile with a verified CD.ISO.')
    return {'iso': disc, 'tre': tree}


def assets():
    folder = ROOT / 'Studio'
    if not folder.is_dir():
        folder = ROOT.parent / 'studio'
        icon, fonts = ROOT.parent / 'site/mark.svg', ROOT.parent / 'docs/assets/fonts'
    else:
        icon, fonts = folder / 'mark.svg', folder / 'fonts'
    out = {name: folder / name for name in STATIC}
    out['library.js'] = ROOT/'library.js'
    out['relay.json'] = ROOT / 'Examples/Silent Relay II.json' if folder == ROOT / 'Studio' else folder / 'Silent Relay II.json'
    out['ridge.json'] = ROOT / 'Examples/Ridge Patrol.json' if folder == ROOT / 'Studio' else folder / 'Ridge Patrol.json'
    out.update({'mark.svg': icon, 'missions.json': ROOT / 'Missions.json'})
    out.update({'fonts/' + path.name: path for path in fonts.glob('*.woff2')})
    return out



# Only this Studio session can request exports, FFmpeg or a ROM import. No user
# filenames, destination paths, shell commands or codec flags cross the API.
import os, shutil, subprocess, struct, tempfile, threading, re
FILMS = {str(n) for n in (1,2,3,5,12,14,15,16,17,20,33,34,36,101,102,103)}
INPUTS = {
 "SCCD.EXE":"5dbfe18c528f51b9b1b0c989c1578cb297ba56c64038be7ca9d903dd88e93d01",
 "OPTTEST.EXE":"e8c47cfea7cd280b24d9bdb5c5be66e92447da5a3f7082cf8e6dbb4524eaa1f1",
 "TOPTTST1.EXE":"98ec6747a80837e0efb8084cabb86f97076816caebb1903d9da14e15cb308034",
 "LILTRE.TRE":"ac1ae00c3873c50d69d1cc1871b9ff24b187df87967c2da51214cdf7971578de",
 "JEMM.OVL":"fcdcd5f2aa0134e98063d9c888f9ad16937709dedb10c6c0b5a273301e2be10e"
}

def check_media(ok):
    if not ok:
        raise ValueError('Check the CD files and the complete Flight Deck kit.')

def drop_roms(srv, work, data):
    check_media(len(data)>=5 and data[:4]==b'FDR1' and 0<data[4]<=32)
    files=[]
    pos=5
    for i in range(data[4]):
        kind, size=struct.unpack_from('<BI',data,pos)
        pos+=5
        check_media((kind==0 and 0<size<=1048576 or kind==1 and data[4]==1 and 0<size<=33554432) and pos+size<=len(data))
        path=work/(str(i)+('.zip' if kind else '.rom'))
        path.write_bytes(data[pos:pos+size])
        files.append(path)
        pos+=size
    check_media(pos==len(data))
    imported=srv.flight.import_roms(srv.profile,files)
    check_media(imported)
    return 'application/json',json.dumps({'imported':imported}).encode()

def movie_command(srv):
    engine=ROOT/'Scenery'/'Engine'
    check_media((engine/'Cinema.exe').is_file())
    manifest=(engine.parent/'scenery.sha256').read_text('ascii').splitlines()
    check_media(any(line.endswith(' Cinema.exe') for line in manifest))
    for row in manifest:
        sha,name=row.split(" ",1)
        check_media(re.fullmatch(r"[\w.+-]+",name) and srv.flight.digest(engine/name)==sha)
    env=os.environ.copy()
    cmd=[str(engine/'Cinema.exe')]
    if os.name!='nt':
        # Use a private Proton prefix, never the running game's prefix.
        prefix=Path.home()/'.local/share/strike-commander-flight-deck/cinema'
        cmd=srv.flight.shortcut_command(srv.flight.clients(),prefix,env)[:-1]+cmd
    return cmd,env

def render_movie(srv,work,scene,card,cmd,env):
    key=(scene,card)
    if srv.last_film and srv.last_film[0]==key:
        return srv.last_film[1]
    srv.last_film=None
    for name,sha in INPUTS.items():
        shutil.copyfile(srv.profile/name, work/name)
        check_media(srv.flight.digest(work/name)==sha)
    defaults=srv.profile/'OPTDFLT.CFG'
    if defaults.is_file() and defaults.stat().st_size==50:
        for name in ('OPTIONS.CFG','OPTDFLT.CFG'):
            shutil.copyfile(defaults,work/name)
    shutil.copyfile(srv.profile/'CD.ISO',work/'CD.ISO')
    check_media(srv.flight.digest(work/'CD.ISO')==srv.flight.CD)
    (work/'soundfonts').mkdir()
    if card!='adlib':
        pair=srv.flight.roland_files(srv.profile,card)
        check_media(pair)
        (work/'Roland/soundfonts').mkdir(parents=True)
        for file in pair[1]:
            shutil.copyfile(file,work/'Roland'/file.name)
    (work/'film.job').touch()
    subprocess.run(cmd+[scene,card],env=env,cwd=work,check=True,timeout=210,stdout=subprocess.DEVNULL)
    data=(work/'film.fd').read_bytes()
    magic,video,rate,count=struct.unpack_from('<4sIII',data)
    check_media(magic==b'FDC8' and rate==44100 and 16+video+4*count==len(data))
    srv.last_film=(key,data)
    return data

def media(srv,name,work,body):
    if name=="enable-exports" and not body:
        srv.exports.install()
        return "application/json",json.dumps(srv.exports.status()).encode()
    if name=='roms':
        return drop_roms(srv,work,body)
    if name=='mp3':
        check_media(len(body)>44 and len(body)%4==0 and body[:4]==b'RIFF' and body[8:16]==b'WAVEfmt ' and
                    struct.unpack_from('<HHI',body,20)==(1,2,32000) and struct.unpack_from('<H',body,34)==(16,) and
                    struct.unpack_from('<I',body,40)[0]==len(body)-44)
        subprocess.run([srv.exports.find()[name.split('/')[0]],'-nostdin','-loglevel','error','-f','s16le','-ar','32000','-ac','2','-i','pipe:0',
                        '-c:a','libmp3lame','-q:a','2','track.mp3'],cwd=work,input=body[44:],check=True,timeout=90)
        return 'audio/mpeg',(work/'track.mp3').read_bytes()
    kind,scene,card=name.split('/')
    check_media(kind in ('movie','mp4') and scene in FILMS and card in ('adlib','mt32','cm32l'))
    cmd,env=movie_command(srv)
    env["FD_CINEMA_DIR"]=str(work) if os.name=="nt" else srv.flight.winpath(work)
    data=render_movie(srv,work,scene,card,cmd,env)
    if kind=='movie':
        return 'application/octet-stream',data
    if not (work/'film.fd').exists():
        (work/'film.fd').write_bytes(data)
    offset=16+struct.unpack_from('<I',data,4)[0]
    with subprocess.Popen(cmd+['--frames'],cwd=work,env=env,stdout=subprocess.PIPE) as source:
        try:
            subprocess.run([srv.exports.find()[name.split('/')[0]],'-nostdin','-loglevel','error','-f','rawvideo','-pixel_format','bgra','-video_size','320x200',
                            '-framerate','35','-i','pipe:0','-f','s16le','-ar','44100','-ac','2','-skip_initial_bytes',str(offset),
                            '-i','film.fd','-vf','scale=960:720:flags=neighbor,setsar=1','-c:v','libx264','-threads','3','-preset','veryfast',
                            '-crf','15','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','film.mp4'],
                           cwd=work,stdin=source.stdout,check=True,timeout=240)
            check_media(source.wait(12)==0)
        finally:
            source.stdout.close()
            if source.poll() is None:source.kill()
    return 'video/mp4',(work/'film.mp4').read_bytes()

class Local(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        srv=self.server
        if (self.headers.get('Host')!=srv.host or not self.path.startswith(srv.prefix) or
            self.headers.get('Origin')!='http://'+srv.host or self.headers.get('Content-Type')!='application/octet-stream' or
            'Transfer-Encoding' in self.headers or len(self.headers.get_all('Content-Length',[]))!=1):
            self.send_error(403)
            return
        name=self.path[len(srv.prefix):]
        limit={'roms':33555000,'mp3':80000000}.get(name,0)
        if not self.headers['Content-Length'].isdigit() or len(self.headers['Content-Length'])>9 or int(self.headers['Content-Length'])>limit:
            self.send_error(400)
            return
        if name in ("pad-test","studio-alive","studio-exit"):
            srv.active=time.monotonic()
            msg=""
            if name=="pad-test":
                with srv.pad_lock:
                    if srv.active-srv.pad_time < 1:
                        self.send_error(429)
                        return
                    srv.pad_time=srv.active
                    try:msg=srv.pads.try_pads()
                    except OSError as exc:msg=str(exc)
            else:
                srv.close_at=srv.active+8 if name=="studio-exit" else None
            self.reply("application/json",json.dumps({"message":msg}).encode())
            return
        if not srv.media_lock.acquire(False):
            self.send_error(409)
            return
        try:
            self.connection.settimeout(30)
            srv.active=time.monotonic()
            n=int(self.headers['Content-Length'])
            body=self.rfile.read(n)
            check_media(len(body)==n)
            with tempfile.TemporaryDirectory(prefix='fd-film-') as d:
                mime,data=media(srv,name,Path(d),body)
        except Exception as e:
            print('Studio media:',str(e)[:180],flush=True)
            self.send_error(400)
            return
        finally:
            srv.active=time.monotonic()
            srv.media_lock.release()
        self.reply(mime,data)

    def do_GET(self):
        srv = self.server
        if self.headers.get('Host') != srv.host or not self.path.startswith(srv.prefix):
            self.send_error(404)
            return
        name = self.path[len(srv.prefix):] or 'index.html'
        kind, _, part = name.partition('/')
        if name == 'info.json':
            mime, data = 'application/json', b'{"canFly":false}'
        elif name=="media.json":
            mime,data='application/json',json.dumps(srv.exports.status()).encode()
        elif name=="synth.json":
            devices={"selected":srv.flight.sound_choice(srv.profile)}
            for family in ("mt32","cm32l"):
                pair=srv.flight.roland_files(srv.profile,family)
                devices[family]=pair[0][1] if pair else None
            mime,data="application/json",json.dumps(devices).encode()
        elif kind=="synth" and part in ("mt32/control","mt32/pcm","cm32l/control","cm32l/pcm"):
            family,key=part.split("/")
            pair=srv.flight.roland_files(srv.profile,family)
            if not pair:
                self.send_error(404)
                return
            idx=0 if key=="control" else 1
            mime,data="application/octet-stream",pair[1][idx].read_bytes()
            if hashlib.sha256(data).hexdigest()!=pair[0][idx+2]:
                self.send_error(404)
                return
        elif kind=="library":
            from urllib.parse import unquote
            doc = unquote(part.partition("?")[0])
            if doc not in LIBRARY:
                self.send_error(404)
                return
            path = ROOT/doc
            if path.is_symlink() or not path.is_file():
                self.send_error(404)
                return
            if doc == "Asset Studio.txt":
                import html
                guide=html.escape(path.read_text("utf-8"))
                self.reply("text/html; charset=utf-8",('<!doctype html><title>Asset Studio guide</title>'
                           '<style>body{background:#0d1c29;color:#ecf5ff;font:18px/1.6 sans-serif;white-space:pre-wrap;'
                           'max-width:76ch;margin:auto;padding:2rem} @media print{body{color:black;background:white}}</style>'
                           +guide).encode(),book=True)
                return
            if doc == "Briefings.html":
                data = srv.operations.briefings(show=False,as_html=True)
            else:
                data = path.read_bytes()
            self.reply(MIME[path.suffix],data,book=True)
            return
        elif name in srv.files:
            file = srv.files[name]
            data, mime = file.read_bytes(), MIME[file.suffix]
            if name == "index.html":
                data=data.replace(b"</body>",b'<script type="module" src="library.js"></script></body>')
        elif kind in srv.sources and part.isdecimal() and len(part) < 4:
            with srv.sources[kind].open('rb') as stream:
                stream.seek(int(part) * BLOCK)
                data, mime = stream.read(BLOCK), 'application/octet-stream'
            if not data:
                self.send_error(404)
                return
        else:
            self.send_error(404)
            return
        self.reply(mime,data)

    def reply(self,mime,data,book=False):
        srv=self.server
        srv.active = time.monotonic()
        self.send_response(200)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Content-Type', mime)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Content-Type-Options', 'nosniff')
        if not book:self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        # Offline manuals use inline controls. Only the fixed document list
        # can run inside the sandboxed viewer. Keep the Studio policy strict.
        policy = ("default-src 'self'; script-src 'unsafe-inline'; frame-ancestors 'self'; connect-src 'none'; " if book else
                  "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; frame-ancestors 'none'; ")
        self.send_header('Content-Security-Policy', policy+
                         "object-src 'none'; base-uri 'none'; form-action 'none'; "
                         "style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; media-src 'self' blob: data:")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', type=Path, default=ROOT / 'profile')
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    with ThreadingHTTPServer(('127.0.0.1', 0), Local) as server:
        server.sources, server.files = verified(args.profile), assets()
        import importlib.util
        spec=importlib.util.spec_from_file_location("flight",ROOT/"flight.py")
        server.flight=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server.flight)
        spec=importlib.util.spec_from_file_location("fd_exports",ROOT/"exports.py")
        server.exports=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server.exports)
        sys.path.insert(0,str(ROOT))
        import operations, deck_pads
        server.operations=operations
        server.pads=deck_pads
        server.pad_lock=threading.Lock()
        server.pad_time=-10
        server.close_at=None
        server.profile=args.profile
        server.media_lock=threading.Lock()
        server.last_film=None
        server.host = '127.0.0.1:' + str(server.server_port)
        server.prefix = '/' + secrets.token_hex(16) + '/'
        url = 'http://' + server.host + server.prefix
        print('Studio is open locally. Press Ctrl+C to stop.\n' + url, flush=True)
        if not args.no_browser:
            # A separate window keeps the browser visible to Gamescope.
            # Desktop Mode uses the player's normal browser and profile.
            opened=False
            if os.environ.get("XDG_CURRENT_DESKTOP","").lower()=="gamescope" or os.getenv("SteamOSGameMode")=="1":
                if shutil.which("flatpak"):
                    for app in ("org.mozilla.firefox","com.google.Chrome","org.chromium.Chromium","com.microsoft.Edge"):
                        if subprocess.run(["flatpak","info",app],capture_output=True).returncode==0:
                            subprocess.Popen(["flatpak","run",app,"--new-window",url])
                            opened=True
                            break
            if not opened and not webbrowser.open(url):
                raise ValueError("Install a browser in Desktop Mode and open Asset Studio again.")
        server.timeout = 1
        server.active = time.monotonic()
        while time.monotonic() - server.active < 3600:
            if server.close_at and time.monotonic()>server.close_at and not server.media_lock.locked():
                break
            server.handle_request()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError) as exc:
        if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
            if shutil.which("kdialog"):subprocess.run(["kdialog","--title","Asset Studio","--error",str(exc)])
            elif shutil.which("zenity"):subprocess.run(["zenity","--error","--no-markup","--text",str(exc)])
        sys.exit(str(exc))
