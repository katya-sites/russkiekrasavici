const motionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');
const snow = document.querySelector('.snow');
const depthImages = [...document.querySelectorAll('[data-depth]')];
const html = document.documentElement;
let frame = 0;

function updateMotion() {
  frame = 0;
  if (motionPreference.matches) return;
  const height = document.documentElement.clientHeight;
  // календарь: линия и этапы
  for (const list of document.querySelectorAll('.cal-panel:not([hidden]) .cal-events')) {
    const box = list.getBoundingClientRect();
    if (box.bottom < 0 || box.top > height) continue;
    const mark = height * 0.62;
    const span = Math.max(1, box.height - 60);
    list.style.setProperty('--p', Math.max(0, Math.min(1, (mark - box.top - 30) / span)).toFixed(4));
    for (const item of list.children) {
      const r = item.getBoundingClientRect();
      item.classList.toggle('reached', r.top + r.height / 2 < mark);
    }
  }
  // мягкий эффект глубины: фото чуть отстаёт от прокрутки
  for (const image of depthImages) {
    const { top, height: h } = image.getBoundingClientRect();
    if (top > height || top + h < 0) continue;
    const progress = (top + h / 2 - height / 2) / (height / 2 + h / 2);
    image.style.setProperty('--depth', `${(progress * 22).toFixed(1)}px`);
  }
}

function scheduleMotion() {
  if (!frame) frame = requestAnimationFrame(updateMotion);
}

function setSnow() {
  snow.replaceChildren();
  if (motionPreference.matches) return;
  const flakes = document.createDocumentFragment();
  for (let index = 0; index < 19; index += 1) {
    const flake = document.createElement('i');
    flake.className = 'flake';
    flake.style.setProperty('--left', `${(index * 37 + 13) % 100}%`);
    flake.style.setProperty('--size', `${2 + (index % 5) * 0.7}px`);
    flake.style.setProperty('--duration', `${12 + index % 8}s`);
    flake.style.setProperty('--delay', `-${index * 1.13}s`);
    flake.style.setProperty('--drift', `${(index % 7 - 3) * 13}px`);
    flake.style.setProperty('--opacity', `${0.22 + (index % 4) * 0.11}`);
    flakes.append(flake);
  }
  snow.append(flakes);
}


/* ---------- Типографика: неразрывные пробелы после коротких слов ---------- */
const SHORT = 'как|или|для|что|так|там|в|во|на|и|а|но|с|со|к|ко|у|о|об|от|по|за|из|не|ни|до|то|же|ли|бы|без|над|под|при|про';
const shortWords = new RegExp(`(?<![\\p{L}])(${SHORT})\\s+`, 'giu');
const nb = text => String(text)
  .replace(shortWords, '$1 ')
  .replace(/(\d)\s+(?=(?:января|февраля|марта|апреля|декабря|МСК|₽))/g, '$1 ')
  .replace(/(\d)\s(000)/g, '$1 $2');
const make = (tag, className, text) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== '') {
    // **выделение** → <strong>
    String(text).split('**').forEach((part, index) => {
      if (!part) return;
      if (index % 2) { const strong = document.createElement('strong'); strong.textContent = nb(part); node.append(strong); }
      else node.append(nb(part));
    });
  }
  return node;
};
const paragraphs = list => (Array.isArray(list) ? list : String(list || '').split(/\n+/)).filter(Boolean);

