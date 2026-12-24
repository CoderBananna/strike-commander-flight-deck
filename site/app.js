'use strict';
const $ = sel => document.querySelector(sel);
const all = sel => Array.from(document.querySelectorAll(sel));
const nav = $('#nav'), menu = $('#menu'), archive = $('#nav details');
const active = all('[data-page]').find(link => document.body.classList.contains(link.dataset.page));
if (active) active.setAttribute('aria-current', 'page');
function setMenu(open) {
  nav.classList.toggle('open', open);
  menu.setAttribute('aria-expanded', open);
  if (!open) archive.open = false;
}
menu.onclick = () => setMenu(!nav.classList.contains('open'));
document.addEventListener('click', e => {
  if (!archive.contains(e.target)) archive.open = false;
  if (!e.target.closest('.mast') || e.target.closest('a')) setMenu(false);
});
document.addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  if (archive.open) { archive.open = false; archive.querySelector('summary').focus(); }
  else if (nav.classList.contains('open')) { setMenu(false); menu.focus(); }
});
for (const modal of all('dialog')) {
  modal.querySelector('.close').onclick = () => modal.close();
  modal.onclick = e => {
    if (e.target !== modal) return;
    const b = modal.getBoundingClientRect();
    if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom) modal.close();
  };
}
// Each deployment has working links even with scripts disabled or a rate-limited GitHub API.
// Only look up newer assets when a visitor requests downloads.
let checked = false;
async function latest() {
  if (checked) return;
  checked = true;
  try {
    const repo = 'CoderBananna/strike-commander-flight-deck';
    const response = await fetch('https://api.github.com/repos/' + repo + '/releases/latest');
    if (!response.ok) return;
    const release = await response.json(), tag = release.tag_name;
    if (!/^v\d+\.\d+\.\d+$/.test(tag) || release.prerelease || release.draft) return;
    const links = all('[data-os]').map(a => {
      const name = 'Flight-Deck-' + tag.slice(1) + '-' + a.dataset.os + '.zip';
      if (!release.assets.some(file => file.name === name && file.state === 'uploaded')) throw Error();
      return [a, 'https://github.com/' + repo + '/releases/download/' + tag + '/' + name];
    });
    links.forEach(([a, href]) => a.href = href);
    const setup = $('[data-setup]');
    if (setup) {
      const name = 'Flight-Deck-' + tag.slice(1) + '-Windows-Setup.exe';
      setup.hidden = !release.assets.some(file => file.name === name && file.state === 'uploaded');
      if (!setup.hidden) setup.href = 'https://github.com/' + repo + '/releases/download/' + tag + '/' + name + '?download=1';
    }
    all('[data-version]').forEach(node => node.textContent = tag);
  } catch { /* Use the links built into this site. */ }
}
for (const link of all('[data-download]')) link.onclick = event => {
  if (!$('#get').showModal || event.ctrlKey || event.metaKey) return;
  event.preventDefault();
  $('#get').showModal();
  latest();
};

function openDownloads() {
  if (location.hash === '#download' && !$('#get').open) {
    $('#get').showModal();
    latest();
  }
}
$('#get').addEventListener('close', () => {
  if (location.hash === '#download') history.replaceState(null, '', location.pathname + location.search);
});
if ($('#get').showModal) {
  window.addEventListener('hashchange', openDownloads);
  openDownloads();
}
for (const code of all('#deck-command, .install-command')) {
  const panel = document.createElement('div'), copy = document.createElement('button');
  panel.className = 'command-panel';
  code.replaceWith(panel);
  copy.type = 'button';
  copy.textContent = 'Copy command';
  copy.setAttribute('aria-live','polite');
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(code.textContent);
      copy.textContent = 'Copied ✓';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      getSelection().removeAllRanges();
      getSelection().addRange(range);
      copy.textContent = 'Selected · press Ctrl+C';
    }
    setTimeout(() => copy.textContent = 'Copy command', 3800);
  };
  const review = document.createElement('a');
  review.href = 'https://github.com/CoderBananna/strike-commander-flight-deck/blob/main/site/install.sh';
  review.textContent = 'Review script ↗';
  panel.append(code, copy, review);
}

