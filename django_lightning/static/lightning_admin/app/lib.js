// Lightning Admin: shared state, the API client and the router.
//
// One copy of Alacris serves the whole page: this module re-exports the core so
// every other module imports it from here, next to the vendored UI build.

import {
  signal, computed, effect, batch, untrack, html, css, adoptGlobal,
} from '../vendor/alacris/core/alacris.js';
import {
  applyTheme, registerIcons, showSnackbar, setScheme, schemePreference, scheme, autoUpdate,
} from '../vendor/alacris/ui/index.js';

export * from '../vendor/alacris/core/alacris.js';
export { showSnackbar, setScheme, schemePreference, scheme, autoUpdate };

// ---------------------------------------------------------------- session

const boot = JSON.parse(document.getElementById('la-bootstrap').textContent);

/** Who is signed in, what they may see and where things live. */
export const session = signal(boot);

export const site = boot.site;
export const strings = boot.strings;

/** `t('add_name', { name: 'user' })`: a Django-translated string, filled in. */
export function t(key, vars) {
  let s = strings[key] ?? key;
  if (vars) for (const k in vars) s = s.replace(`%(${k})s`, vars[k]);
  return s;
}

/** Every model the user may open, by "app_label/model_name". */
export const models = computed(() => {
  const map = new Map();
  for (const app of session().apps) {
    for (const m of app.models) map.set(`${m.app_label}/${m.model_name}`, { ...m, app });
  }
  return map;
});

// ---------------------------------------------------------------- theme

const SCHEME_KEY = 'lightning-admin:scheme';

export function initTheme() {
  // Google Sans Flex is served by this package (see admin.css), so the theme
  // names the face and loads nothing. A project that sets its own typography
  // takes over both.
  const custom = boot.theme.typography !== undefined;
  applyTheme({
    typography: { family: 'Google Sans Flex', load: false },
    ...boot.theme,
    loadFonts: custom,
  });
  const saved = localStorage.getItem(SCHEME_KEY);
  if (saved === 'light' || saved === 'dark') setScheme(saved);
  registerIcons({
    history: 'M13 3a9 9 0 0 0-9 9H1l3.9 3.9.1.1L9 12H6a7 7 0 1 1 2.1 5l-1.5 1.4A9 9 0 1 0 13 3zm-1 5v5l4.3 2.5.7-1.2-3.5-2.1V8H12z',
    key: 'M12.7 10a6 6 0 1 0 0 4H17v4h4v-4h2v-4H12.7zM7 14a2 2 0 1 1 0-4 2 2 0 0 1 0 4z',
    'check-box-blank': 'M19 5v14H5V5h14m0-2H5a2 2 0 0 0-2 2v14c0 1.1.9 2 2 2h14a2 2 0 0 0 2-2V5a2 2 0 0 0-2-2z',
    'do-not-disturb': 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm5 11H7v-2h10v2z',
    'help-outline': 'M11 18h2v-2h-2v2zm1-16a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm0 18a8 8 0 1 1 0-16 8 8 0 0 1 0 16zm0-14a4 4 0 0 0-4 4h2a2 2 0 1 1 4 0c0 2-3 1.8-3 5h2c0-2.3 3-2.5 3-5a4 4 0 0 0-4-4z',
  });
  // Cell content the views hand to <ui-table> is rendered inside its shadow
  // root, out of reach of the page stylesheet. This sheet goes with it.
  adoptGlobal(css`
    a.la-link { color: var(--ui-color-primary); text-decoration: none; font-weight: 500; border-radius: 2px; }
    a.la-link:hover { text-decoration: underline; }
    a.la-link:focus-visible { outline: var(--ui-focus-ring-width, 2px) solid var(--ui-color-primary); outline-offset: 2px; }
    .la-html a { color: var(--ui-color-primary); }
    .la-bool { display: inline-flex; vertical-align: middle; }
    .la-bool-yes { color: var(--ui-color-success, #1e8e3e); }
    .la-bool-no, .la-bool-unknown { color: var(--ui-color-outline); }
    .la-cell-field { display: block; inline-size: 8rem; margin-block: 6px; }
    .la-cell-field ui-text-field { display: block; inline-size: 100%; --ui-text-field-height: 40px; --ui-text-field-font: var(--ui-type-body-md); }
    .la-switch::part(label) { display: none; }
  `);
}

