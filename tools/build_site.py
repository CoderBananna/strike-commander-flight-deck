"""Build the static Flight Deck site. Run from a checkout with Python Markdown installed."""
import argparse
import csv
import html
import hashlib
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urljoin
import markdown

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'
DECK = ROOT / 'SC-Deck'
DOCS = ROOT / 'docs'
REPO = 'https://github.com/CoderBananna/strike-commander-flight-deck'
WEB = 'https://coderbananna.github.io/strike-commander-flight-deck/'


def read(path):
    return path.read_text(encoding='utf-8-sig')


def slots(template, **values):
    return re.sub(r'@@(\w+)@@', lambda m: values.get(m[1], m[0]), template)


def icons(data):
    for key, drawing in json.loads(read(SITE / 'icons.json')).items():
        style = ('fill="currentColor"' if drawing.startswith('!') else
                 'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"')
        svg = f'<svg class="i {key}" aria-hidden="true" viewBox="0 0 24 24" {style}><path d="{drawing.lstrip("!")}"/></svg>'
        data = re.sub(r'@' + key + r'\b', lambda _: svg, data)
    return data


def section(label, title, intro='', actions=''):
    return f'''<div class="banner"><div class="wrap"><div class="eyebrow">{label}</div>
    <h1>{title}</h1>{f"<p>{intro}</p>" if intro else ""}{actions}</div></div>'''


def article(content, toc=None):
    if toc is None:
        toc = [('#' + key, title) for key, title in re.findall(
            r'<article id="(.*?)"><h[23]>(.*?)</h[23]>', content)]
    links = ''.join(f'<a href="{href}">{title}</a>' for href, title in toc)
    return f'''<div class="wrap article">
    <aside><nav aria-label="Contents">{links}</nav><button class="row-button" onclick="window.print()">Print / PDF</button></aside>
    <div class="prose">{content}</div></div>'''


def local(content):
    for name, dest in [('Manual.html', 'manual.html'), ('Controls.html', 'controls.html'),
                       ('History.html', 'history.html'), ('Campaign%20comparison.html', 'campaign.html'),
                       ('Campaign%20shots.csv', 'campaign.csv')]:
        content = content.replace('href="' + name, 'href="' + dest)
    return content


def report(name, title, content):
    return section('Research &nbsp; / &nbsp; ' + name, title) + content


def render_md(path):
    result = markdown.markdown(read(path), extensions=['tables', 'fenced_code', 'toc', 'sane_lists'])
    def route(match):
        ref = match[1]
        addr, _, anchor = ref.partition('#')
        if addr.endswith('.md') and '/' not in addr:
            return f'href="{engine_page(Path(addr))}{("#"+anchor) if anchor else ""}"'
        if addr.startswith('../') or addr.endswith('.py'):
            return 'href="' + urljoin(REPO + '/blob/main/docs/engine/', ref) + '"'
        return match[0]
    return re.sub(r'href="([^"]+)"', route, result)


def engine_page(path):
    return ('engine' if path.stem == 'README' else 'engine-' + path.stem) + '.html'


def arena_labels(evidence):
    """Plot the two AREA lists from the audit, without shipping any game files."""
    places = {'TEMPLATE': [], 'ARENAMIS': []}
    for row in csv.DictReader(read(evidence).splitlines()):
        mission = re.fullmatch(r'MISSIONS\\(TEMPLATE|ARENAMIS)\.IFF', row['Member'])
        point = re.fullmatch(r'(.+) / X (-?\d+) Y (-?\d+)', row['Observation'])
        if mission and point and row['Container'] == 'BIGTRE.TRE':
            places[mission[1]].append((int(point[2]), int(point[3]), point[1]))
    template, arena = places.values()
    assert len(template) == len(arena) == 13
    assert [p[:2] for p in template] == [p[:2] for p in arena]
    labels = []
    for (x, y, name), (_, _, other) in zip(template, arena):
        # Place the text on the side that leaves space for nearby landmarks.
        left = (x < 0 and name != 'Halverston') or name in ('Savage Falls', 'Steed Zone', 'Strike Base')
        dx, anchor = (-11, 'end') if left else (11, 'start')
        offset = -7 if name in ('Isaac Bay', 'Yenawine River') else 6
        text = html.escape(name)
        if name != other:
            text = f'<tspan class="template-label">{text}</tspan><tspan class="arena-label">{html.escape(other)}</tspan>'
        labels.append(f'<g transform="translate({x / 1000:.1f} {-y / 1000:.1f})"'
                      + (' class="renamed"' if name != other else '') + '>'
                      + '<circle r="6"/><circle r="2.5" fill="currentColor"/>'
                      + f'<text x="{dx}" y="{offset}" text-anchor="{anchor}">{text}</text></g>')
    return '\n'.join(labels)


