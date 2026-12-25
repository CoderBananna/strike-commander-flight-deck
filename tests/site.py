"""Check the generated Pages artifact before deployment, including anchors and shared content."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
import csv
import hashlib
import json
import re
import sys


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids, self.links, self.text = set(), [], []
        self.feed(path.read_text(encoding='utf-8'))
        self.close()

    def handle_starttag(self, tag, attrs):
        for attr, value in attrs:
            if attr == 'id':
                self.ids.add(value)
            if attr in ('src', 'href', 'poster'):
                self.links.append(value)

    def handle_data(self, text):
        self.text.append(text)

    def words(self):
        return ' '.join(' '.join(self.text).split())


ROOT = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve()
pages = {f.name: Document(f) for f in out.glob('*.html')}
# The mission index creates its anchors in the browser from the briefing codes.
briefings = (out / 'missions.html').read_text(encoding='utf-8')
flights = json.loads(re.search(r'id="briefings">(.*?)</script>', briefings, re.S)[1])
mission_codes = {m['code'] for m in flights}
cards = (out / 'cards.html').read_bytes()
version = hashlib.sha256(cards).hexdigest()[:12]
# Inject site CSS only into the document, never inside a quoted SVG.
assert cards.count(b"min-width:740px")==1
assert f'cards.html?v={version}' in pages['controls.html'].links
picker = re.search(r'<select id="device".*?</select>', cards.decode('utf-8'), re.S)[0]
assert '<option value="extreme">Logitech Extreme 3D Pro</option>' in picker
for model in ('ps4','ps5','switch_pro','generic','hotasx','t16000'):
    assert f'value="{model}"' in picker
assert (out/'Flight-Deck-Controls.pdf').read_bytes()==(ROOT/'docs/Flight-Deck-Controls.pdf').read_bytes()
problems = []
for source, page in pages.items():
    for link in page.links:
        ref = urlparse(link)
        if ref.scheme or ref.netloc:
            assert ref.scheme == 'https', link
            continue
        name = unquote(ref.path or source)
        if name == './':
            name = 'index.html'
        if not (out / name).is_file():
            problems.append(f'Missing {link} from {source}')
        elif name == 'missions.html' and ref.fragment in mission_codes:
            continue
        elif ref.fragment and unquote(ref.fragment) not in pages[name].ids:
            problems.append(f'Broken {link} from {source}')

assert not problems, '\n'.join(problems)
front = (out / 'index.html').read_text('utf-8')
assert front.index('class="hero"') < front.index('class="origin-feature"') < front.index('class="features"')
assert 'href="hidden-history.html"' in front.split('class="origin-feature"')[1].split('</section>')[0]
# The game, launcher and code discoveries have independent URLs.
history = pages['strike-history.html']
assert 'strike-history.html' in (out / 'sitemap.xml').read_text('utf-8')
assert {'austin', 'australia', 'launch', 'reviews', 'network', 'sources', 'reader'} <= history.ids
assert 'href="strike-history.html"' in front.split('paper-feature')[1].split('</section>')[0]
assert 'strike-history.html#network' in pages['hidden-history.html'].links
assert 'strike-history.html' in pages['history.html'].links
assert {'strike-history.js', 'strike-history.css', 'strike-sources.csv'} <= set(history.links)
register = list(csv.DictReader((out / 'strike-sources.csv').read_text('utf-8').splitlines()))
citations = {r['ID']: r['URL'] for r in register}
assert len(register) == len(citations) >= 270
assert set(citations.values()) <= set(history.links)
clippings = list(csv.DictReader((ROOT / 'site/strike-clippings.csv').read_text('utf-8').splitlines()))
assert {r['Name'] for r in clippings} == {f.stem for f in (out / 'strike-history').glob('*.webp')}
for clip in clippings:
    assert history.links.count('strike-history/' + clip['Name'] + '.webp') == 2
    assert (clip['Link'] or citations[clip['ID']]) in history.links
    assert clip['Alt'] and clip['Credit']
article = (out / 'strike-history.html').read_text('utf-8')
assert article.count('style="--ratio:') == len(clippings)
assert article.count('<li data-group=') == len(register)
recordings = json.loads(re.search(r'id="recordings">(.*?)</script>', article, re.S)[1])
for name, tick in [('NETWORK-attack', 0), ('NETWORK-free', 466), ('MIG-21R-attack', 305), ('MIG-21R-free', 456)]:
    run = recordings['flights'][name]
    assert run[-1]['mission clock'] == tick
    assert all(s['pilot'] == name.startswith('MIG-21R') for s in run)
    assert all(b['emulator frame'] > a['emulator frame'] for a, b in zip(run, run[1:]))
assert recordings['keys']['PLAYER-left'] == {'F-16DES': 158, 'MIG21': 50}
assert recordings['keys']['PLAYER-right'] == {'F-16DES': -118, 'MIG21': -49}

story = pages['hidden-history.html']
assert {'pilots','team','map','floppies','moscow','outtakes','network','research'} <= story.ids
assert 'hidden-history.html' in (out / 'sitemap.xml').read_text('utf-8')
assert all('missions.html#' + code in story.links for code in ('CY','A2','3B'))
assert 'strike-commander-history.csv' in story.links
network = ROOT / 'docs/engine/history/network'
network_url = 'https://github.com/CoderBananna/strike-commander-flight-deck/blob/main/docs/engine/history/network/'
network_links = {link[len(network_url):] for link in story.links if link.startswith(network_url)}
assert {'README.md#the-attack-order', 'README.md#one-keyboard', 'pilot-checks.csv',
        'cast-lists.csv', 'mission-runs.csv', 'lowercase.png'} <= network_links
for link in network_links:
    filename, _, heading = link.partition('#')
    assert (network / filename).is_file(), link
    if heading:
        assert '## ' + heading.replace('-', ' ') in (network / filename).read_text('utf-8').lower(), link
sheet = out / 'strike-commander-history.csv'
assert sheet.read_bytes() == (ROOT / 'docs/engine/history/observations.csv').read_bytes()
rows = list(csv.DictReader(sheet.read_text('utf-8').splitlines()))
assert len(rows) == 195 and '195' in story.words()
for name in ('Bruce Wayne', 'Barry Allen', 'Clark Kent', 'Frank Castle', 'Peter Parker', 'John Constantine'):
    assert name in story.words() and any('F-117 / CAST' in r['Observation'] and name in r['Observation'] for r in rows)
for r in rows:
    if ' / X ' in r['Observation']:
        assert r['Observation'].split(' / X ')[0] in story.words()
assert 'josytick polling interrupt.' in story.words()
current = 'Flight-Deck-2.1.2-Intercept-Trailer.mp4'
for page in ['index.html', 'trailer.html']:
    assert current in pages[page].links
    assert 'intercept-212.vtt' in pages[page].links
assert not any('trailer-original.html' in page.links for page in pages.values())
assert pages['trailer-original.html'].links == ['trailer.html']
assert 'trailer-original.html' not in (out / 'sitemap.xml').read_text(encoding='utf-8')
assert (out / 'intercept.vtt').read_text(encoding='utf-8').count('-->') == 7
assert (out / 'intercept-212.vtt').read_text(encoding='utf-8').count('-->') == 11
assert 'Flight-Deck-2.0.0-Intercept-Trailer.mp4' in pages['trailer.html'].links
for cue in ['56', '72', '80.8']:
    assert 'trailer.html?t=' + cue in pages['index.html'].links
assert 'Eleven previews brought us' not in pages['history.html'].words()
for film in out.glob('*.mp4'):
    source = 'intercept-212.mp4' if film.name == current else 'intercept.mp4'
    assert film.read_bytes() == (ROOT / 'docs/assets' / source).read_bytes()
deck = ROOT / 'SC-Deck'
history = (out / 'history.html').read_text(encoding='utf-8')
assert 'changelog.html' not in (out / 'sitemap.xml').read_text(encoding='utf-8')
assert not any(urlparse(link).path == 'changelog.html' for page in pages.values() for link in page.links)
assert pages['index.html'].links.count('history.html#history') == 2
redirect = (out / 'changelog.html').read_text(encoding='utf-8')
anchors = json.loads(re.search(r'Object.entries\((\{.*?\})\)', redirect)[1])
assert set(anchors.values()) <= pages['history.html'].ids
assert anchors['shot-11-and-the-adlib-driver'] == 'shot-11'
assert anchors['200'] == 'v2.0.0'
offline = (deck / 'History.html').read_text(encoding='utf-8')
credits = re.search(r'<article id="credits">(.*?)</article>', offline, re.S)[1]
assert credits in history
for contributor in ('RangerKarl', 'Strijkbout', 'Shadow86', 'argus11111', 'SilentHunterUK',
                    'Dregosz', 'Harr-Nuta', 'Pixel1011', 'Pekka Leppaluoto', 'ScummVM', 'Munt', 'Nuke.YKT'):
    assert contributor in credits, contributor
assert 'history.html#credits' in pages['trailer.html'].links
for source in [history, offline]:
    assert 'First flight' not in source and 'Saves, updates and recovery' not in source
    assert 'AdLib' in source and 'The tick we found in the music' in source
    timeline = source.split('<article id="history">', 1)[1].split('</article>', 1)[0]
    releases = re.findall(r'<small(?: id="[^"]+")?>([0-9.]+)</small>', timeline)
    assert {'2.0.0', '1.7.0', '1.6.2', '1.0'}.issubset(releases)
    assert releases == sorted(set(releases), key=lambda v: tuple(map(int, v.split('.'))), reverse=True)
    assert releases[releases.index('1.7.0') + 1] == '1.6.2'
    assert all(title not in source for title in ('Jump straight into the cockpit', 'Launch from the extracted folder'))
online = pages['manual.html'].words()
manual = (deck / 'Manual.html').read_text(encoding='utf-8')
for part in re.findall('<article.*?</article>', manual, re.S):
    parsed = HTMLParser()
    chunks = []
    parsed.handle_data = chunks.append
    parsed.feed(part)
    assert ' '.join(' '.join(chunks).split()) in online, part[:50]

assert len(flights) == 76 and sum(bool(f['page']) for f in flights) == 46
assert all(not {'stores', 'pack', 'offset', 'checkpoint'}.intersection(f) for f in flights)
assert (out / 'Flight-Deck-Controls.pdf').read_bytes() == (ROOT / 'docs/Flight-Deck-Controls.pdf').read_bytes()
assert (out / 'install.sh').read_bytes() == (ROOT / 'site/install.sh').read_bytes()
command = re.search('<code id="deck-command">([^<]+)</code>', manual)[1]
assert command in (ROOT / 'README.md').read_text(encoding='utf-8')
for page in ('index.html', 'manual.html', 'controls.html'):
    dialog = (out/page).read_text('utf-8').split('<dialog id="get"',1)[1].split('</dialog>',1)[0]
    assert dialog.index('windows-install-title') < dialog.index('deck-install-title') < dialog.index('id="konsole"')
    assert 'Extract All' in dialog and 'Flight Deck.exe' in dialog
    version = re.search(r'Flight-Deck-([0-9.]+)-Windows\.zip', dialog).group(1)
    assert 'data-setup' in dialog and f'/v{version}/Flight-Deck-{version}-Windows-Setup.exe?download=1' in dialog
    assert 'SteamOS and Linux' in dialog and 'Update from GitHub' in dialog
    assert 'Strike Commander - Flight Deck' in dialog and 'without the Flight Deck fixes' in dialog
    assert command in dialog and 'data-os="Windows"' in dialog and 'data-os="Steam-Deck"' in dialog
    assert 'aria-controls="konsole-screen"' in dialog and 'simulated download speed' in dialog
assert len(re.findall(r'<tr>', (out / 'results.html').read_text(encoding='utf-8'))) == 148
for f in out.rglob('*'):
    if f.is_file():
        assert f.suffix.lower() in {'', '.woff2', '.txt', '.html', '.png', '.webp', '.jpg', '.pdf', '.sh',
                                    '.csv', '.xml', '.mp4', '.vtt', '.js', '.svg', '.css'}, f
        assert not re.search(rb'[a-z]:\\users\\', f.read_bytes(), re.I), f
print(f'Checked {len(pages)} pages, links, manual, 76 briefings, PDF and 147 records.')
