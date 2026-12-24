// Origin's CD cinematics are layered resources. This reads only the user's local discs.
// Animation timings and scene composites below are viewer choices, not game scripts.
const archives = [
  { offset: 5488640, size: 24574801, label: 'Strike Commander' },
  { offset: 47003648, size: 14420784, label: 'Tactical Operations' }
];
const view = bytes => new DataView(bytes.buffer, bytes.byteOffset, bytes.length);
const chars = (bytes, offset, n) => String.fromCharCode(...bytes.subarray(offset, offset + n));
function ensure(ok) {
  if (!ok) throw new Error('Unexpected cinematic data. Check that this is the supported CD edition.');
}

async function catalog(api, archive) {
  const {offset, size} = archive;
  const count = view(await api.read(offset, 8)).getUint32(0, true);
  ensure(count > 0 && count < 4096);
  const bytes = await api.read(offset + 8, 74 * count);
  const reader = view(bytes);
  const files = new Map();
  for (let start = 0; start < bytes.length; start += 74) {
    const name = chars(bytes, start + 1, 65).split('\0')[0].split('\\MIDGAMES\\')[1];
    if (!name) continue;
    const at = reader.getUint32(start + 66, true);
    const length = reader.getUint32(start + 70, true);
    ensure(at + length <= size && length <= 4 * 1024 * 1024);
    files.set(name, () => api.read(offset + at, length));
  }
  return files;
}

// Little-endian LZW codes grow from 9 to 12 bits. 256 resets the table.
function expand(src) {
  const size = view(src).getUint32(0, true);
  ensure(size > 0 && size <= 1024 * 1024);
  const bytes = new Uint8Array(size);
  const prefix = new Uint16Array(4096), suffix = new Uint8Array(4096);
  const stack = new Uint8Array(4097);
  let p = 0, next = 258, width = 9, bit = 32, last = -1, lead = 0;
  while (p < size) {
    ensure(bit + width <= 8 * src.length);
    const at = bit >> 3;
    const code = ((src[at] | src[at + 1] << 8 | src[at + 2] << 16) >>> (bit & 7)) & ((1 << width) - 1);
    bit += width;
    if (code === 256) { next = 258; width = 9; last = -1; continue; }
    ensure(code !== 257 && code <= next && (last >= 0 || code < 256));
    let current = code, depth = 0;
    if (current === next) { stack[depth++] = lead; current = last; }
    while (current > 255) {
      ensure(current < next && depth < 4096);
      stack[depth++] = suffix[current];
      current = prefix[current];
    }
    lead = current;
    ensure(p + depth < size);
    bytes[p++] = lead;
    while (depth) bytes[p++] = stack[--depth];
    if (last >= 0 && next < 4096) {
      prefix[next] = last;
      suffix[next++] = lead;
      if (next === 1 << width && width < 12) width++;
    }
    last = code;
  }
  return bytes;
}

function directory(bytes, compressed = true) {
  const data = view(bytes);
  const end = data.getUint32(0, true);
  const first = data.getUint32(4, true) & 0xffffff;
  ensure(end <= bytes.length && first >= 8 && first <= end && first <= 8192 && first % 4 === 0);
  const items = [];
  let total = 0;
  for (let i = 4; i < first; i += 4) {
    const offset = data.getUint32(i, true) & 0xffffff;
    const stop = i + 4 < first ? data.getUint32(i + 4, true) & 0xffffff : end;
    ensure(offset >= first && offset <= stop);
    let item = bytes.subarray(offset, stop);
    if (compressed && item.length && bytes[i + 3] === 32) item = expand(item);
    total += item.length;
    ensure(total <= 16 * 1024 * 1024);
    items.push(item);
  }
  return items;
}

// Decode scanline records directly into a 320x200 indexed display. The origin in
// the frame header defines the clipping box. Runs already use scene coordinates.
function drawFrame(frame, image, palette, dx = 0, dy = 0) {
  const data = view(frame);
  let p = 8;
  while (p + 2 <= frame.length) {
    const flag = data.getUint16(p, true);
    p += 2;
    if (!flag) break;
    let left = flag >>> 1;
    let x = data.getInt16(p, true) + dx;
    const y = data.getInt16(p + 2, true) + dy;
    p += 4;
    while (left) {
      const run = flag & 1 ? frame[p++] : left * 2;
      const n = run >>> 1, repeat = run & 1;
      ensure(n > 0 && n <= left && p + (repeat ? 1 : n) <= frame.length);
      if (y >= 0 && y < 200) {
        const lo = Math.max(0, -x), hi = Math.min(n, 320 - x);
        for (let k = lo; k < hi; k++) {
          const rgb = frame[p + (repeat ? 0 : k)] * 3;
          const pixel = (320 * y + x + k) * 4;
          image[pixel] = palette[rgb];
          image[pixel + 1] = palette[rgb + 1];
          image[pixel + 2] = palette[rgb + 2];
          image[pixel + 3] = 255;
        }
      }
      x += n; left -= n; p += repeat ? 1 : n;
    }
  }
}