def strike_history():
    """Keep the article, citations and recorded flights usable on a static mirror."""
    sources = list(csv.DictReader(read(SITE / 'strike-sources.csv').splitlines()))
    links = {r['ID']: html.escape(r['URL']) for r in sources}
    parts = []
    for r in sources:
        meta = ' Â· '.join(filter(None, (r['Date'], r['Market'], r['Type'], r['Evidence'])))
        location = ' Â· '.join(filter(None, (r['Issue'], r['Location'], r['Edition'], r['Score'])))
        parts.append(
            f'<li data-group="{html.escape(r["Collection"])}" data-kind="{html.escape(r["Evidence"])}">'
            f'<small>{html.escape(meta)}</small>'
            f'<a href="{links[r["ID"]]}">{html.escape(r["Source"])} @external</a>'
            f'<span>{html.escape(location)}</span><p>{html.escape(r["Notes"])}</p></li>')
    groups = ''.join(f'<option>{html.escape(g)}</option>' for g in sorted({r['Collection'] for r in sources}))
    plates = {}
    for r in csv.DictReader(read(SITE / 'strike-clippings.csv').splitlines()):
        path = 'strike-history/' + r['Name'] + '.webp'
        credit = html.escape(r['Credit'])
        url = html.escape(r['Link']) if r['Link'] else links[r['ID']]
        # Reserve space even when a deep link skips past lazy-loaded clippings.
        ratio = int(r['Width']) / int(r['Height'])
        plates['fig_' + r['Name']] = (
            f'<figure class="plate"><a class="scan" href="{path}" aria-label="Enlarge {credit}" '
            f'style="--ratio:{ratio:.7f};--original:{int(r["Width"])}px">'
            f'<img loading="lazy" width="{r["Width"]}" height="{r["Height"]}" src="{path}" '
            f'alt="{html.escape(r["Alt"])}"><span aria-hidden="true">+</span></a>'
            f'<figcaption><a href="{url}">{credit} @external</a></figcaption></figure>')

    # Only compare like-for-like runs, with a normal C-130 pilot in the same mission.
    directory = DOCS / 'engine/history/network'
    flights = {}
    for r in csv.DictReader(read(directory / 'mission-runs.csv').splitlines()):
        if (r['replicate'] != '1' or r['aircraft'] != 'MIG21' or r['C-130 cast'] != 'C-130'
                or r['MiG cast'] not in ('NETWORK', 'MIG-21R')):
            continue
        key = r['MiG cast'] + ('-attack' if r['MiG attack order assigned'] == 'True' else '-free')
        sample = {k: int(r[k]) for k in ('emulator frame', 'mission clock', 'x', 'y', 'z', 'role at +34')}
        sample['pilot'] = r['pilot present'] == 'True'
        flights.setdefault(key, []).append(sample)
    keys = {}
    for r in csv.DictReader(read(directory / 'flight-traces.csv').splitlines()):
        if r['run'] == '1' and r['tick'] == '100' and r['MiG role'] in ('PLAYER', 'MIG-21R'):
            key = r['MiG role'] + '-' + r['key from tick 60']
            keys.setdefault(key, {})[r['aircraft']] = int(r['m02'])
    return slots(read(SITE / 'strike-history.html'), sources='\n'.join(parts), groups=groups,
                 count=str(len(sources)), scans=str(len(plates)),
                 runs=json.dumps(dict(flights=flights, keys=keys)), **links, **plates)