/* ---------- Появление блоков по очереди ---------- */
let revealObserver = null;
if ('IntersectionObserver' in window && !motionPreference.matches) {
  revealObserver = new IntersectionObserver(entries => {
    const batch = entries.filter(entry => entry.isIntersecting)
      .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top || a.boundingClientRect.left - b.boundingClientRect.left);
    batch.forEach((entry, index) => {
      entry.target.style.setProperty('--d', `${Math.min(index, 5) * 0.13}s`);
      entry.target.classList.add('in');
      revealObserver.unobserve(entry.target);
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
}
function watch(elements) {
  if (!revealObserver) return;
  html.classList.add('reveal-ready');
  for (const element of elements) {
    if (element.hasAttribute('data-r')) continue;
    element.setAttribute('data-r', '');
    revealObserver.observe(element);
  }
}
const revealTargets = () => [...document.querySelectorAll('[data-motion]')]
  .flatMap(element => (element.matches('.facets, .wants, .toolkit, .gifts') ? [...element.children] : [element]));

/* ---------- Содержимое: настройки, календарь, бесплатные встречи ---------- */
const club = window.CLUB;
function applySettings() {
  const s = club.settings;
  document.querySelectorAll('[data-bind]').forEach(node => { node.textContent = nb(s[node.dataset.bind] ?? node.textContent); });
  document.querySelectorAll('[data-link="pay"]').forEach(node => { node.href = s.payUrl; });
  document.querySelectorAll('[data-link="free"]').forEach(node => { node.href = s.freeUrl; });
}

function renderCalendar(reset = false) {
  const root = document.getElementById('cal');
  if (!root) return;
  const current = (!reset && root.querySelector('[aria-selected="true"]')?.dataset.key) || club.settings.activeMonth;
  root.replaceChildren();
  const tabs = make('div', 'cal-tabs');
  tabs.setAttribute('role', 'tablist');
  tabs.setAttribute('aria-label', 'Месяцы');
  const panels = make('div', 'cal-panels');
  const select = key => {
    tabs.querySelectorAll('.cal-tab').forEach(tab => {
      const on = tab.dataset.key === key;
      tab.setAttribute('aria-selected', String(on));
      tab.tabIndex = on ? 0 : -1;
    });
    panels.querySelectorAll('.cal-panel').forEach(panel => { panel.hidden = panel.dataset.key !== key; });
    scheduleMotion();
  };
  const firstKey = club.months.some(m => m.key === current) ? current : club.months[0]?.key;
  club.months.forEach(month => {
    const tab = make('button', 'cal-tab', month.label);
    tab.type = 'button';
    tab.id = `tab-${month.key}`;
    tab.dataset.key = month.key;
    tab.setAttribute('role', 'tab');
    tab.setAttribute('aria-controls', `panel-${month.key}`);
    tab.addEventListener('click', () => { root.dataset.picked = '1'; select(month.key); });
    tab.addEventListener('keydown', event => {
      const all = [...tabs.children];
      const index = all.indexOf(tab);
      const next = event.key === 'ArrowRight' ? all[(index + 1) % all.length] : event.key === 'ArrowLeft' ? all[(index - 1 + all.length) % all.length] : null;
      if (next) { event.preventDefault(); next.focus(); select(next.dataset.key); }
    });
    tabs.append(tab);

    const panel = make('div', 'cal-panel');
    panel.id = `panel-${month.key}`;
    panel.dataset.key = month.key;
    panel.setAttribute('role', 'tabpanel');
    panel.setAttribute('aria-labelledby', tab.id);
    const head = make('div', 'cal-head');
    head.append(make('p', 'eyebrow', `${month.label} | ${month.quality}`), make('h3', 'display cal-title', month.title));
    paragraphs(month.intro).forEach(text => head.append(make('p', '', text)));
    const list = make('ol', 'cal-events');
    month.events.forEach(event => {
      const item = make('li', 'ev');
      const date = event.day ? make('time', 'ev-date') : make('span', 'ev-date ev-date-empty');
      if (event.day) { date.append(make('b', '', event.day), make('span', '', event.mon)); }
      else { date.textContent = '✦'; date.setAttribute('aria-hidden', 'true'); }
      const body = make('div', 'ev-body');
      body.append(make('p', 'ev-fmt', [event.day ? `${event.day} ${event.mon}` : '', event.place, event.fmt].filter(Boolean).join(' | ')),
                  make('h4', 'ev-title', event.title));
      paragraphs(event.text).forEach(text => body.append(make('p', '', text)));
      item.append(date, body);
      list.append(item);
    });
    panel.append(head, list);
    if (month.button) {
      const join = make('div', 'join');
      const cta = make('a', 'cta', month.button);
      cta.href = club.settings.payUrl;
      cta.dataset.link = 'pay';
      join.append(cta);
      panel.append(join);
    }
    panels.append(panel);
  });
  root.append(tabs, panels);
  select(firstKey);
  watch([...root.querySelectorAll('.cal-head, .ev, .cal-panel > .join')]);
  scheduleMotion();
}

function renderGifts() {
  const root = document.getElementById('gifts');
  if (!root) return;
  root.replaceChildren();
  club.free.forEach(gift => {
    const item = make('li', 'gift');
    const left = make('div', 'gift-head');
    if (gift.when) {
      item.classList.add('gift-dated');
      const [date, time] = gift.when.split('|').map(part => part.trim());
      const match = date.match(/^(\d+)\s+(.+)$/);
      const when = make('p', 'gift-when');
      if (match) when.append(make('b', '', match[1]), make('span', 'gift-month', match[2]));
      else when.append(make('b', '', date));
      if (time) when.append(make('span', 'gift-time', time));
      left.append(when);
    }
    left.append(make('h3', '', gift.title));
    const right = make('div', 'gift-body');
    if (gift.sub) right.append(make('p', 'gift-sub', gift.sub));
    paragraphs(gift.text).forEach(text => right.append(make('p', '', text)));
    item.append(left, right);
    root.append(item);
  });
  watch([...root.children]);
}

/* ---------- Google-таблица (по желанию): если указаны ссылки на опубликованные CSV ---------- */
function parseCsv(text) {
  const rows = [];
  let row = [], cell = '', quoted = false;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"' && text[i + 1] === '"') { cell += '"'; i += 1; }
      else if (ch === '"') quoted = false;
      else cell += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ',') { row.push(cell); cell = ''; }
    else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && text[i + 1] === '\n') i += 1;
      row.push(cell); rows.push(row); row = []; cell = '';
    } else cell += ch;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  return rows.slice(1).filter(r => r.some(c => c.trim()));
}
const fetchRows = async url => (url ? parseCsv(await (await fetch(url, { cache: 'no-store' })).text()) : null);
const monthKey = value => String(value || '').trim().toLowerCase();
/* Если текст в таблице совпадает с текстом по умолчанию без учёта **выделений**, остаётся версия с выделениями. */
const plain = list => (Array.isArray(list) ? list : [list]).join(' ').replace(/\*\*/g, '').replace(/\s+/g, ' ').trim();
const keepMarks = (fromSheet, fallback) => (fallback && plain(fromSheet) === plain(fallback) ? fallback : fromSheet);