function decodePack(bytes, key) {
  const tracks = [], palettes = new Map();
  const items = directory(bytes);
  items.forEach((item, slot) => {
    if (item.length < 8) return;
    const info = view(item);
    const start = info.getUint16(0, true), count = info.getUint16(2, true);
    if (start + count <= 256 && item.length === 4 + count * 3) {
      const rgb = new Uint8Array(768);
      for (let i = 0; i < 3 * count; i++) rgb[3 * start + i] = Math.round(item[4 + i] * 255 / 63);
      palettes.set(slot, {rgb, start, count});
      return;
    }
    const end = info.getUint32(0, true);
    if (end > item.length || end < 8 || info.getUint32(4, true) > end) return;
    const frames = directory(item, false);
    if (!frames.length) return;
    const embedded = chars(item, end + 8, 8) === 'PAL CMAP' && end + 788 <= item.length
      ? item.subarray(end + 20, end + 788) : null;
    const poster = frames.reduce((best, f, i) => f.length > frames[best].length ? i : best, 0);
    tracks.push({slot, frames, embedded, poster});
  });
  return {key, tracks, palettes};
}

function colours(pack, track, select = 'auto') {
  const out = new Uint8Array(768);
  const {palettes, tracks} = pack;
  const nearest = (l, r) => Math.abs(l - track.slot) - Math.abs(r - track.slot);
  const ref = tracks.filter(t => t.embedded).sort((a,b) => nearest(a.slot, b.slot))[0];
  if (ref) out.set(ref.embedded);
  for (const k of [...palettes.keys()].sort(nearest).reverse()) {
    const {rgb, start, count} = palettes.get(k);
    out.set(rgb.subarray(3 * start, 3 * (start + count)), 3 * start);
  }
  if (track.embedded) out.set(track.embedded);
  // Two aircraft paintings deliberately leave the low 48 entries solid
  // magenta / blue. The scene palette supplies the grey gradient there.
  if (select === 'auto' && mixedPalette(pack.key, track.slot)) {
    out.set(palettes.get(11).rgb.subarray(0, 3 * 48));
  }
  if (select === 'auto') select = paletteChoice[pack.key]?.[track.slot];
  if (palettes.has(+select)) {
    const {rgb, start, count} = palettes.get(+select);
    out.set(rgb.subarray(3 * start, 3 * (start + count)), 3 * start);
  }
  return out;
}


const paletteChoice = { MID1: {7: 58}, MID3: {13: 21, 24: 19} };
const mixedPalette = (key, slot) => key === 'MID15' && (slot === 3 || slot === 9);

// IFF lengths are big-endian and chunks include an even-byte pad. Only the text
// inside MGnn / DATA or SPOK records belongs in the script reader.
function* chunks(bytes, start = 0) {
  const reader = view(bytes);
  for (let at = start; at + 8 <= bytes.length;) {
    const length = reader.getUint32(at + 4);
    const end = at + 8 + length;
    ensure(end <= bytes.length);
    yield [chars(bytes, at, 4), bytes.subarray(at + 8, end)];
    at = end + (length & 1);
  }
}

function scripts(bytes) {
  const result = new Map();
  for (const [kind, group] of chunks(bytes)) {
    const tag = chars(group, 0, 4);
    if (kind !== 'FORM' || !/^MG\d\d$/.test(tag)) continue;
    const lines = [];
    for (const [section, part] of chunks(group, 4)) {
      if (section !== 'FORM' || !['DATA','SPOK'].includes(chars(part, 0, 4))) continue;
      for (const [type, text] of chunks(part, 4)) {
        if (type !== 'TEXT') continue;
        ensure(text.length < 4096);
        const line = chars(text, 0, text.length).split('\0')[0].replace(/\s+/g, ' ').trim();
        if (line) lines.push(line);
      }
    }
    result.set(+tag.slice(2), lines);
  }
  return result;
}


// Credits share IFF framing, but LINE 0 is a picture and LINE 8 a pause.
// The CD's inline role marker (1) has eight more bytes before the text.
function readCredits(bytes) {
  const lines = [];
  for (const [type, form] of chunks(bytes)) {
    if (type !== 'FORM' || chars(form, 0, 4) !== 'CRED') continue;
    for (const [tag, line] of chunks(form, 4)) {
      if (tag !== 'LINE' || !(line[0] > 0 && line[0] < 8)) continue;
      const at = line[0] === 1 ? 9 : 1;
      const text = chars(line, at, 128).split('\0')[0].trim();
      if (text) lines.push({type:line[0], text});
    }
  }
  return lines;
}