def build(out):
    if out.exists() and any(out.iterdir()):
        raise SystemExit('Please choose an empty output directory.')
    out.mkdir(parents=True, exist_ok=True)
    def copy(source, filename=None):
        target = out / (filename or source.name)
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source, target)
    def save(name, content):
        (out / name).write_text(content, encoding='utf-8', newline='\n')

    version = re.search(r'WINDOWS_VERSION = "([^"]+)"', read(ROOT / 'tools/package.py'))[1]
    manual = read(DECK / 'Manual.html')
    assert f'Flight Deck {version} ' in manual and f'DECK_VERSION = "{version}"' in read(ROOT / 'tools/package.py')
    command = re.search(r'<code id="deck-command">([^<]+)</code>', manual)[1]
    layout = slots(read(SITE / 'layout.html'), command=command)
    def page(name, group, title, body, desc=''):
        full = title + ' · Strike Commander Flight Deck' if title else 'Strike Commander Flight Deck'
        desc = desc or 'The community launcher for Strike Commander. Missile fixes, modern controls, 76 practice missions and optional enhanced scenery on Windows and Steam Deck.'
        story_style = ('<link rel="stylesheet" href="hidden-history.css">'
                       if name in ('index.html', 'hidden-history.html') else '')
        if name == 'strike-history.html':
            story_style = ('<link rel="stylesheet" href="strike-history.css">'
                           '<script src="strike-history.js" defer></script>')
        raw = slots(layout, body=body, group=group, title=html.escape(full), extra_styles=story_style,
                    url=WEB + ('' if name == 'index.html' else name), description=html.escape(desc))
        html_page = icons(slots(raw, version=version, repo=REPO))
        assert '@@' not in html_page, name
        save(name, html_page)

    for name in ['app.js', 'mark.svg', 'style.css', 'install.sh']:
        copy(SITE / name)
    for name in ['sunset.webp', 'title.webp', 'orders.jpg', 'radio.jpg', 'objects.jpg', 'southwind.jpg', 'world.jpg']:
        copy(DOCS / 'assets' / name, 'assets/' + name)
    for font in (DOCS / 'assets/fonts').iterdir():
        if font.suffix in ['.txt', '.woff2']:
            copy(font, 'assets/fonts/' + font.name)
    for name in ['launcher-analogue.png', 'cd-import.png', 'missions.png', 'generator-to.png',
                 'steam-integration.png', 'portable.png']:
        copy(DOCS / name, 'assets/' + name)
    for scene in ['training', 'mauritania', 'arizona', 'alaska']:
        for mode in ['original', 'enhanced']:
            name = 'views/' + scene + '-' + mode + '.png'
            copy(DOCS / name, name)
    copy(DOCS / 'Flight-Deck-Controls.pdf')
    copy(DOCS / 'assets/intercept.jpg', 'flight.jpg')
    for shot in ['Designer.jpg','Routes.jpg']:
        copy(DECK / shot)
    for shot in ['neosc.png','launch-options.png','mappings.png']:
        copy(DOCS / shot, 'assets/' + shot)
    copy(DECK / 'Campaign shots.csv', 'campaign.csv')
    # Keep shared film URLs stable when the launcher version changes.
    movie = 'Flight-Deck-2.1.2-Intercept-Trailer.mp4'
    original = 'Flight-Deck-2.0.0-Intercept-Trailer.mp4'
    for still in ['radio', 'music', 'cinema']:
        name = 'assets/intercept-' + still + '.jpg'
        copy(DOCS / name, name)
    dogfight = REPO + '/releases/download/v2.0.0/Flight-Deck-2.0.0-Dogfight.mp4'
    copy(DOCS / 'assets/intercept-212.mp4', movie)
    copy(DOCS / 'assets/intercept.mp4', original)
    copy(SITE / 'intercept-212.vtt')
    copy(DOCS / 'assets/intercept.jpg', 'assets/intercept.jpg')
    copy(SITE / 'intercept.vtt')
    # Older forum posts link straight to an MP4. Preserve the one-minute cut at those URLs.
    for alias in ['1.7.0', '1.7.3', '2.0.0']:
        copy(DOCS / 'assets/intercept.mp4', f'Flight-Deck-{alias}-Trailer.mp4')
    video = (f'<video aria-label="Intercept trailer" controls playsinline preload="none" '
             f'poster="assets/intercept.jpg" src="{movie}">'
             '<track kind="captions" label="English" srclang="en" src="intercept-212.vtt"></video>')
    page('trailer.html', 'overview', 'Intercept trailer',
         section('Flight Deck 2.1.2 &nbsp; / &nbsp; 01:31', 'Intercept') +
         f'<div class="wrap cinema">{video}<div class="links">'
         '<a href="./#compare">Compare scenery @arrow</a><a href="manual.html#intercept">Fly the pass @arrow</a>'
         f'<a href="{dogfight}">Uncut cockpit view @play</a><a href="{original}">Original Intercept · 1:00 @play</a><a download href="{movie}">Save video @download</a></div>'
         '<p class="film-credits">Thanks to <a href="https://github.com/Pixel1011/SteamHapticsPlayer">Pixel1011</a> for the controller research '
         'and <a href="https://www.youtube.com/watch?v=1Rn_uXZdNOA">Pekka Leppaluoto</a> for the soundtrack notes. '
         '<a href="history.html#credits">Full credits @arrow</a></p></div>',
         'Watch the MiG flyby, hear Billy through the controller grips and listen to the main menu theme on both Rolands.')
    save('trailer-original.html', '<!doctype html><html lang="en"><meta charset="utf-8">'
         '<meta http-equiv="refresh" content="0;url=trailer.html"><title>Flight Deck</title>'
         '<a href="trailer.html">Watch Intercept</a></html>')

    parts = dict(re.findall(r'<article id="([^"]+)">(.*?)</article>', local(read(DECK / 'History.html')), re.S))
    quote = re.search('<p>(.*?)</p>', parts['journey'])[1]
    copy(DECK / 'CD.html', 'CD.html')
    manual_body = local(manual.split('</nav>')[1].split('<footer>')[0].strip())
    steps = manual_body.split('<article id="hangar">')[0]
    # The front page contains only the first two articles of the manual.
    steps = steps.replace('href="#linux-repair"', 'href="manual.html#linux-repair"')
    page('index.html', 'overview', '', slots(read(SITE / 'index.html'), quote=quote, steps=steps, video=video))
    evidence = DOCS / 'engine/history/observations.csv'
    copy(evidence, 'strike-commander-history.csv')
    copy(SITE / 'night-hawk.svg', 'assets/night-hawk.svg')
    copy(SITE / 'hidden-history.css')
    page('hidden-history.html', 'archive discoveries', 'Hidden development history in the code',
         slots(read(SITE / 'hidden-history.html'), landmarks=arena_labels(evidence)),
         'Who put Bruce Wayne in an F-117? GraveGambit goes through the original Strike Commander floppies and CD, from the pilots over Siberia to two missions left off the CD.')
    for filename in ['strike-history.css', 'strike-history.js', 'strike-sources.csv']:
        copy(SITE / filename)
    for clip in (SITE / 'strike-history').glob('*.webp'):
        copy(clip, 'strike-history/' + clip.name)
    page('strike-history.html', 'archive chronicle', 'The history of Strike Commander', strike_history(),
         'How Origin built Strike Commander, missed two Christmases and left a place for a network pilot in the game. With original clippings and recorded flight tests.')
    intro = manual.split('</h1>')[1].split('<nav>')[0].strip()[3:-4]
    page('manual.html', 'manual', 'Pilot’s manual',
         section('Pilot reference &nbsp; / &nbsp; v' + version, 'Pilot’s manual', intro,
                 '<div class="links"><a href="CD.html">Original CD setup @arrow</a><a href="#sound">Music and rumble @arrow</a><a href="#designer">Make a mission @arrow</a><a href="#campaigns">Write a campaign @arrow</a><a href="controls.html">Control cards @arrow</a><a href="missions.html">Mission index @arrow</a><a href="history.html">Project history @arrow</a><a href="campaign.html">Shot results @arrow</a></div>') +
         article(manual_body), 'Set up Strike Commander Flight Deck, get into a practice flight, control your aircraft and protect your campaign saves.')

    # Use the offline controller viewer, including its diagrams, keyboard bindings and print CSS.
    cards = read(DECK / 'Controls.html')
    cards = cards.replace('</style>', '''@media screen{
    body{background:#0a1420}main{padding:10px 0 30px;max-width:none}
    header .brand,.headline>div:first-child{display:none}
    header,.headline{margin:8px 0;padding:0;border:0}
    header nav,.modes{display:flex;width:100%;flex-wrap:wrap;gap:8px}
    select,button{max-width:100%;min-height:42px;border-radius:3px}
    .modes button{flex:auto}nav select{flex:1 1 260px}#diagram svg{min-width:740px}
    code,details{overflow-wrap:anywhere}}
    </style>''', 1)
    save('cards.html', cards)
    cards_version = hashlib.sha256(cards.encode('utf-8')).hexdigest()[:12]
    (out / 'Extreme-3D-Pro-Controls.pdf').write_bytes((ROOT / 'docs/Extreme-3D-Pro-Controls.pdf').read_bytes())
    page('controls.html', 'controls', 'Controller cards',
         section('Pilot reference &nbsp; / &nbsp; Controls', 'Controller cards',
                 'Pick your controller, then print the diagram or look up a command. The Logitech is on page 5 of the PDF. The new PlayStation, Switch Pro, Thrustmaster and generic presets still need a flight test on the hardware.',
                 '<div class="links"><a href="Flight-Deck-Controls.pdf">@download Printable diagrams (PDF)</a><a href="manual.html#stick">Stick setup @arrow</a></div>') +
         f'<div class="wrap cards"><iframe id="cards" title="Interactive controller diagrams and bindings" src="cards.html?v={cards_version}"></iframe></div>')

    records = json.loads(read(DECK / 'Missions.json'))
    fields = ['code', 'world', 'title', 'brief', 'page', 'pay', 'jet', 'load', 'contact']
    briefings = [{key: item[key] for key in fields} for item in records]
    assert len(briefings) == len({m['code'] for m in briefings}) == 76
    page('missions.html', 'missions', 'Mission index',
         section('Mission intelligence &nbsp; / &nbsp; 76 flights', 'Mission index',
                 'Find a flight from the original campaign or Tactical Operations and enter its code in Jump to Mission. You’ll fly with a practice pilot. Watch out for spoilers in the later briefings.') +
         read(SITE / 'missions.html') + '<script type="application/json" id="briefings">' +
         json.dumps(briefings, ensure_ascii=False).replace('<', r'\u003c') + '</script>')

    def chapters(names):
        text = ''.join(f'<article id="{key}">{parts[key]}</article>' for key in names)
        return re.sub('href="#([^"]+)"', lambda m: m[0] if m[1] in names or m[1] == 'top'
                      else 'href="' + ('investigation' if m[1] in ['fixes', 'testing', 'ai'] else 'history') + '.html#' + m[1] + '"', text)

    # Old Markdown headings used version numbers without dots (e.g. 200-operation-southwind).
    # Keep those bookmarks pointed at the corresponding entry in the shared timeline.
    anchors = {
        'before-10': 'early', 'the-twelve-shots-that-started-it': 'before-10',
        'floppy-timing-balanced-and-awareness': 'early', 'proximity-flight-timing-and-aircraft': 'early',
        'evasion-sequence-and-live-clock': 'early', 'shot-11-and-the-adlib-driver': 'shot-11',
        'airframes-sidewinder-and-seeker': 'trials', 'late-campaign-and-the-road-to-flight-deck': 'trials',
        'how-the-scenery-changed': 'scenery',
    }
    def version_anchor(match):
        number = match[1]
        anchors[number.replace('.', '')] = 'v' + number
        return f'<small id="v{number}">{number}</small>'

    parts['history'] = re.sub(r'<small>([0-9.]+)</small>', version_anchor, parts['history'])
    anchors.update({'120': 'v1.2', '130': 'v1.3'})
    parts['early'] = parts['early'].replace('<small>Shot 11', '<small id="shot-11">Shot 11').replace(
        '<small>Trials', '<small id="trials">Trials')
    save('changelog.html', slots(read(SITE / 'changelog.html'), anchors=json.dumps(anchors)))

    page('history.html', 'archive', 'Project story',
         section('Project archive &nbsp; / &nbsp; GraveGambit', 'The story of Flight Deck',
                 actions='<div class="links"><a href="strike-history.html">The history of Strike Commander @arrow</a><a href="hidden-history.html">What we found in the original Strike Commander files @arrow</a></div>') +
         article(chapters(['journey', 'history', 'early', 'scenery', 'credits'])))
    page('investigation.html', 'archive', 'Missile investigation',
         report('Missiles', 'Why did my Sidewinder miss?', article(chapters(['fixes', 'testing', 'ai']) +
                '<p><a href="campaign.html">Compare all 51 campaign shots @arrow</a></p>')))
    campaign = local(read(DECK / 'Campaign comparison.html'))
    page('campaign.html', 'archive', 'Campaign comparisons',
         section('Research &nbsp; / &nbsp; Mission 1A', 'Which shots match the floppy game?',
                 actions=campaign.split('</h1>')[1].split('</header>')[0].strip()) +
         '<div class="wrap prose full">' + campaign[campaign.index('<article>'):campaign.index('</main>')] + '</div>')

    engine = DOCS / 'engine'
    names = ['README', 'saves', 'graphics', 'foreground', 'materials', 'launch', 'rendering', 'testing']
    labels = ['Engine overview', 'Campaign & saves', 'Clock & terrain', 'Aircraft & cameras',
              'Textures & buildings', 'Map selection', 'Camera performance', 'Shot repeatability']
    names += ['asset-studio','mission-scripting','briefings','campaign-progression','in-flight-inspection','neosc-companion','librealspace-feasibility']
    labels += ['Asset Studio','Mission scripts','Briefings','Campaign branches','Damage inspection','NeoSC integration','Feasibility study']
    names += ['countermeasures','fixer-upper','grip-radio','music','cinema','media-exports']
    labels += ['HUD and rumble','Rumble Lab','Grip radio','Soundtrack','CD cinema','Media exports']
    links = [(engine_page(Path(name)), label) for name, label in zip(names, labels)]
    for name, (target, label) in zip(names, links):
        doc = render_md(engine / (name + '.md'))
        h1 = re.search('<h1[^>]*>(.*?)</h1>', doc)[1]
        page(target, 'archive', label, section('Project archive &nbsp; / &nbsp; Engine field notes', h1) +
             article(doc.split('</h1>')[1], links))
    for data in ['inspection-results', 'shots', 'mission-starts', 'foreground', 'terrain-r3', 'rendering-r4', 'damage-rumble-results']:
        copy(engine / (data + '.csv'))
    rows = list(csv.DictReader(read(engine / 'rendering-r4.csv').splitlines()))
    assert len(rows) == 147 and all(r['all_fields'] == 'True' for r in rows)
    columns = ['suite', 'difficulty', 'shot', 'weapon', 'control_ticks', 'scene_ticks', 'track_match', 'damage_match']
    results = ''.join('<tr>' + ''.join(f'<td>{html.escape(r[key])}</td>' for key in columns) + '</tr>' for r in rows)
    page('results.html', 'archive', 'Scenery tests',
         section('Research &nbsp; / &nbsp; Enhanced scenery', 'Did the new scenery change any shots?',
                 'We fired each missile twice, once with the original graphics and once with the new renderer. All 147 pairs matched down to the missile path, damage and outcome. To see how the enemy pilots behaved, see the <a href="campaign.html">floppy comparison</a>.') +
         slots(read(SITE / 'results.html'), rows=results))
    save('robots.txt', 'User-agent: *\nAllow: /\nSitemap: ' + WEB + 'sitemap.xml\n')
    save('sitemap.xml', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
         ''.join('<url><loc>' + WEB + ('' if path.name == 'index.html' else path.name) + '</loc></url>'
                 for path in sorted(out.glob('*.html')) if path.name not in ('cards.html', 'trailer-original.html', 'changelog.html')) + '</urlset>')
    save('.nojekyll', '')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    build(parser.parse_args().out.resolve())