async function loadSheet() {
  const urls = club.sheet || {};
  if (!Object.values(urls).some(Boolean)) return;
  try {
    const [settingsRows, monthRows, calendarRows, freeRows] = await Promise.all(['settings', 'months', 'calendar', 'free'].map(name => fetchRows(urls[name])));
    if (settingsRows) {
      const map = { 'ссылка на оплату': 'payUrl', 'ссылка на бесплатное участие': 'freeUrl', 'стоимость': 'price', 'дата старта': 'startDate', 'месяц по умолчанию': 'activeMonth' };
      settingsRows.forEach(([key, value]) => { const name = map[monthKey(key)]; if (name && value && value.trim()) club.settings[name] = name === 'activeMonth' ? monthKey(value) : value.trim(); });
    }
    if (monthRows) {
      monthRows.forEach(([month, quality, title, intro, button]) => {
        const found = club.months.find(m => m.key === monthKey(month));
        if (found) Object.assign(found, { quality: quality || found.quality, title: title || found.title, intro: keepMarks(paragraphs(intro), found.intro), button: (button || '').trim() });
      });
    }
    if (calendarRows) {
      const grouped = {};
      calendarRows.forEach(([month, date, format, place, title, text]) => {
        const key = monthKey(month);
        const match = String(date || '').trim().match(/^(\d+)\s+(.+)$/);
        (grouped[key] ||= []).push({ day: match ? match[1] : '', mon: match ? match[2] : '', fmt: (format || '').trim(), place: (place || '').trim(), title: (title || '').trim(), text: paragraphs(text) });
      });
      club.months.forEach(m => {
        if (!grouped[m.key]) return;
        grouped[m.key].forEach(e => { const old = m.events.find(o => plain(o.title) === plain(e.title)); if (old) e.text = keepMarks(e.text, old.text); });
        m.events = grouped[m.key];
      });
    }
    if (freeRows) {
      const oldFree = club.free;
      club.free = freeRows.map(([title, when, sub, text]) => { const old = oldFree.find(o => plain(o.title) === plain(title)); return { title: (title || '').trim(), when: (when || '').trim(), sub: (sub || '').trim(), text: keepMarks(paragraphs(text), old && old.text) }; });
    }
    applySettings(); renderCalendar(!document.getElementById('cal')?.dataset.picked); renderGifts();
  } catch (error) {
    console.warn('Таблица недоступна, используются значения по умолчанию', error);
  }
}

applySettings();
renderCalendar();
renderGifts();
watch(revealTargets());
if ('IntersectionObserver' in window) {
  window.addEventListener('scroll', scheduleMotion, { passive: true });
  window.addEventListener('resize', scheduleMotion);
}
loadSheet();

/* Плавная прокрутка колесом мыши (тач и клавиатура остаются родными) */
if (!motionPreference.matches && window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
  let target = window.scrollY;
  let current = target;
  let running = false;
  const maxScroll = () => document.documentElement.scrollHeight - window.innerHeight;
  const tick = () => {
    current += (target - current) * 0.12;
    if (Math.abs(target - current) < 0.4) { current = target; running = false; }
    window.scrollTo({ top: current, behavior: 'instant' });
    if (running) requestAnimationFrame(tick);
  };
  window.addEventListener('wheel', event => {
    if (event.ctrlKey || event.defaultPrevented || event.deltaX && Math.abs(event.deltaX) > Math.abs(event.deltaY)) return;
    event.preventDefault();
    if (!running) { target = current = window.scrollY; }
    const unit = event.deltaMode === 1 ? 32 : event.deltaMode === 2 ? window.innerHeight : 1;
    target = Math.max(0, Math.min(maxScroll(), target + event.deltaY * unit));
    if (!running) { running = true; requestAnimationFrame(tick); }
  }, { passive: false });
  window.addEventListener('scroll', () => { if (!running) { target = current = window.scrollY; } }, { passive: true });
}
motionPreference.addEventListener('change', () => {
  if (motionPreference.matches) depthImages.forEach(image => image.style.removeProperty('--depth'));
  setSnow();
  scheduleMotion();
});
setSnow();