function voice(bytes) {
  ensure(chars(bytes, 0, 19) === 'Creative Voice File');
  const p = view(bytes).getUint16(20, true);
  const n = view(bytes).getUint32(p, true) >>> 8;
  ensure(bytes[p] === 1 && bytes[p + 5] === 0 && n > 2 && p + 4 + n <= bytes.length);
  const rate = Math.round(1000000 / (256 - bytes[p + 4]));
  ensure(rate >= 8000 && rate <= 48000);
  const pcm = bytes.subarray(p + 6, p + 4 + n);
  return {rate, pcm};
}

// Titles and sample backdrops are descriptive labels for browsing the art.
// Slots are zero-based PAK indices. Some backgrounds are in the shared pack.
const reels = [
  ['MID1', 'Opening dogfight', 13],
  ['MID2', 'Behind bars', 0],
  ['MID3', 'Airfield under fire', 1],
  ['MID5', 'Night patrol', 3],
  ['MID12', 'Istanbul airport', 7],
  ['MID14', 'Runway and hangar', 5],
  ['MID15', 'Air intercept', 2],
  ['MID16', 'By candlelight', 0],
  ['MID17', 'Scramble', 4],
  ['MID20', 'Bailout', 9],
  ['MID36', 'Sunset at the base', 8],
  ['MIDGAMES', 'Shared artwork', 50],
  ['TO1MID1', 'Flight at sunset', 4],
  ['TO1MID2', 'Valley flight', 0],
  ['TO1MID3', 'Title cards', 0]
];
const layers = {
  MID1: {0:6,1:6,2:7,6:'sky',7:'sky',9:'sky',10:7,11:'sky',13:'sun',14:'sky',15:'sky',16:'sun',17:'sky',18:'sky',19:'sun',20:'sky',21:'sky',22:'sun',23:'sky',29:'sky',33:'sun',34:'sky',35:'sky'},
  MID2: {2:0,3:0,4:0,5:0},
  MID3: {0:11,3:2,4:2,5:4,6:4,7:2,8:2,9:7,10:7,12:11,13:11,14:11,15:11,16:11,24:25},
  MID5: {0:1,3:1,4:2,5:1,6:9,7:1,8:1,10:1,13:1,24:2,25:2,26:2,27:2,28:2},
  MID12: {2:1,6:3,7:4,8:5,9:5,10:2,11:2,12:5,13:14,14:5},
  MID14: {1:'sky',2:1,5:4,7:'sky',8:7,11:9},
  MID15: {0:3,1:'sky',2:'sun',3:'sky',4:9,5:'sun',6:'sky',7:'sky',8:'sky',9:'sky',10:'sky'},
  MID16: {2:0,3:1,4:1,5:1},
  MID17: {0:2,4:3,5:1,6:3,7:3},
  MID20: {0:4,1:4,2:4,3:4,4:'sky',5:'sky',6:'sky',7:'sun',8:'sky',9:'sun'},
  MID36: {0:16,1:2,2:16,3:18,4:16,5:16,6:16,8:7,9:7,10:7,11:15,12:11,13:11,14:11,15:16,17:16,18:16,19:16,20:18,21:18,22:18,23:18,24:18,25:18,26:18,27:18,28:16,29:7},
  MIDGAMES: {4:42,13:1,14:1,15:14,16:1,17:16,19:42,20:44,21:44,24:42,29:44,33:42,34:33,35:33,39:33,48:44,49:42,50:42},
  TO1MID1: {4:2,6:2,7:2,8:2,9:2,10:2,11:2,12:2,13:2,14:2,15:2,17:2},
  TO1MID2: {6:0,7:0}
};

function render(target, track, index, pal) {
  const frame = track.frames[index], info = view(frame);
  const left = info.getInt16(2, true), top = info.getInt16(4, true);
  const width = info.getInt16(0, true) + left + 1;
  const height = info.getInt16(6, true) + top + 1;
  // Match the 128-line letterbox common to the reels. Some special effects
  // and lettering use a local pivot around (0,0) instead of scene coordinates.
  const pivot = left > 0 || (width < 100 && top > 0);
  const x = pivot ? Math.floor((320 - width) / 2) + left : 0;
  const y = pivot || height === 200 || height === 128
    ? Math.floor((200 - height) / 2) + top
    : top < -127 ? 0 : 36;
  drawFrame(frame, target, pal, x, y);
}

