// Enhance the printed story in place. The scans, citations and all reviews work without JS.
(() => {
  'use strict';
  const one = s => document.querySelector(s);
  const many = s => Array.from(document.querySelectorAll(s));
  const buttons = (items, current) => {
    for (const item of items) item.setAttribute('aria-pressed', String(item === current));
  };

  const rail = one('.reel .wrap');
  const anchors = [...rail.querySelectorAll('a')];
  const chapters = anchors.map(a => one(a.hash));
  let current, queued;
  function markChapter() {
    queued = false;
    const threshold = rail.getBoundingClientRect().bottom + Math.min(innerHeight * .2, 180);
    const index = chapters.filter(c => c.getBoundingClientRect().top <= threshold).length - 1;
    if (index === current) return;
    current = index;
    anchors.forEach(a => a.removeAttribute('aria-current'));
    const link = anchors[index];
    if (!link) return;
    link.setAttribute('aria-current', 'location');
    if (!rail.contains(document.activeElement)) {
      rail.scrollLeft = link.offsetLeft + (link.offsetWidth - rail.clientWidth) / 2;
    }
  }
  function schedule() {
    if (!queued) requestAnimationFrame(markChapter);
    queued = true;
  }
  addEventListener('scroll', schedule, {passive: true});
  addEventListener('resize', schedule);
  markChapter();
  new ResizeObserver(schedule).observe(one('.sc-story'));

  const reviews = many('.review');
  const selectors = many('[data-switcher] button');
  selectors.forEach((btn, i) => {
    btn.onclick = () => {
      buttons(selectors, btn);
      reviews.forEach((review, j) => { review.hidden = i !== j; });
    };
  });
  selectors[0].parentElement.hidden = false;
  selectors[0].click();

  const reader = one('#reader');
  const scans = many('.scan');
  const pane = reader.querySelector('.loupe');
  const zoom = reader.querySelector('[data-zoom]');
  const title = reader.querySelector('.reader-head span');
  const original = reader.querySelector('.reader-foot a');
  let number;
  function setZoom(state) {
    pane.classList.toggle('enlarged', state);
    zoom.setAttribute('aria-pressed', String(state));
    zoom.textContent = state ? 'Fit page' : 'Zoom in';
    pane.scrollTo(0, 0);
  }
  function showScan(i) {
    number = (i + scans.length) % scans.length;
    const link = scans[number];
    const caption = link.parentNode.querySelector('figcaption a');
    const img = link.querySelector('img').cloneNode();
    img.loading = 'eager';
    pane.replaceChildren(img);
    title.textContent = (number + 1) + ' / ' + scans.length;
    reader.querySelector('.reader-foot p').textContent = caption.textContent;
    original.href = caption.href;
    if (!reader.open) reader.showModal();
    setZoom(false);
  }
  if (reader.showModal) {
    scans.forEach((link, i) => {
      link.setAttribute('aria-haspopup', 'dialog');
      link.onclick = e => {
        if (e.ctrlKey || e.shiftKey || e.metaKey || e.altKey) return;
        e.preventDefault();
        showScan(i);
      };
    });
    one('.view-all').hidden = false;
    one('.view-all').onclick = () => showScan(0);
    reader.querySelector('[data-prev]').onclick = () => showScan(number - 1);
    reader.querySelector('[data-next]').onclick = () => showScan(number + 1);
    zoom.onclick = () => setZoom(!pane.classList.contains('enlarged'));
    pane.onclick = e => {
      if (e.target.tagName !== 'IMG') return;
      const box = e.target.getBoundingClientRect();
      const x = (e.clientX - box.left) / box.width;
      const y = (e.clientY - box.top) / box.height;
      zoom.click();
      if (pane.classList.contains('enlarged')) {
        pane.scrollTo(x * e.target.width - pane.clientWidth / 2, y * e.target.height - pane.clientHeight / 2);
      }
    };
    reader.addEventListener('keydown', e => {
      if (pane.classList.contains('enlarged') && e.target === pane) return;
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault();
        showScan(number + (e.key === 'ArrowRight' ? 1 : -1));
      }
    });
  }

  const {flights, keys} = JSON.parse(one('#recordings').textContent);
  const pilots = many('[data-pilot]');
  const attack = one('.order input');
  const slider = one('.scrubber input');
  let pilot = 'NETWORK', samples;
  function chooseFlight() {
    samples = flights[pilot + (attack.checked ? '-attack' : '-free')];
    slider.max = samples.length - 1;
    slider.value = slider.max;
    one('#outcome').textContent = pilot === 'NETWORK'
      ? (attack.checked ? 'The emulator reached frame 3,600. The game clock was still at zero.'
                        : 'The mission ran. Every sample shows an empty pilot slot.')
      : (attack.checked ? 'The MiG had somebody to take the order. The clock ran.'
                        : 'The computer pilot stayed on board and the mission ran.');
    readSample();
  }
  function readSample() {
    const i = slider.valueAsNumber;
    const first = samples[0], sample = samples[i];
    const point = s => [220 + (s.x - first.x) / 20, 250 - (s.y - first.y) / 20];
    const track = samples.slice(0, i + 1).map(point);
    const [cx, cy] = point(sample);
    one('#track').setAttribute('points', track.join(' '));
    one('#points').replaceChildren(...track.map(([x, y]) => {
      const dot = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
      dot.setAttribute('cx', x);
      dot.setAttribute('cy', y);
      dot.setAttribute('r', 3);
      return dot;
    }));
    one('#now').setAttribute('cx', cx);
    one('#now').setAttribute('cy', cy);
    one('.scrubber output').textContent = (i + 1) + ' of ' + samples.length;
    slider.setAttribute('aria-valuetext', one('.scrubber output').textContent);
    one('#frame').textContent = sample['emulator frame'];
    one('#ticks').textContent = sample['mission clock'];
    one('#slot').textContent = (sample.pilot ? 'Filled' : 'Empty') + ' · ' + sample['role at +34'];
    const metres = Math.hypot(sample.x - first.x, sample.y - first.y, sample.z - first.z);
    one('#distance').textContent = Math.round(metres).toLocaleString('en-AU') + ' m';
  }
  pilots.forEach(btn => {
    btn.onclick = () => {
      buttons(pilots, btn);
      pilot = btn.dataset.pilot;
      chooseFlight();
    };
  });
  attack.onchange = chooseFlight;
  slider.oninput = readSample;
  chooseFlight();
  one('#sc-flights').hidden = false;

  const arrows = many('[data-key]');
  const gauges = many('.gauges b');
  arrows.forEach(btn => {
    btn.onclick = () => {
      buttons(arrows, btn);
      const both = keys['PLAYER-' + btn.dataset.key];
      const control = keys['MIG-21R-' + btn.dataset.key];
      [both['F-16DES'], both.MIG21, control.MIG21].forEach((n, i) => {
        gauges[i].textContent = (n > 0 ? '+' : '') + n;
        gauges[i].style.setProperty('--tilt', n / 256 * 50 + '%');
      });
    };
  });
  arrows[0].click();
  one('.bank-test').hidden = false;

  const form = one('.catalogue');
  const search = form.querySelector('input');
  const group = one('#collection');
  const kind = one('#evidence');
  const more = one('#more-records');
  const normalise = text => text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const entries = many('#register li').map(row => ({
    row, text: normalise([...row.children].map(el => el.textContent).join(' ')),
    type: ['Lead','Listing','Contents','Index'].includes(row.dataset.kind) ? 'find' : 'read'
  }));
  const batch = 12;
  let limit;
  function filter(reset = true) {
    if (reset) limit = batch;
    const words = normalise(search.value.trim()).split(/\s+/);
    let count = 0;
    for (const {row, type, text} of entries) {
      const match = (!group.value || row.dataset.group === group.value) &&
        (!kind.value || type === kind.value) && words.every(word => text.includes(word));
      if (match) count++;
      row.hidden = !match || count > limit;
    }
    one('#matches').textContent = count ? 'Showing ' + Math.min(limit, count) + ' of ' + count
      : 'No matches. Try a surname, a different year or reset the filters.';
    more.hidden = count <= limit;
    if (!reset) {
      const first = many('#register li:not([hidden])')[limit - batch];
      first?.querySelector('a').focus();
    }
  }
  form.hidden = false;
  form.oninput = () => filter();
  form.querySelector('button').onclick = () => {
    search.value = group.value = kind.value = '';
    filter();
    search.focus();
  };
  more.onclick = () => { limit += batch; filter(false); };
  filter();
})();
