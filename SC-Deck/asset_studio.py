"""Read-only Desktop Mode companion. Uses the local profile created by Setup.sh."""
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
          'designer.css designer.js compiler.js radio.js inbound.js brief-view.css brief-view.js campaign.js squadron.js campaigns.js campaigns.css maps.css maps.js cinema.css cinema.js music.js music.css score.js player.js munt.wasm opl.wasm stats.json mark.svg').split()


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
    out['relay.json'] = ROOT / 'Examples/Silent Relay II.json' if folder == ROOT / 'Studio' else folder / 'Silent Relay II.json'
    out['ridge.json'] = ROOT / 'Examples/Ridge Patrol.json' if folder == ROOT / 'Studio' else folder / 'Ridge Patrol.json'
    out.update({'mark.svg': icon, 'missions.json': ROOT / 'Missions.json'})
    out.update({'fonts/' + path.name: path for path in fonts.glob('*.woff2')})
    return out


class Local(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        srv = self.server
        if self.headers.get('Host') != srv.host or not self.path.startswith(srv.prefix):
            self.send_error(404)
            return
        name = self.path[len(srv.prefix):] or 'index.html'
        kind, _, part = name.partition('/')
        if name == 'info.json':
            mime, data = 'application/json', b'{"canFly":false}'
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
        elif name in srv.files:
            file = srv.files[name]
            data, mime = file.read_bytes(), MIME[file.suffix]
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
        srv.active = time.monotonic()
        self.send_response(200)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Content-Type', mime)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; frame-ancestors 'none'; "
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
        server.profile=args.profile
        server.host = '127.0.0.1:' + str(server.server_port)
        server.prefix = '/' + secrets.token_hex(16) + '/'
        url = 'http://' + server.host + server.prefix
        print('Studio is open locally. Press Ctrl+C to stop.\n' + url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        server.timeout = 1
        server.active = time.monotonic()
        while time.monotonic() - server.active < 3600:
            server.handle_request()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