const trackTitles = {
  MID1: 'Pilot|Pilot portrait|On foot|Ground detail|#|#|Canopy|Landscape|#|Debris|Flight suit|Effect|Empty frames|Flypast|Title logo|Explosion|Oncoming jet|Close pass|Smoke trails|Distant pair|Banking jet|Direct hit|Pursuit|Breakaway|Throttle|Pilot|Aircraft detail|Lettering|#|Strike|Parachute I|Parachute II|Parachute III|Head on|Formation|Fireball',
  MID2: 'Interior|Map|Detail|Silhouette|Doorway|Figure',
  MID3: 'Debris|Burning airfield|Skyline|Low pass|Mountains|Ground|Taxiway|Tree line|Smoke|Asphalt|Runway|Approach|Smoke trail|Canopy|Formation|Jet|Blast|#|#|#|#|#|#|#|Tree line|Mountain sky',
  MID5: 'Lookout|Alley|Wall|Night patrol|Detail|Movement|Silhouette|Patrol|Distant figure|Street|Patrol|Boundary|Passage|Door|#|#|#|#|#|#|#|#|#|#|Clothing|Uniform|Close-up|Turning|Lookout|Effects|#|Window',
  MID12: 'Briefcase|Control tower|Portrait|Tarmac|Hangar doors|Hangars|Shadow|On the move|Approach|Figure|Suit|Lapel|Pistol|Muzzle flash|Gunman|Suit|Open case',
  MID14: '0|Runway|Passing jet|#|Hangar|Head on|#|Tarmac|Approach|Interior|#|Cockpit detail|Cockpit',
  MID15: 'Pilot|Formation|Close pass|Cockpit|Pilot|Jets|Flight|Canopy|Jet|Close-up|Flight',
  MID16: 'Candlelight|Table|Portrait|Detail I|Detail II|Detail III',
  MID17: 'Pilot|Airbase|Salute|Runway|Takeoff|Silhouette|Cockpit detail|Passing jet',
  MID20: 'Pilot|Flight suit|Dust|On foot|Tree line|Trails|Parachute|Flight|Approach|Close pass|Sky I|Sky II|Sky III',
  MID36: 'Tower|Rollout|Runway|Ground crew|Hills|Wing|Aircraft|Hangar sunset|Jet at sunset|Distant figure|Onlookers|Equipment|Detail I|Detail II|Detail III|Hangars|Sunset sky|Descending|Flight line|Mountain ridge|Crew member|Crew member|Wave|Ground crew|Crew member|Crew member|Crew member|Tail|Control tower|Aircraft',
  MIDGAMES: 'Effects|Village|#|#|Canopy|#|#|#|#|#|#|#|Console|Face detail|Silhouette|Shadow|Figure|Detail|Radio|Tree line|Smoke|Smoke|#|#|Landscape|#|Title|#|#|Aircraft|Effects|#|Cross|Hilltop|Figure|Figures|#|#|#|Detail|#|#|Golden sky|#|Violet sky|#|#|#|Side view|Aircraft|Head on',
  TO1MID1: 'Sunset|#|Clouds|#|Jet|#|Cloud layer|Jet|Head on|Wing|Wing|Wing|Wing|Wing|Wing|Runway|Sky|Cloud layer',
  TO1MID2: 'Valley|#|Rolling hills|#|Sunlight|#|Controls|Canopy',
  TO1MID3: 'Location|Time card|Effect'
};
const titleOf = (key, track) => trackTitles[key].split('|')[track.slot] || 'Artwork';
const pad = n => String(n).padStart(2, '0');
const trackLabel = (key, t) => pad(t.slot) + ' · ' + titleOf(key, t);

function makeOption(select, text, value) {
  select.append(new Option(text, value));
}

// Some tracks store the background or body as frame 0, then animate a hand,
// mouth, moving jet, etc. over it. Always allow inspecting the raw drawings.
const baseFrames = {
  MID1:[0,1,2,10,24], MID3:[1,3,8,11,12,25], MID5:[3,25,31], MID14:[9],
  MID15:[0,4], MID16:[3,4,5], MID17:[0], MID20:[1],
  MID36:[3,20,21,24,25,26], MIDGAMES:[1,18], TO1MID1:[0,2], TO1MID2:[0,4]
};
const usesBase = (key, t) => !!baseFrames[key]?.includes(t.slot);

// Original viewer montages. Each cue addresses an archive slot, optionally
// [slot, first frame, last frame, length in viewer ticks]. Still frames get
// screen time, and certain long flybys are cut to the approach. The game
// executable governs the actual scenes; we do not emulate its script here.
const cuts = {
  MID1: [14, [14,10,10,12], [34,0,30], 24, [13,75,100], 23, 18, [17,0,42], 22, 29, 21, 33, 15, [14,10,10,20]],
  MID2: [0,2,3,4,5,1],
  MID3: [11,14,15,13,16,8,1],
  MID5: [31,1,8,3,4,7,0,27,28],
  MID12:[1,0,3,7,8,2,14,13,16],
  MID14:[9,11,5,12,2,8],
  MID15:[1,3,0,6,7,2,9,4,5,10],
  MID16:[0,2,1,3,4,5,0],
  MID17:[1,2,0,6,[4,34,75],7],
  MID20:[7,[9,0,29],6,0,2,3,1],
  MID36:[7,0,6,8,[1,30,76],3,23,21,22,29],
  MIDGAMES:[1,14,17,18,4,48,49,50,20,24,33],
  TO1MID1:[0,4,[2,12,59],7,8],
  TO1MID2:[0,2,4],
  TO1MID3:[0,[0,4,4,16],1,[1,3,3,16],2]
};