// Reuse the timings from the 2.1.0 capture for the current build's preview.
// No shell or ZIP is requested.
function setupKonsole(preview) {
  const button = preview.querySelector('button');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const samples = [0, 0.8, 1.8, 2.5, 3.5, 4.2, 5.2, 6, 7, 7.8, 8.8, 9.8, 10.5,
    11.5, 12.2, 13.2, 14, 15, 16, 16.8, 17.8, 18.5, 19.5, 20.2, 21.2, 22,
    23, 23.8, 24.8, 25.8, 26.5, 27.5, 28.2, 29.2, 30, 31, 31.8, 32.8, 33.8, 34];
  const start = 6, end = start + samples.length - 1;
  const lookup = preview.querySelector('.lookup');
  const original = Array.from(lookup.childNodes);
  const transfer = preview.querySelector('.transfer');
  const verified = preview.querySelector('.verified');
  const spin = preview.querySelector('.spin');
  const count = preview.querySelector('.count');
  const blocks = preview.querySelector('.blocks');
  let frame, timer, visible = false, paused = false;

  function draw() {
    const spinner = '|/-\\'[frame % 4];
    if (frame < start) lookup.textContent = spinner + '  Check GitHub for the latest release';
    else if (frame === start || frame === end) lookup.replaceChildren(...original);
    transfer.style.visibility = frame < start ? 'hidden' : 'visible';
    verified.style.visibility = frame < end ? 'hidden' : 'visible';
    const mib = samples[Math.max(0, frame - start)];
    const pct = Math.floor(100 * mib / 34);
    spin.textContent = frame === end ? '|' : spinner;
    count.textContent = String(pct).padStart(3) + '%  ' + mib.toFixed(1) + ' / 34.0 MiB';
    blocks.style.setProperty('--filled', pct + '%');
    button.textContent = frame === end ? 'Replay' : paused ? 'Resume' : 'Pause';
  }

  // Wait until the terminal is actually in view on a phone. Stop the timer
  // while the visitor is reading another tab or the download panel is closed.
  function sync() {
    clearTimeout(timer);
    draw();
    if (visible && !document.hidden && $('#get').open && !paused && frame < end) {
      timer = setTimeout(() => { frame++; sync(); }, 120);
    }
  }
  function reset() {
    paused = false;
    frame = reduced.matches ? end : 0;
    sync();
  }
  button.onclick = () => {
    if (frame === end) frame = 0;
    else paused = !paused;
    sync();
  };
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.intersectionRatio >= .5;
    sync();
  }, {threshold: .5});
  observer.observe(preview);
  document.addEventListener('visibilitychange', sync);
  $('#get').addEventListener('close', reset);
  reduced.addEventListener('change', reset);
  reset();
}
if ($('#konsole')) setupKonsole($('#konsole'));

if ($('#watch')) {
  const projects = $('#projects'), rebuild = $('.rebuild-link');
  if (projects && rebuild && typeof projects.showModal === 'function') {
    rebuild.onclick = e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      projects.showModal();
      projects.scrollTop = 0;
    };
    projects.onclose = () => rebuild.focus({preventScroll:true});
  }
  const movie = $('#movie'), video = $('#movie video');
  // A chapter link is also a normal URL for sharing or opening in a new tab.
  all('#watch, [data-cue]').forEach(link => {
    link.onclick = event => {
      if (!movie.showModal || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      movie.showModal();
      video.currentTime = Number(link.dataset.cue || 0);
      video.play().catch(() => {});
    };
  });
  movie.onclose = () => video.pause();
  const viewer = $('.viewer'), dialog = $('#enlarged');
  $('#zoom').onclick = () => { dialog.append(viewer); dialog.showModal(); };
  dialog.onclose = () => { $('#compare').append(viewer); $('#zoom').focus({preventScroll:true}); };
  const slider = $('.comparison input');
  function updateSlider() {
    $('.comparison').style.setProperty('--x', slider.value + '%');
    slider.setAttribute('aria-valuetext', slider.value + '% original, ' + (100 - slider.value) + '% enhanced');
  }
  slider.oninput = updateSlider;
  updateSlider();
  const captions = [$('#caption').textContent,
    'Look at the hangar roof and the edge of the runway. The renderer uses the game’s own building textures.',
    'Watch the aircraft silhouette in chase view. The game still controls its position and attitude.',
    'Look beyond the runway at the hills. The extra detail depends on the original map.'];
  function choices(selector, change) {
    const buttons = all(selector);
    buttons.forEach((b, i) => b.onclick = () => {
      buttons.forEach(el => el.setAttribute('aria-pressed', el === b));
      change(b, i);
    });
  }
  choices('.scenes button:not(#zoom)', (b, i) => {
    const name = b.textContent;
    for (const [id, mode] of [['#before','original'], ['#after','enhanced']]) {
      $(id).src = 'views/' + name.toLowerCase() + '-' + mode + '.png';
      $(id).alt = name + ' · ' + mode;
    }
    $('#caption').textContent = captions[i];
  });
  choices('[data-shot]', b => {
    $('.preview').href = $('.preview img').src = 'assets/' + b.dataset.shot + '.png';
    $('.preview img').alt = b.textContent + ' screen in Flight Deck';
  });
}