export function toggleTheme() {
  const next = scheme() === 'dark' ? 'light' : 'dark';
  setScheme(next);
  localStorage.setItem(SCHEME_KEY, next);
}

// ---------------------------------------------------------------- rich values

const policy = window.trustedTypes?.createPolicy?.('lightning-admin', { createHTML: (s) => s });

/**
 * Markup the server marked as safe (Django `SafeString`: `format_html` output,
 * a read-only field, help text). It is the same HTML the stock admin templates
 * print unescaped; plain strings never come through here.
 */
export function safeHtml(markup, tag = 'span', className = 'la-html') {
  const el = document.createElement(tag);
  el.className = className;
  el.innerHTML = policy ? policy.createHTML(markup) : markup;
  return el;
}

export function boolIcon(value) {
  // Yes is the mark; no and unknown stay quiet so a column reads at a glance.
  const [name, cls, label] = value === true
    ? ['check-circle', 'la-bool-yes', strings.yes]
    : value === false
      ? ['remove', 'la-bool-no', strings.no]
      : ['help-outline', 'la-bool-unknown', strings.unknown];
  return html`<span class="la-bool ${cls}"><ui-icon name=${name} label=${label} size="20px"></ui-icon></span>`;
}

/** A display value from the API: text, `{ html }` or `{ bool }`. */
export function rich(value) {
  if (value == null) return '';
  if (typeof value !== 'object') return String(value);
  if ('bool' in value) return boolIcon(value.bool);
  if ('html' in value) return safeHtml(value.html);
  return '';
}

/** The text of a display value, for labels and titles. */
export function plainText(value) {
  if (value == null) return '';
  if (typeof value !== 'object') return String(value);
  if ('bool' in value) return value.bool === true ? strings.yes : value.bool === false ? strings.no : strings.unknown;
  if ('html' in value) return safeHtml(value.html).textContent;
  return '';
}

// ---------------------------------------------------------------- messages

const SEVERE = new Set(['error', 'warning']);

/** Show the messages a request queued with `message_user`. */
export function notify(messages) {
  for (const m of messages || []) {
    showSnackbar(m.text, { duration: SEVERE.has(m.level) ? 8000 : 4000, closeButton: true });
  }
}

// ---------------------------------------------------------------- API

export class ApiError extends Error {
  constructor(status, data) {
    super(data?.detail || `Request failed (${status})`);
    this.status = status;
    this.data = data || {};
  }
}

/** Replace the page with a response of the stock admin (see api.py `_passthrough`). */
async function passthrough(res) {
  const disposition = res.headers.get('Content-Disposition') || '';
  const type = res.headers.get('Content-Type') || '';
  if (/attachment/i.test(disposition) || !/text\/html/i.test(type)) {
    const name = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(disposition)?.[1] || 'download';
    const url = URL.createObjectURL(await res.blob());
    const a = Object.assign(document.createElement('a'), { href: url, download: decodeURIComponent(name) });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10_000);
    return { status: res.status, ok: true, data: { downloaded: true } };
  }
  const text = await res.text();
  dirty.set(false);
  document.open();
  document.write(text);
  document.close();
  return new Promise(() => {}); // the document is gone; nothing continues
}

/**
 * Call the admin API. Resolves to `{ status, ok, data }` for answers the views
 * handle (200, and 4xx that carry form errors or a refusal); throws `ApiError`
 * for the rest.
 */