function storyboard(pack) {
  let length = 0;
  const shots = cuts[pack.key].map(cue => {
    const [slot, first = 0, last, ticks] = Array.isArray(cue) ? cue : [cue];
    const track = pack.tracks.find(t => t.slot === slot);
    ensure(track);
    const count = (last ?? track.frames.length - 1) - first + 1;
    ensure(count > 0 && first + count <= track.frames.length);
    const start = length;
    length += ticks ?? Math.max(14, count);
    return {track, first, count, start, end:length};
  });
  return {shots, length};
}


// The still is a browsing aid. Once play starts the CD draws every frame.
export async function poster(api,key,scene){
  const files=await catalog(api,archives[+key.startsWith('TO')]);
  const pack=decodePack(await files.get(key+'.PAK')(),key);
  const canvas=new Uint8ClampedArray(320*200*4);
  const slot=scene===33?32:scene===34?34:reels.find(r=>r[0]===key)[2];
  const sky=layers[key]?.[slot];
  if(sky==='sun'||sky==='sky'||scene===34){
    const shared=key==='MIDGAMES'?pack:decodePack(await files.get('MIDGAMES.PAK')(),'MIDGAMES');
    const base=shared.tracks.find(t=>t.slot===(sky==='sun'?42:44));
    if(base)render(canvas,base,base.poster,colours(shared,base));
  }
  function layer(n,depth){
    if(depth>4||typeof n!=='number')return;
    const t=pack.tracks.find(t=>t.slot===n);
    if(!t)return;
    layer(layers[key]?.[n],depth+1);
    const pal=colours(pack,t);
    if(usesBase(key,t))render(canvas,t,0,pal);
    render(canvas,t,t.poster,pal);
  }
  layer(slot,0);
  return canvas;
}