if ($('#cards')) {
  const frame = $('#cards');
  function sizeCard() {
    const content = frame.contentDocument;
    if (!content || !content.querySelector('main')) return;
    const resize = () => frame.style.height = Math.ceil(content.querySelector('main').getBoundingClientRect().height + 12) + 'px';
    resize();
    new ResizeObserver(resize).observe(content.querySelector('main'));
  }
  frame.addEventListener('load', sizeCard);
  if (frame.contentDocument?.readyState === 'complete') sizeCard();
}
for (const table of all('.prose table')) {
  if (table.closest('.scroll')) continue;
  const box = document.createElement('div');
  box.className = 'tbl';
  table.replaceWith(box);
  box.append(table);
}
if ($('#briefings')) {
  const data = JSON.parse($('#briefings').textContent);
  const campaign = mission => mission.page ? 'Strike Commander' : 'Tactical Operations';
  const filters = [$('#search'), $('#campaign'), $('#jet')];
  let matches = [], position = 0;
  function select(code, reveal) {
    position = Math.max(0, matches.findIndex(m => m.code === code));
    const current = matches[position];
    $('#brief').hidden = !current;
    if (!current) return;
    const fields = {region: campaign(current) + ' / ' + current.world, mission: current.code + ' · ' + current.title,
      summary: current.brief, type:current.jet, weapons:current.load, contacts:current.contact, cash:current.pay,
      guide:current.page ? 'Playtesters’ Guide · page ' + current.page + '. Open the guide in your game extras for the original map.' :
        'Tactical Operations · Expansion mission. No original Playtesters’ Guide map is available.'};
    for (const [id, value] of Object.entries(fields)) $('#' + id).textContent = value || 'Unlisted';
    $('#prev').disabled = position === 0;
    $('#next').disabled = position === matches.length - 1;
    const links = all('#flights a');
    links.forEach(a => a.removeAttribute('aria-current'));
    const selected = links[position];
    selected.setAttribute('aria-current','true');
    const list = $('#flights');
    const delta = selected.getBoundingClientRect().top - list.getBoundingClientRect().top;
    if (delta < 0 || delta + selected.offsetHeight > list.clientHeight)
      list.scrollTop += delta - list.clientHeight / 2;
    if (reveal && innerWidth < 781) $('#brief').scrollIntoView({block:'nearest'});
  }
  function filter() {
    const [query, game, jet] = filters.map(n => n.value.trim());
    matches = data.filter(m => (!game || campaign(m) === game) && (!jet || m.jet === jet) &&
      [m.code,m.title,m.world,m.brief,m.load,m.contact,m.jet].join(' ').toLowerCase().includes(query.toLowerCase()));
    $('#flights').replaceChildren(...matches.map(m => {
      const a = document.createElement('a'), label = document.createElement('span');
      label.textContent = m.code;
      a.href = '#' + m.code;
      a.append(label, m.title);
      a.onclick = event => {
        if (event.ctrlKey || event.metaKey) return;
        event.preventDefault();
        visit(m);
      };
      return a;
    }));
    $('#count').textContent = matches.length ? matches.length + ' of ' + data.length + ' flights' : 'No matches. Try another search.';
    select(location.hash.slice(1), false);
  }
  function visit(m) {
    history.pushState(null,'','#' + m.code);
    select(m.code, true);
  }
  function reset() {
    filters.forEach(field => field.value = '');
    filter();
  }
  $('#prev').onclick = () => visit(matches[position-1]);
  $('#next').onclick = () => visit(matches[position+1]);
  filters.forEach(n => n.oninput = filter);
  $('#clear').onclick = reset;
  window.addEventListener('hashchange', reset);
  filter();
}
if ($('.ledger #results')) {
  const filters = [$('#suite'), $('#difficulty'), $('#weapon')];
  const rows = all('#results tbody tr');
  function filterShots() {
    let count = 0;
    for (const row of rows) {
      row.hidden = !filters.every((f, i) => !f.value || f.value === row.cells[[0,1,3][i]].textContent);
      if (!row.hidden) count++;
    }
    $('#count').textContent = count ? count + ' of ' + rows.length + ' shots' : 'No shots with this combination';
    $('#results').scrollTop = 0;
  }
  filters.forEach(f => f.onchange = filterShots);
  $('#clear').onclick = () => { filters.forEach(f => f.value = ''); filterShots(); };
}

const standalone = $('.cinema video');
if (standalone) {
  const start = Number(new URLSearchParams(location.search).get('t'));
  if (Number.isFinite(start) && start > 0 && start < 91.2) {
    standalone.currentTime = start;
    standalone.preload = 'metadata';
  }
}
