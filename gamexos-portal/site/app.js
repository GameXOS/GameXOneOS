'use strict';

const ROOT = 'https://github.com/GameXOS/OneiOS';
const COLORS = ['#a6f7c2', '#8ed7f3', '#d4b4f5', '#ffc98b', '#a1b6fb', '#f6b0c7', '#91dfce'];
const state = { cards: [], devices: [], catalogReady: false };
const $ = (id) => document.getElementById(id);

function el(tag, cls, content) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (content !== undefined && content !== null) node.textContent = String(content);
  return node;
}
function place(target, nodes, emptyMessage) {
  target.replaceChildren(...(nodes.length ? nodes : [el('p', 'empty-state', emptyMessage)]));
}
function failed(target, text) {
  target.replaceChildren(el('p', 'empty-state data-error', text));
}
function str(value, fallback = '') {
  if (value === undefined || value === null || value === '') return fallback;
  return String(value);
}
function shortDate(value, fallback = 'Date unavailable') {
  if (!value) return fallback;
  const date = new Date(value);
  if (Number.isNaN(date.valueOf())) return fallback;
  return new Intl.DateTimeFormat('en', { year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC' }).format(date);
}
function dateTime(value) {
  if (!value) return 'Not recorded';
  const date = new Date(value);
  if (Number.isNaN(date.valueOf())) return 'Not recorded';
  return new Intl.DateTimeFormat('en', { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', timeZone: 'UTC', timeZoneName: 'short' }).format(date);
}
function fileSize(size) {
  const bytes = Number(size);
  if (!Number.isFinite(bytes) || bytes < 0) return 'Size unavailable';
  if (bytes < 1024) return bytes.toLocaleString('en') + ' B';
  if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KiB';
  if (bytes < 1073741824) return (bytes / 1048576).toFixed(1) + ' MiB';
  return (bytes / 1073741824).toFixed(2) + ' GiB';
}
function safeRepoLink(url, fallback = null) {
  try {
    const u = new URL(url);
    if (u.origin !== 'https://github.com' || !/^\/GameXOS\/OneiOS(?:\/|$)/i.test(u.pathname)) return fallback;
    if (u.username || u.password) return fallback;
    return u.href;
  } catch { return fallback; }
}
function safeAsset(asset) {
  const url = safeRepoLink(asset && asset.url);
  if (!url || !/^\/GameXOS\/OneiOS\/releases\/download\//i.test(new URL(url).pathname)) return null;
  return url;
}
function externalLink(text, url, cls = 'text-link') {
  const a = el('a', cls, text);
  a.href = url;
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  return a;
}
function tag(label) {
  const value = str(label, 'Unknown');
  const status = value.toLowerCase().replace(/_/g, '-').trim();
  let kind = 'unknown';
  if (['pass', 'passed', 'success'].includes(status)) kind = 'pass';
  else if (['fail', 'failed', 'failure', 'error'].includes(status)) kind = 'fail';
  else if (status.includes('experimental') || status.includes('preview') || status.includes('pre-release')) kind = 'experimental';
  else if (status.includes('pending') || status.includes('not tested') || status.includes('not-tested') || status.includes('unverified') || status.includes('skipped')) kind = 'not-tested';
  let display = value.replace(/[-_]/g, ' ');
  if (display === display.toLowerCase()) display = display.charAt(0).toUpperCase() + display.slice(1);
  return el('span', 'status-tag ' + kind, display);
}
async function json(path) {
  const response = await fetch(path, { cache: 'no-cache', credentials: 'same-origin' });
  if (!response.ok) throw new Error('Unable to read ' + path);
  return response.json();
}

function renderCards() {
  if (!state.catalogReady) return;
  const query = $('card-search').value.trim().toLowerCase();
  const visible = state.cards.filter(card => [card.name, card.base, card.summary].join(' ').toLowerCase().includes(query));
  $('card-count').textContent = visible.length + ' of ' + state.cards.length + ' systems';
  place($('cards'), visible.map((card, idx) => {
    const name = str(card.name, 'System');
    const article = el('article', 'system-card');
    const accent = typeof card.accent === 'string' && /^#[0-9a-f]{6}$/i.test(card.accent) ? card.accent : COLORS[idx % COLORS.length];
    article.style.setProperty('--card-accent', accent);
    const art = el('div', 'system-art');
    art.setAttribute('aria-hidden', 'true');
    art.append(el('span', 'system-art-label', 'Guest option'), el('span', 'system-glyph', name.slice(0, 1).toUpperCase()));
    const copy = el('div', 'system-copy');
    copy.append(el('h3', '', name), el('p', 'system-base', str(card.base, 'Base not recorded')), el('p', '', str(card.summary, 'See the project documentation for details.')));
    article.append(art, copy);
    return article;
  }), 'No system matches that search.');
}
function renderDevices() {
  if (!state.catalogReady) return;
  const query = $('device-search').value.trim().toLowerCase();
  const visible = state.devices.filter(device => [device.name, device.model, device.status, device.notes].join(' ').toLowerCase().includes(query));
  place($('devices'), visible.map(device => {
    const row = el('article', 'device-row');
    const title = el('div');
    title.append(el('div', 'device-title', str(device.name, 'Device')), el('code', 'device-model', str(device.model, 'Model not recorded')));
    row.append(title, tag(device.status), el('p', 'device-notes', str(device.notes, 'No additional notes.')));
    return row;
  }), 'No device profile matches that search.');
}
function renderCatalog(data) {
  if (!data || !Array.isArray(data.cards) || !Array.isArray(data.devices) || !Array.isArray(data.devlog) || !Array.isArray(data.wiki)) throw new Error('Unexpected catalog format');
  state.cards = data.cards;
  state.devices = data.devices;
  state.catalogReady = true;
  renderCards();
  renderDevices();
  place($('devlog-list'), data.devlog.map(entry => {
    const row = el('article', 'devlog-row');
    const time = el('time', 'devlog-date', shortDate(entry.date));
    if (entry.date && Number.isFinite(new Date(entry.date).valueOf())) time.dateTime = String(entry.date);
    const copy = el('div', 'devlog-copy');
    copy.append(el('strong', '', str(entry.title, 'Development milestone')), el('p', '', str(entry.summary, '')));
    row.append(time, copy);
    const url = safeRepoLink(entry.url);
    if (url) row.append(externalLink('Source ↗', url));
    return row;
  }), 'No development milestones are recorded.');
  place($('wiki-list'), data.wiki.map(entry => {
    const info = el('details', 'wiki-item');
    const summary = el('summary');
    const title = el('span', 'wiki-title');
    title.append(el('strong', '', str(entry.title, 'Documentation')), el('small', '', str(entry.summary)));
    summary.append(title);
    info.append(summary, el('p', 'wiki-body', str(entry.body, 'No body available.')));
    return info;
  }), 'No wiki articles are recorded.');
}
function makeAssets(assets) {
  const list = el('div', 'asset-list');
  const items = Array.isArray(assets) ? assets : [];
  items.forEach(asset => {
    const url = safeAsset(asset);
    if (!url) return;
    const name = str(asset.name, 'Release file');
    const a = externalLink('', url, 'asset');
    a.setAttribute('aria-label', 'Download ' + name);
    const suffix = name.split('.').at(-1);
    const icon = el('span', 'file-icon', suffix.length <= 4 ? suffix.toUpperCase() : 'FILE');
    icon.setAttribute('aria-hidden', 'true');
    const meta = el('span', 'asset-copy');
    meta.append(el('span', 'asset-name', name), el('span', 'asset-size', fileSize(asset.size)));
    const arrow = el('span', 'asset-arrow', '↓');
    arrow.setAttribute('aria-hidden', 'true');
    a.append(icon, meta, arrow);
    list.append(a);
  });
  if (!list.children.length) list.append(el('p', 'empty-state', 'No published download link is recorded for this release.'));
  return list;
}
function releaseDetails(release) {
  const top = el('div', 'release-top');
  const info = el('div');
  info.append(el('h3', '', str(release.name, str(release.tag, 'Published release'))), el('code', 'release-tag', str(release.tag, '')));
  const badge = tag(release.prerelease ? 'Pre-release' : 'Published');
  top.append(info, badge);
  const notes = el('p', 'release-note', str(release.notes, 'No release notes recorded.'));
  const assets = makeAssets(release.assets);
  const bottom = el('div', 'release-bottom');
  bottom.append(el('span', 'release-date', 'Published ' + shortDate(release.publishedAt)));
  const link = safeRepoLink(release.url, ROOT + '/releases');
  bottom.append(externalLink('Release notes ↗', link));
  return [top, notes, assets, bottom];
}
function renderUpdates(data) {
  if (!data || !data.latest || !Array.isArray(data.releases)) throw new Error('Unexpected release feed');
  const release = data.latest;
  $('visual-release').textContent = str(release.name, str(release.tag, 'Published release'));
  $('visual-status').textContent = release.prerelease ? 'Pre-release' : 'Published';
  $('release-snapshot').textContent = 'Feed snapshot: ' + dateTime(data.generatedAt);
  $('latest-release').replaceChildren(...releaseDetails(release));
  const managerAssets = Array.isArray(release.assets) ? release.assets : [];
  const apk = release.managerAsset && safeAsset(release.managerAsset)
    ? release.managerAsset
    : managerAssets.find(asset => String(asset.name).toLowerCase().endsWith('.apk') && safeAsset(asset));
  const heroDownload = $('hero-download');
  if (apk && safeAsset(apk)) {
    heroDownload.href = safeAsset(apk);
    heroDownload.target = '_blank';
    heroDownload.rel = 'noopener noreferrer';
    heroDownload.replaceChildren(document.createTextNode('Download manager APK '), el('span', '', '↓'));
  }
  const releaseInput = $('bug-form').elements.release;
  if (!releaseInput.value && release.tag) releaseInput.value = String(release.tag);
  const releases = data.releases.filter(item => item.tag !== release.tag);
  place($('release-history'), releases.map(item => {
    const card = el('details', 'release-history-item');
    const summary = el('summary');
    const title = el('span', 'history-title', str(item.name, str(item.tag, 'Published release')));
    title.append(el('small', '', str(item.tag) + ' · ' + shortDate(item.publishedAt)));
    summary.append(title, tag(item.prerelease ? 'Pre-release' : 'Published'));
    const body = el('div', 'history-body');
    if (item.notes) body.append(el('p', 'release-note', str(item.notes)));
    body.append(makeAssets(item.assets), externalLink('Release notes ↗', safeRepoLink(item.url, ROOT + '/releases')));
    card.append(summary, body);
    return card;
  }), 'No other releases are recorded in this snapshot.');
}
function renderTests(data) {
  if (!data || !Array.isArray(data.checks)) throw new Error('Unexpected test report');
  $('pass-count').textContent = String(data.checks.filter(check => ['pass','passed','success'].includes(str(check.status).toLowerCase())).length);
  $('check-count').textContent = String(data.checks.length);
  // The portal does not perform hardware testing. Only actual artifact checks are listed.
  $('hardware-status').textContent = 'Not tested';
  $('test-snapshot').textContent = 'Report timestamp: ' + dateTime(data.checkedAt);
  const source = typeof data.sourceRun === 'number' || /^\d+$/.test(str(data.sourceRun))
    ? ROOT + '/actions/runs/' + data.sourceRun : safeRepoLink(data.sourceRun);
  if (source) {
    $('test-run-link').href = source;
    $('test-run-link').textContent = 'View source run ↗';
  }
  place($('test-list'), data.checks.map(check => {
    const row = el('div', 'test-row');
    const text = el('div', 'test-text');
    text.append(el('strong', '', str(check.name, 'Check')), el('p', '', str(check.detail, 'No detail recorded.')));
    row.append(text, tag(check.status));
    return row;
  }), 'No checks are recorded. This does not indicate a passing test.');
}

const menuToggle = $('menu-toggle');
menuToggle.addEventListener('click', () => {
  const isOpen = menuToggle.getAttribute('aria-expanded') !== 'true';
  menuToggle.setAttribute('aria-expanded', String(isOpen));
  $('site-nav').classList.toggle('open', isOpen);
});
$('site-nav').querySelectorAll('a').forEach(link => link.addEventListener('click', () => {
  menuToggle.setAttribute('aria-expanded', 'false');
  $('site-nav').classList.remove('open');
}));
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && menuToggle.getAttribute('aria-expanded') === 'true') {
    menuToggle.setAttribute('aria-expanded', 'false');
    $('site-nav').classList.remove('open');
    menuToggle.focus();
  }
});
$('card-search').addEventListener('input', renderCards);
$('device-search').addEventListener('input', renderDevices);

if ('IntersectionObserver' in window) {
  const nav = [...$('site-nav').querySelectorAll('a')];
  const sections = nav.map(a => document.querySelector(a.getAttribute('href'))).filter(Boolean);
  const observer = new IntersectionObserver(entries => {
    const active = entries.filter(entry => entry.isIntersecting).sort((a,b) => b.intersectionRatio - a.intersectionRatio)[0];
    if (!active) return;
    nav.forEach(link => {
      const selected = link.getAttribute('href') === '#' + active.target.id;
      link.classList.toggle('current', selected);
      if (selected) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }, { rootMargin: '-18% 0px -45% 0px' });
  sections.forEach(section => observer.observe(section));
}

let draft = null;
const form = $('bug-form');
const consent = $('draft-consent');
function clearDraft() {
  draft = null;
  $('draft-panel').hidden = true;
  consent.checked = false;
  $('open-draft').disabled = true;
  $('draft-feedback').textContent = '';
}
form.addEventListener('input', () => {
  clearDraft();
  $('form-error').hidden = true;
});
form.addEventListener('submit', event => {
  event.preventDefault();
  clearDraft();
  $('form-error').hidden = true;
  if (!form.reportValidity()) return;
  const data = new FormData(form);
  const value = key => str(data.get(key)).trim();
  const fields = ['device','release','title','steps','expected','actual','logs'];
  if (fields.slice(0, 6).some(key => !value(key))) {
    $('form-error').textContent = 'Please complete all required fields.';
    $('form-error').hidden = false;
    return;
  }
  const combined = fields.map(value).join('\n');
  const looksPrivate = /[\w.!#$%&'*+/=?^\x60{|}~-]+@[\w.-]+\.[a-z]{2,}|\b(?:ghp_|github_pat_|gho_|ghu_|ghs_|ghr_)[a-z0-9_]{15,}|\beyJ[a-z0-9_-]{15,}\.[a-z0-9_-]{15,}\.[a-z0-9_-]{15,}|(?:authorization|api[_-]?key|access[_-]?token|password|imei|serial(?: number)?)[ \t]*[:=][ \t]*\S+|\b\d{15,}\b/i;
  if (looksPrivate.test(combined)) {
    $('form-error').textContent = 'This report may contain private data or credentials. Remove sensitive values before preparing the draft.';
    $('form-error').hidden = false;
    return;
  }
  const body = ['### Device model', value('device'), '### Release or build', value('release'), '### Steps to reproduce', value('steps'), '### Expected result', value('expected'), '### Actual result', value('actual')];
  if (value('logs')) body.push('### Redacted error log', value('logs'));
  draft = { title: value('title'), body: body.join('\n\n') };
  $('draft-preview').textContent = draft.title + '\n\n' + draft.body;
  $('draft-panel').hidden = false;
  $('draft-preview').scrollIntoView({ block: 'nearest', behavior: 'auto' });
});
consent.addEventListener('change', () => { $('open-draft').disabled = !(draft && consent.checked); });
$('copy-draft').addEventListener('click', async () => {
  if (!draft) return;
  const text = draft.title + '\n\n' + draft.body;
  try {
    if (!navigator.clipboard) throw new Error('Clipboard unavailable');
    await navigator.clipboard.writeText(text);
    $('draft-feedback').textContent = 'Draft copied. Review it again before sharing.';
  } catch {
    const selection = window.getSelection();
    const range = document.createRange();
    range.selectNodeContents($('draft-preview'));
    selection.removeAllRanges();
    selection.addRange(range);
    $('draft-feedback').textContent = 'Draft selected. Copy it using your browser.';
  }
});
$('open-draft').addEventListener('click', () => {
  if (!draft || !consent.checked) return;
  const issueURL = new URL(ROOT + '/issues/new');
  issueURL.searchParams.set('title', draft.title);
  issueURL.searchParams.set('body', draft.body);
  const long = issueURL.href.length > 7000;
  if (long) {
    $('draft-feedback').textContent = 'This draft is too long for a prefilled link. Copy the issue text and paste it on the GitHub form.';
    window.open(ROOT + '/issues/new', '_blank', 'noopener,noreferrer');
  } else {
    $('draft-feedback').textContent = 'GitHub will open in a new tab. Nothing is submitted automatically.';
    window.open(issueURL.href, '_blank', 'noopener,noreferrer');
  }
});

json('data/catalog.json').then(renderCatalog).catch(() => {
  $('card-count').textContent = 'Unavailable';
  failed($('cards'), 'The system catalog could not load. Try refreshing the page or view the source notes.');
  failed($('devices'), 'Device notes could not load.');
  failed($('devlog-list'), 'The development log could not load.');
  failed($('wiki-list'), 'The wiki could not load. Read the source documentation on GitHub.');
});
json('data/updates.json').then(renderUpdates).catch(() => {
  $('visual-release').textContent = 'Release feed unavailable';
  $('visual-status').textContent = 'Unknown';
  $('release-snapshot').textContent = 'Feed snapshot unavailable';
  failed($('latest-release'), 'The release feed could not load. Use the GitHub releases link to see published downloads.');
  failed($('release-history'), 'Release history could not load.');
});
json('data/test-report.json').then(renderTests).catch(() => {
  $('test-snapshot').textContent = 'Report unavailable';
  failed($('test-list'), 'The test report could not load. Review the GitHub Actions runs for evidence.');
});
