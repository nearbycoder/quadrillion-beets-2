// Quadrillion Beets 2: the website. No libraries, no trackers; everything here is optional extra on top of the HTML.
document.documentElement.classList.add('js');
const $ = id => document.getElementById(id), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const light = navigator.connection?.saveData === true;
const rnd = (a, b) => a + Math.random() * (b - a);

// ---- the bar goes solid once you scroll, and folds into a menu on small screens --------------------------------------
const bar = document.querySelector('.bar'), menu = $('menu'), links = $('links');
const solid = () => bar.classList.toggle('solid', scrollY > 40 || links.classList.contains('open'));
addEventListener('scroll', solid, { passive: true });
solid();
const shut = () => { links.classList.remove('open'); menu.setAttribute('aria-expanded', 'false'); solid(); };
menu.onclick = () => {
  const open = links.classList.toggle('open');
  menu.setAttribute('aria-expanded', open);
  solid();
  if (open) links.querySelector('a').focus();
};
links.addEventListener('click', e => { if (e.target.closest('a')) shut(); });
addEventListener('keydown', e => { if (e.key === 'Escape' && links.classList.contains('open')) { shut(); menu.focus(); } });

// ---- the hero loop plays unless motion is turned down or data is being saved -----------------------------------------
const sky = $('sky');
if (!still && !light) {
  $$('source', sky).forEach(s => (s.src = s.dataset.src));
  sky.load();
  sky.play().catch(() => {});
}

// ---- the beets along the ground can be pulled up. They grow back. ----------------------------------------------------
const row = $('row'), ALL = 256088;
let left = ALL;
try { left = Math.min(ALL, +localStorage.beets2Left || ALL); } catch {}
const show = () => ($('left').textContent = left.toLocaleString('en-US'));
show();
const bolt = 'M48 0 22 70h22L30 160l40-96H46L62 0z';
function pull(b) {
  if (b.classList.contains('out')) return;
  b.classList.remove('in');
  b.style.setProperty('--fly', rnd(-260, 260) + '%');
  b.style.setProperty('--spin', rnd(-500, 500) + 'deg');
  b.classList.add('out');
  if (!still) {
    const z = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    z.setAttribute('viewBox', '0 0 90 160');
    z.setAttribute('class', 'zap');
    z.style.left = b.style.left;
    z.innerHTML = `<path d="${bolt}"/>`;
    row.append(z);
    setTimeout(() => z.remove(), 500);
  }
  left = Math.max(0, left - 1);
  show();
  const n = ALL - left;
  $('say').textContent = n < 10 ? 'beets to go.' : n < 25 ? 'beets to go. The game has a Tornado Jar.' : n < 60 ? 'beets to go. The game has a tractor.' : 'beets to go. The game has robots. Honestly.';
  try { localStorage.beets2Left = left; } catch {}
  setTimeout(() => { b.classList.remove('out'); b.classList.add('in'); }, rnd(3500, 7000));
}
function plant() {
  const gap = Math.min(150, Math.max(64, innerWidth * .09)), n = Math.ceil(innerWidth / gap) + 1;
  row.replaceChildren(...Array.from({ length: n }, (_, i) => {
    const b = document.createElement('div');
    b.className = 'beet';
    b.style.cssText = `left:${((i + rnd(-.1, .1)) * gap).toFixed(1)}px;--tilt:${rnd(-6, 6).toFixed(1)}deg;scale:${rnd(.86, 1.06).toFixed(2)}`;
    b.innerHTML = `<img src="img/beet${1 + i % 3}.webp" alt="" draggable="false">`;
    b.onclick = () => pull(b);
    return b;
  }));
}
plant();
let wide = innerWidth;
addEventListener('resize', () => { if (innerWidth !== wide) { wide = innerWidth; plant(); } });

// ---- clips load and play only while they are on screen ---------------------------------------------------------------
const clips = $$('video[data-src]');
const nearby = new IntersectionObserver(l => l.forEach(({ target: v, isIntersecting: on }) => {
  if (on) { v.poster = v.dataset.poster; nearby.unobserve(v); }
}), { rootMargin: '1200px 0px' });
clips.forEach(v => nearby.observe(v));
if (still) clips.forEach(v => { v.controls = true; v.preload = 'none'; v.src = v.dataset.src; });
else {
  const seen = new IntersectionObserver(l => l.forEach(({ target: v, isIntersecting: on }) => {
    if (on && !v.getAttribute('src')) v.src = v.dataset.src;
    if (on) v.play().catch(() => {}); else v.pause();
  }), { rootMargin: '160px 0px' });
  clips.forEach(v => seen.observe(v));
}