export async function inspect(root, api, initial, scene) {
  const screen = document.createElement('div');
  screen.className = 'workspace cine';
  screen.innerHTML = `
    <aside class="rail">
      <label class="eyebrow" for="cine-reel">Cinematic reel · spoilers</label>
      <select id="cine-reel" disabled></select>
      <div class="muted" data-info role="status">Reading the CD archives…</div>
      <div class="listing" aria-label="Artwork tracks"></div>
    </aside>
    <div class="stage">
      <div role="alert" hidden></div>
      <section class="panel" data-player hidden>
        <header class="toolbar">
          <span class="eyebrow" data-heading></span>
          <span class="muted" data-source></span>
          <button class="btn" data-preview title="Play a silent montage of highlights from this reel">Silent montage</button>
          <button class="btn" data-full hidden>Full screen</button>
        </header>
        <div class="cine-screen"><canvas width="320" height="200" tabindex="0" title="Space to play, arrow keys to step" aria-label="Cinematic frame"></canvas></div>
        <div class="toolbar cine-play">
          <button class="btn primary" data-play>Play</button>
          <button class="btn" data-prev aria-label="Previous frame" title="Previous frame">◀</button>
          <input aria-label="Frame" type="range" min="1" value="1">
          <button class="btn" data-next aria-label="Next frame" title="Next frame">▶</button>
          <output></output>
          <select aria-label="Playback speed"><option>4 fps</option><option selected>8 fps</option><option>12 fps</option><option>16 fps</option><option>24 fps</option></select>
        </div>
        <div class="toolbar cine-display">
          <label>Backdrop <select data-back></select></label>
          <label>Palette <select data-colour></select></label>
          <label hidden><input type="checkbox" data-base> Base frame</label>
        </div>
        <div class="toolbar cine-stops" hidden>
          <label>Jump to shot <select data-shot></select></label>
          <button class="btn" data-isolate>Inspect layer</button>
        </div>
        <div class="muted" data-caption></div>
      </section>
      <section class="panel" data-audio hidden>
        <div class="toolbar">
          <span class="eyebrow">CD audio</span>
          <select data-bank aria-label="Voice bank"></select>
          <select data-clip aria-label="Recording"></select>
          <button class="btn" data-listen>Listen</button>
          <label><input type="checkbox" data-through> Play through</label>
        </div>
        <div class="muted" data-track></div>
        <details>
          <summary>Script cards</summary>
          <ol></ol>
        </details>
      </section>
      <details class="panel" data-credits>
        <summary>Original game credits</summary>
        <div class="toolbar">
          <select data-edition aria-label="Credits edition">
            <option value="0">Strike Commander</option>
            <option value="1">Tactical Operations</option>
          </select>
          <span class="muted" data-byline></span>
        </div>
        <div class="cine-roll" tabindex="0" aria-label="Credits"></div>
      </details>
      <div class="muted cine-notes">Some scenes contain bright flashes. You can look through the animation layers, recordings and script cards separately. The game controls the camera and cues the dialogue, so the timing, backdrops and colours here may differ from what you remember.</div>
    </div>`;
  root.replaceChildren(screen);
  const $ = q => screen.querySelector(q);
  const reel = $('#cine-reel'), list = $('.listing'), info = $('[data-info]');
  const player = $('[data-player]'), canvas = $('.cine-screen canvas');
  const context = canvas.getContext('2d'), pixels = context.createImageData(320, 200);
  const play = $('[data-play]'), slider = $('input[type=range]'), speed = $('.cine-play select');
  const prev = $('[data-prev]'), next = $('[data-next]'), back = $('[data-back]'), colour = $('[data-colour]');
  const audio = $('[data-audio]'), bank = $('[data-bank]'), clip = $('[data-clip]'), listen = $('[data-listen]');
  const alert = $('[role=alert]');
  const base = $('[data-base]'), preview = $('[data-preview]'), shotSelect = $('[data-shot]');
  const full = $('[data-full]');
  let montage, shot, savedTrack;
  let pack, selected, frame, timer, palette, backdrop, shared, catalogs, cards;
  let recordings = [], output, sound, gone = false, generation = 0, audioGeneration = 0;

  function pause() {
    clearTimeout(timer);
    timer = null;
    play.textContent = 'Play';
  }
  function quiet() {
    if (sound) { sound.onended = null; sound.stop(); sound.disconnect(); sound = null; }
    listen.textContent = 'Listen';
  }
  function fail(error) {
    if (gone) return;
    alert.textContent = error.message || String(error);
    alert.hidden = false;
  }

  function compose(image, track, i, pal, includeFirst) {
    if (includeFirst && i !== 0 && usesBase(pack.key, track)) render(image, track, 0, pal);
    render(image, track, i, pal);
  }

  function show(i) {
    const total = montage ? montage.length : selected.frames.length;
    frame = (i + total) % total;
    slider.value = frame + 1;
    $('output').textContent = (frame + 1) + ' / ' + total;
    let index = frame;
    if (montage) {
      const cue = montage.shots.find(s => frame < s.end);
      if (cue !== shot) {
        shot = cue;
        shotSelect.value = cue.start;
        selected = cue.track;
        highlight();
        paintGround(backdrop, layers[pack.key]?.[selected.slot]);
        palette = colours(pack, selected);
      }
      index = cue.first + Math.floor((frame - cue.start) * cue.count / (cue.end - cue.start));
    }
    pixels.data.set(backdrop);
    compose(pixels.data, selected, index, palette, montage || base.checked);
    context.putImageData(pixels, 0, 0);
  }

  function highlight() {
    for (const el of list.children) el.setAttribute('aria-pressed', +el.dataset.slot === selected.slot);
    $('[data-heading]').textContent = trackLabel(pack.key, selected);
    canvas.setAttribute('aria-label', reel.selectedOptions[0].text + ', ' + titleOf(pack.key, selected));
  }

  function displayControls(isPreview, length) {
    $('.cine-display').hidden = isPreview;
    $('.cine-stops').hidden = !isPreview;
    preview.textContent = isPreview ? 'Back to layer' : 'Silent montage';
    preview.title = isPreview ? 'Return to the selected artwork' : 'Play a silent montage of highlights from this reel';
    slider.max = length;
    play.disabled = prev.disabled = next.disabled = slider.disabled = speed.disabled = length === 1;
  }

  preview.onclick = () => {
    if (montage) {
      selectTrack(savedTrack.track);
      back.value = savedTrack.back;
      colour.value = savedTrack.colour;
      base.checked = savedTrack.base;
      frame = savedTrack.frame;
      repaint();
      return;
    }
    pause();
    savedTrack = {track:selected, frame, back:back.value, colour:colour.value, base:base.checked};
    montage = storyboard(pack);
    shotSelect.replaceChildren();
    montage.shots.forEach(({track, start}, i) => makeOption(shotSelect, pad(i + 1) + ' · ' + titleOf(pack.key, track), start));
    displayControls(true, montage.length);
    $('[data-caption]').textContent = 'Flight Deck montage · We chose the cuts and timing for this preview.' +
      (audio.hidden ? '' : ' Play CD recordings separately below.');
    show(0);
    play.click();
  };
  shotSelect.onchange = () => show(+shotSelect.value);
  $('[data-isolate]').onclick = () => {
    const i = shot.first + Math.floor((frame - shot.start) * shot.count / (shot.end - shot.start));
    selectTrack(selected);
    show(i);
  };
  canvas.onkeydown = e => {
    const control = {Space:play, ArrowLeft:prev, ArrowRight:next}[e.code];
    if (control) { e.preventDefault(); control.click(); }
  };
  if (document.fullscreenEnabled) {
    full.hidden = false;
    player.onfullscreenchange = () => { full.textContent = document.fullscreenElement ? 'Exit full screen' : 'Full screen'; };
    full.onclick = () => (document.fullscreenElement ? document.exitFullscreen() : player.requestFullscreen()).catch(fail);
  }

  function tick() {
    timer = setTimeout(() => {
      if (gone || !screen.isConnected) return;
      try { show(frame + 1); tick(); } catch (e) { pause(); fail(e); }
    }, 1000 / parseInt(speed.value, 10));
  }
  play.onclick = () => {
    if (timer) { pause(); return; }
    play.textContent = 'Pause';
    tick();
  };
  slider.oninput = () => { pause(); show(+slider.value - 1); };
  prev.onclick = () => { pause(); show(frame - 1); };
  next.onclick = () => { pause(); show(frame + 1); };

  function paintGround(data, slot, depth = 0) {
    if (!depth) data.fill(0);
    if (slot === undefined || slot === 'clear' || depth >= 3) return;
    const external = slot === 'sky' || slot === 'sun';
    const source = external ? shared : pack;
    const layer = source.tracks.find(t => t.slot === (external ? (slot === 'sun' ? 42 : 44) : Number(slot)));
    if (layer) {
      if (!external) paintGround(data, layers[source.key]?.[layer.slot], depth + 1);
      if (source === pack) compose(data, layer, layer.poster, colours(source, layer), true);
      else render(data, layer, layer.poster, colours(source, layer));
    }
  }
  function repaint() {
    paintGround(backdrop, back.value);
    palette = colours(pack, selected, colour.value);
    show(frame);
  }
  base.onchange = back.onchange = colour.onchange = repaint;

  function selectTrack(track) {
    pause();
    montage = shot = null;
    selected = track;
    highlight();
    $('[data-source]').textContent = pack.key + '.PAK  ·  320 × 200';
    base.checked = usesBase(pack.key, track);
    base.parentElement.hidden = !base.checked;
    displayControls(false, track.frames.length);
    back.replaceChildren();
    makeOption(back, 'No backdrop', 'clear');
    makeOption(back, 'Shared · golden sky', 'sun');
    makeOption(back, 'Shared · violet sky', 'sky');
    for (const t of pack.tracks) if (t !== track) makeOption(back, trackLabel(pack.key, t), t.slot);
    back.value = layers[pack.key]?.[track.slot] ?? 'clear';
    colour.replaceChildren();
    if (mixedPalette(pack.key, track.slot)) {
      makeOption(colour, 'Scene mix', 'auto');
      makeOption(colour, 'Embedded', 'raw');
    } else if (paletteChoice[pack.key]?.[track.slot]) {
      makeOption(colour, 'PAK ' + paletteChoice[pack.key][track.slot] + ' · preview', 'auto');
      makeOption(colour, 'Nearby', 'raw');
    } else {
      makeOption(colour, track.embedded ? 'Embedded' : 'Estimated', 'auto');
    }
    for (const k of pack.palettes.keys()) makeOption(colour, 'PAK ' + pad(k), k);
    $('[data-caption]').textContent = track.frames[track.poster].length === 10
      ? 'This track stores six transparent frames.'
      : 'Choose “No backdrop” for the isolated layer.' +
        (base.parentElement.hidden ? ' Some frames are transparent.' : ' Clear “Base frame” to inspect individual drawings.');
    backdrop = new Uint8ClampedArray(pixels.data.length);
    frame = track.poster;
    repaint();
  }

  function thumbnails(feature) {
    list.replaceChildren();
    const ordered = [feature, ...pack.tracks.filter(t => t !== feature)];
    for (const track of ordered) {
      const button = document.createElement('button');
      button.dataset.slot = track.slot;
      button.innerHTML = '<canvas width="320" height="200" aria-hidden="true"></canvas><span></span><small></small>';
      const preview = button.firstChild.getContext('2d');
      paintGround(pixels.data, layers[pack.key]?.[track.slot]);
      compose(pixels.data, track, track.poster, colours(pack, track), true);
      preview.putImageData(pixels, 0, 0);
      button.querySelector('span').textContent = trackLabel(pack.key, track);
      button.lastChild.textContent = track.frames.length === 1 ? 'Still' : track.frames.length + ' frames';
      button.onclick = () => selectTrack(track);
      list.append(button);
    }
    list.scrollTop = 0;
  }

  async function listenToClip() {
    const token = audioGeneration;
    try {
      output ||= new AudioContext();
      await output.resume();
      if (gone || token !== audioGeneration) return;
      quiet();
      const {pcm, rate} = recordings[+clip.value];
      const buffer = output.createBuffer(1, pcm.length, rate);
      const data = buffer.getChannelData(0);
      for (let i = 0; i < pcm.length; i++) data[i] = (pcm[i] - 128) / 256;
      sound = output.createBufferSource();
      sound.buffer = buffer;
      sound.connect(output.destination);
      sound.onended = () => {
        if (gone || token !== audioGeneration) return;
        sound.disconnect();
        sound = null;
        listen.textContent = 'Listen';
        if ($('[data-through]').checked && +clip.value + 1 < recordings.length) {
          clip.value = +clip.value + 1;
          listenToClip();
        }
      };
      listen.textContent = 'Stop';
      sound.start();
    } catch (error) { fail(error); }
  }
  clip.onchange = quiet;
  listen.onclick = () => sound ? quiet() : listenToClip();

  async function loadBank() {
    const token = ++audioGeneration;
    quiet();
    listen.disabled = clip.disabled = true;
    clip.replaceChildren();
    const file = bank.value, isTO = file.startsWith('TO');
    const no = isTO ? 1 : +file.match(/\d+/)[0];
    const lines = cards[+isTO].get(no) || [];
    $('summary').textContent = 'Script cards · ' + lines.length;
    $('ol').replaceChildren(...lines.map(text => {
      const li = document.createElement('li');
      li.textContent = text;
      return li;
    }));
    $('[data-track]').textContent = 'Reading recordings…';
    try {
      const bytes = await catalogs[+isTO].get(file)();
      if (gone || token !== audioGeneration) return;
      recordings = directory(bytes, false).map(voice);
      recordings.forEach(({pcm, rate}, i) => {
        makeOption(clip, 'Clip ' + pad(i + 1) + ' · ' + (pcm.length / rate).toFixed(1) + ' s', i);
      });
      listen.disabled = clip.disabled = false;
      $('[data-track]').textContent = file + ' · Cards and recordings follow their own archive order.';
    } catch (e) {
      if (token === audioGeneration) { $('[data-track]').textContent = ''; fail(e); }
    }
  }
  bank.onchange = loadBank;

  async function openReel() {
    const token = ++generation;
    pause();
    quiet();
    ++audioGeneration;
    const [key, , first] = reels[+reel.value];
    info.textContent = 'Reading ' + key + '.PAK…';
    alert.hidden = true;
    player.hidden = audio.hidden = true;
    list.replaceChildren();
    try {
      const bytes = key === shared.key ? null : await catalogs[+key.startsWith('TO')].get(key + '.PAK')();
      if (gone || token !== generation) return;
      pack = bytes ? decodePack(bytes, key) : shared;
      const feature = pack.tracks.find(t => t.slot === first);
      ensure(feature);
      info.textContent = pack.tracks.length + ' tracks · ' + pack.tracks.reduce((sum, t) => sum + t.frames.length, 0) + ' frames';
      thumbnails(feature);
      selectTrack(feature);
      player.hidden = false;
      const name = key.startsWith('TO') ? 'TOMIDVOC.PAK' : (key === shared.key ? (scene===34?'MID34':'MID33') : key) + 'VOC.PAK';
      if ([...bank.options].some(opt => opt.value === name)) {
        bank.value = name;
        audio.hidden = false;
        await loadBank();
      }
    } catch (e) {
      if (token === generation) { info.textContent = 'Couldn’t read this reel.'; fail(e); }
    }
  }

  const edition = $('[data-edition]'), roll = $('.cine-roll');
  async function displayCredits() {
    const id = +edition.value, file = ['CREDITS.IFF', 'TOCREDTS.IFF'][id];
    roll.replaceChildren();
    $('[data-byline]').textContent = 'Reading ' + file + '…';
    try {
      const entries = readCredits(await catalogs[id].get(file)());
      if (gone || id !== +edition.value) return;
      const fragment = document.createDocumentFragment();
      for (const entry of entries) {
        const line = document.createElement(entry.type === 7 ? 'h3' : 'div');
        if ([1, 2, 6].includes(entry.type)) line.className = 'cine-role';
        line.textContent = entry.text;
        fragment.append(line);
      }
      roll.replaceChildren(fragment);
      roll.scrollTop = 0;
      $('[data-byline]').textContent = file + ' · ' + entries.length + ' lines';
    } catch (error) { $('[data-byline]').textContent = error.message; }
  }
  edition.onchange = displayCredits;
  $('[data-credits]').ontoggle = e => {
    if (e.target.open && !roll.childElementCount) displayCredits();
  };

  catalogs = await Promise.all(archives.map(a => catalog(api, a)));
  shared = decodePack(await catalogs[0].get('MIDGAMES.PAK')(), 'MIDGAMES');
  cards = await Promise.all(['MIDGAMES.IFF', 'MIDGAMS2.IFF'].map(async (n, i) => scripts(await catalogs[i].get(n)())));
  archives.forEach(({label}, i) => {
    const group = document.createElement('optgroup');
    group.label = label;
    reel.append(group);
    reels.forEach(([name, title], index) => {
      if (+name.startsWith('TO') === i) makeOption(group, title, index);
    });
  });
  for (const no of [1,2,5,12,15,16,17,20,33,34,36]) makeOption(bank, 'Reel ' + pad(no), 'MID' + no + 'VOC.PAK');
  makeOption(bank, 'Tactical Ops', 'TOMIDVOC.PAK');
  reel.value=String(Math.max(0,reels.findIndex(r=>r[0]===initial)));
  reel.onchange = openReel;
  reel.disabled = false;
  await openReel();
  return () => {
    gone = true;
    pause();
    quiet();
    if (output) output.close();
  };
}