export async function api(path, { method = 'GET', body, query, signal: abort } = {}) {
  const url = site.api + path + (query ? `?${query}` : '');
  const headers = { Accept: 'application/json' };
  if (method !== 'GET') headers['X-CSRFToken'] = session.peek().csrf;
  let res;
  try {
    res = await fetch(url, { method, body, headers, signal: abort, credentials: 'same-origin' });
  } catch (err) {
    if (err.name === 'AbortError') throw err;
    throw new ApiError(0, { detail: 'The server could not be reached.' });
  }
  if (res.headers.get('X-Lightning-Passthrough')) return passthrough(res);
  let data = null;
  try { data = await res.json(); } catch { /* not JSON: handled as an error below */ }
  if (res.status === 401) {
    // The session ended. Ask for credentials and come back here afterwards.
    session.set({ ...session.peek(), user: null, allowed: false, apps: [] });
    const here = location.pathname + location.search;
    if (!here.startsWith(`${site.root}login/`)) {
      navigate(`${site.root}login/?next=${encodeURIComponent(here)}`, { force: true });
    }
    throw new ApiError(401, data);
  }
  if (data === null || (!res.ok && ![400, 404, 409, 422].includes(res.status))) {
    throw new ApiError(res.status, data);
  }
  if (data.csrf) session.set({ ...session.peek(), csrf: data.csrf });
  return { status: res.status, ok: res.ok, data };
}

/**
 * Load data for a view. `fetcher(abortSignal)` runs now and again whenever a
 * signal it read (before its first `await`) changes; a newer run cancels the
 * older one. Returns signals: `data`, `error`, `loading`, plus `reload()`.
 */
export function resource(fetcher) {
  const data = signal(null);
  const error = signal(null);
  const loading = signal(true);
  const tick = signal(0);
  let controller = null;
  let run = 0;
  effect(() => {
    tick();
    controller?.abort();
    controller = new AbortController();
    const id = ++run;
    let pending;
    try { pending = fetcher(controller.signal); } catch (err) { pending = Promise.reject(err); }
    untrack(() => loading.set(true));
    Promise.resolve(pending).then(
      (value) => { if (id === run) batch(() => { data.set(value); error.set(null); loading.set(false); }); },
      (err) => {
        if (id !== run || err?.name === 'AbortError') return;
        batch(() => { error.set(err); loading.set(false); });
      },
    );
    return () => controller?.abort();
  });
  return { data, error, loading, reload: () => tick.set(tick.peek() + 1) };
}

// ---------------------------------------------------------------- router

/** True while a form holds changes that are not saved. */
export const dirty = signal(false);

function parse(loc) {
  const path = loc.pathname;
  return {
    path,
    sub: path.startsWith(site.root) ? path.slice(site.root.length) : null,
    query: loc.search.replace(/^\?/, ''),
  };
}

export const route = signal(parse(location));

/** The current query string as URLSearchParams (reactive). */
export const params = computed(() => new URLSearchParams(route().query));

/**
 * Which view shows a path below the admin root, or null when the interface
 * does not handle it (a custom admin view: the browser loads it instead).
 */
export function match(sub) {
  if (sub == null) return null;
  if (sub === '') return { kind: 'dashboard', key: 'dashboard' };
  if (sub === 'login/') return { kind: 'login', key: 'login' };
  if (sub === 'password_change/') return { kind: 'password', key: 'password' };
  const parts = sub.replace(/\/$/, '').split('/');
  if (!sub.endsWith('/')) return null;
  const apps = session.peek().apps;
  if (parts.length === 1) {
    const app = apps.find((a) => a.app_label === parts[0]);
    return app ? { kind: 'dashboard', key: `app:${app.app_label}`, app: app.app_label } : null;
  }
  const model = models.peek().get(`${parts[0]}/${parts[1]}`);
  if (!model || model.classic) return null;
  const base = { app: parts[0], model: parts[1], info: model };
  const where = `${parts[0]}/${parts[1]}`;
  if (parts.length === 2) return { ...base, kind: 'changelist', key: `list:${where}` };
  if (parts.length === 3 && parts[2] === 'add') return { ...base, kind: 'form', key: `add:${where}` };
  if (parts.length >= 4) {
    const verb = parts[parts.length - 1];
    const id = parts.slice(2, -1).join('/');
    if (verb === 'change') return { ...base, kind: 'form', id, key: `change:${where}:${id}` };
    if (verb === 'delete') return { ...base, kind: 'delete', id, key: `delete:${where}:${id}` };
    if (verb === 'history') return { ...base, kind: 'history', id, key: `history:${where}:${id}` };
    if (verb === 'password' && model.user_password) {
      return { ...base, kind: 'form', id, password: true, key: `password:${where}:${id}` };
    }
  }
  return null;
}