// ---- the map: pick a place and its picture and notes come up ---------------------------------------------------------
const pins = $$('.pin'), lands = $$('.land');
function pick(area, focus) {
  pins.forEach(p => p.setAttribute('aria-pressed', p.dataset.area === area));
  lands.forEach(l => l.classList.toggle('on', l.dataset.area === area));
  if (focus && innerWidth <= 860) $('land-' + area).scrollIntoView({ behavior: still ? 'auto' : 'smooth', block: 'nearest' });
}
pins.forEach((p, i) => {
  p.onclick = () => pick(p.dataset.area, true);
  p.onkeydown = e => {
    const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!d) return;
    e.preventDefault();
    const q = pins[(i + d + pins.length) % pins.length];
    q.focus();
    pick(q.dataset.area);
  };
});
pick('town');

// ---- voices: one line at a time ------------------------------------------------------------------------------------
let voice, speaking;
$$('.say').forEach(b => b.onclick = () => {
  const again = speaking === b;
  if (voice) { voice.pause(); speaking.setAttribute('aria-pressed', 'false'); voice = speaking = null; }
  if (again) return;
  voice = new Audio(`media/voice/${b.dataset.voice}.mp3`);
  speaking = b;
  b.setAttribute('aria-pressed', 'true');
  voice.onended = voice.onerror = () => { b.setAttribute('aria-pressed', 'false'); if (speaking === b) voice = speaking = null; };
  voice.play().catch(() => voice?.onended());
});

// ---- tools: all, new or returning -----------------------------------------------------------------------------------
const chips = $$('.filter button'), tools = $$('#arsenal li');
chips.forEach(c => c.onclick = () => {
  chips.forEach(o => o.setAttribute('aria-pressed', o === c));
  tools.forEach(t => (t.hidden = c.dataset.show !== 'all' && t.dataset.kind !== c.dataset.show));
});

// ---- the game, in the page ------------------------------------------------------------------------------------------
$('start').onclick = () => {
  // phones, tablets and consoles need the whole screen
  if (matchMedia('(pointer: coarse)').matches || /Xbox/.test(navigator.userAgent)) return location.assign('play/');
  const f = Object.assign(document.createElement('iframe'), { src: 'play/', title: 'Quadrillion Beets 2', allow: 'fullscreen; gamepad; autoplay' });
  $('screen').replaceChildren(f);
  if (f.requestFullscreen) {
    const b = Object.assign(document.createElement('button'), { className: 'btn quiet full', textContent: 'Full screen' });
    b.onclick = () => { f.requestFullscreen(); f.focus(); };
    $('screen').after(b);
  }
  sky.pause();
  $('screen').scrollIntoView({ block: 'center' });
  f.onload = () => f.focus();
};

// ---- point at the right download -------------------------------------------------------------------------------------
const u = navigator.userAgent, touchMac = /Macintosh/.test(u) && navigator.maxTouchPoints > 1;
const os = /Android/i.test(u) ? 'android' : /iPhone|iPad|iPod/.test(u) || touchMac ? 'ios' : /Windows/.test(u) ? 'windows' : /Macintosh/.test(u) ? 'mac' : /Linux/.test(u) ? 'linux' : '';
const mine = document.querySelector(`[data-os="${os}"]`);
if (mine) {
  mine.classList.add('mine');
  if (os === 'android') {
    $('get').href = '#droiddeck';
    $('get').querySelector('span').textContent = 'Install on DroidDeck';
  } else {
    const a = mine.querySelector('a');
    if (a) { $('get').href = a.href; $('get').querySelector('span').textContent = a.textContent; }
  }
}

// ---- one-tap copy for DroidDeck's Add -> GitHub flow -----------------------------------------------------------------
$$('[data-copy]').forEach(btn => {
  const label = btn.textContent;
  btn.addEventListener('click', () => {
    const text = btn.dataset.copy;
    const done = () => {
      btn.textContent = 'Copied ' + text;
      btn.classList.add('copied');
      clearTimeout(btn._t);
      btn._t = setTimeout(() => { btn.textContent = label; btn.classList.remove('copied'); }, 2400);
    };
    const fallback = () => {
      const ta = Object.assign(document.createElement('textarea'), { value: text, style: 'position:fixed;opacity:0' });
      document.body.append(ta); ta.select(); try { document.execCommand('copy'); } catch {} ta.remove(); done();
    };
    if (navigator.clipboard?.writeText) navigator.clipboard.writeText(text).then(done, fallback);
    else fallback();
  });
});