/** The view for the current location. Changes only when the page does, not the query. */
export const view = computed(
  () => {
    session();
    const r = route();
    return match(r.sub) || { kind: 'missing', key: `missing:${r.path}` };
  },
  (a, b) => a?.key === b?.key,
);

let confirmLeave = null;
/** The shell provides the "discard changes?" dialog. */
export function setLeaveGuard(fn) { confirmLeave = fn; }

/**
 * Go to a URL of this admin. Paths the interface does not handle are loaded by
 * the browser, so links to custom admin views keep working.
 */
export async function navigate(url, { replace = false, force = false } = {}) {
  const target = new URL(url, location.href);
  if (target.origin !== location.origin) { location.assign(target.href); return; }
  const next = parse(target);
  if (!match(next.sub)) { location.assign(target.href); return; }
  if (!force && dirty.peek() && target.pathname !== location.pathname) {
    if (confirmLeave && !(await confirmLeave())) return;
  }
  if (target.pathname !== location.pathname) dirty.set(false);
  if (target.pathname === location.pathname && target.search === location.search) replace = true;
  history[replace ? 'replaceState' : 'pushState']({}, '', target.pathname + target.search);
  route.set(next);
}

/** Change the query string of the current page (filters, search, paging). */
export function setQuery(query, { replace = false } = {}) {
  const q = String(query).replace(/^\?/, '');
  return navigate(location.pathname + (q ? `?${q}` : ''), { replace, force: true });
}

export function startRouter() {
  window.addEventListener('popstate', () => route.set(parse(location)));
  window.addEventListener('beforeunload', (e) => { if (dirty.peek()) e.preventDefault(); });
  // Same-origin links inside the admin navigate without a page load. The
  // composed path is used so links inside shadow roots (table cells) count.
  document.addEventListener('click', (e) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const a = e.composedPath().find((n) => n instanceof HTMLAnchorElement && n.hasAttribute('href'));
    if (!a || a.target || a.hasAttribute('download')) return;
    const url = new URL(a.href, location.href);
    if (url.origin !== location.origin || !match(parse(url).sub)) return;
    if (url.pathname === location.pathname && url.search === location.search && url.hash) return;
    e.preventDefault();
    navigate(url.pathname + url.search);
  });
}

// ---------------------------------------------------------------- helpers

export const url = {
  list: (m) => `${site.root}${m.app}/${m.model}/`,
  add: (m) => `${site.root}${m.app}/${m.model}/add/`,
  change: (m, id) => `${site.root}${m.app}/${m.model}/${id}/change/`,
  remove: (m, id) => `${site.root}${m.app}/${m.model}/${id}/delete/`,
  history: (m, id) => `${site.root}${m.app}/${m.model}/${id}/history/`,
};

export function setTitle(...parts) {
  document.title = [...parts.filter(Boolean), site.title].join(' | ');
}

export function debounce(fn, ms) {
  let timer;
  return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), ms); };
}

const relative = new Intl.RelativeTimeFormat(boot.lang, { numeric: 'auto' });
/** "3 hours ago" for an ISO timestamp. */
export function ago(iso) {
  const seconds = (new Date(iso).getTime() - Date.now()) / 1000;
  for (const [unit, size] of [['year', 31536000], ['month', 2592000], ['day', 86400], ['hour', 3600], ['minute', 60]]) {
    if (Math.abs(seconds) >= size) return relative.format(Math.round(seconds / size), unit);
  }
  return relative.format(Math.round(seconds), 'second');
}
