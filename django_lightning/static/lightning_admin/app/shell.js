// <la-app>: the application window.
//
// Material 3 window structure: a top bar holding the search bar, a navigation
// drawer on the window surface, and one content pane (a rounded surface) that
// each page fills with a header, a scrolling body and, where a page has
// actions, a docked action area.

import {
  define, html, signal, computed, effect, keyed, each, untrack,
  session, site, strings, t, view, route, navigate, api, models, notify,
  dirty, setLeaveGuard, scheme, toggleTheme, debounce, ApiError,
} from './lib.js';

// Material window size classes: the drawer is part of the layout from "large".
const LARGE = '(min-width: 1200px)';
const COMPACT = '(max-width: 599.98px)';
const NAV_KEY = 'lightning-admin:nav';

// ---------------------------------------------------------------- icons

const ICON_RULES = [
  [/user|account|member|person|profile|customer|contact|author|staff/, 'person'],
  [/group|team|role|tenant|organi[sz]ation|company|workspace/, 'group'],
  [/permission|key|token|secret|credential|password/, 'key'],
  [/migration|task|job|queue|schedule|cron/, 'bolt'],
  [/log|history|audit|event|activity/, 'history'],
  [/order|cart|purchase|checkout|basket/, 'shopping-cart'],
  [/payment|invoice|billing|subscription|transaction|charge/, 'credit-card'],
  [/product|item|stock|inventory|sku|asset/, 'inventory-2'],
  [/categor|tag|label|topic|taxonom/, 'label'],
  [/ticket|issue|flag|report|incident/, 'flag'],
  [/image|photo|picture|media|gallery/, 'image'],
  [/file|document|attachment|page|article|post|entry|note/, 'description'],
  [/mail|message|newsletter|notification/, 'mail'],
  [/comment|chat|review|feedback|thread/, 'chat'],
  [/setting|config|preference|option|flag/, 'settings'],
  [/site|domain|link|url|redirect/, 'language'],
  [/address|location|place|region|country|city/, 'place'],
  [/session|device|login/, 'lock'],
];

/** A fitting icon for a model, from its name. */
export function modelIcon(m) {
  const name = `${m.model_name} ${m.object_name}`.toLowerCase();
  for (const [pattern, icon] of ICON_RULES) if (pattern.test(name)) return icon;
  return 'table-rows';
}

// ---------------------------------------------------------------- <la-nav>

define('la-nav', {
  shadow: false,
  setup() {
    const isCurrent = (m) => {
      const v = view();
      return v.app === m.app_label && v.model === m.model_name;
    };
    return html`
      <nav class="la-nav" aria-label=${strings.site_administration}>
        <ui-list>
          <ui-list-item href=${site.root} selected=${() => view().key === 'dashboard'}>
            <ui-icon slot="leading" name="dashboard"></ui-icon>${strings.home}
          </ui-list-item>
        </ui-list>
        ${each(() => session().apps, (app) => html`
          <section class="la-nav-section">
            <ui-divider></ui-divider>
            <h2 class="la-nav-headline"><a href=${() => app().url}>${() => app().name}</a></h2>
            <ui-list label=${() => app().name}>
              ${each(() => app().models, (m) => html`
                <ui-list-item href=${() => m().url} selected=${() => isCurrent(m())}>
                  <ui-icon slot="leading" name=${() => modelIcon(m())}></ui-icon>${() => m().name}
                </ui-list-item>`, (m) => m.model_name)}
            </ui-list>
          </section>`, (app) => app.app_label)}
      </nav>`;
  },
});

// ---------------------------------------------------------------- search

/**
 * The search bar of the top bar. Focusing it opens a search view listing
 * models; typing searches objects across every model with `search_fields`.
 */
define('la-search', {
  shadow: false,
  setup(_props, host) {
    const query = signal('');
    const remote = signal([]);
    const busy = signal(false);
    let bar = null;
    let controller = null;

    host.focusSearch = () => bar?.focus();

    const rows = computed(() => {
      const q = query().trim().toLowerCase();
      const out = [];
      for (const group of remote()) {
        out.push({ key: `g:${group.url}`, label: group.name });
        for (const r of group.results) {
          out.push({ key: `r:${r.url}`, href: r.url, text: r.label, icon: 'description', hint: group.name });
        }
      }
      const all = [...models().values()];
      const hits = (q ? all.filter((m) => `${m.name} ${m.app.name}`.toLowerCase().includes(q)) : all)
        .slice(0, q ? 6 : 8);
      if (hits.length) out.push({ key: 'g:models', label: strings.site_administration });
      for (const m of hits) {
        out.push({ key: `m:${m.url}`, href: m.url, text: m.name, icon: 'table-rows', hint: m.app.name });
      }
      return out;
    });

    const search = debounce(async (q) => {
      controller?.abort();
      if (q.trim().length < 2) { remote.set([]); busy.set(false); return; }
      controller = new AbortController();
      try {
        const { data } = await api('search/', { query: `q=${encodeURIComponent(q.trim())}`, signal: controller.signal });
        remote.set(data.groups || []);
      } catch (err) {
        if (err.name === 'AbortError') return;
        remote.set([]);
      }
      busy.set(false);
    }, 180);

    const reset = () => {
      query.set('');
      remote.set([]);
      busy.set(false);
      if (bar) { bar.value = ''; bar.open = false; }
    };
    const onInput = (e) => {
      if (typeof e.detail?.value !== 'string') return;
      query.set(e.detail.value);
      busy.set(e.detail.value.trim().length >= 2);
      search(e.detail.value);
    };
    const onSubmit = () => {
      const first = rows().find((r) => r.href);
      if (first) { reset(); bar?.blur?.(); navigate(first.href); }
    };
    // A result was chosen: the link navigates, the view closes.
    const onPick = (e) => {
      if (e.composedPath().some((n) => n.localName === 'ui-list-item')) queueMicrotask(reset);
    };

    return html`
      <ui-search class="la-search" presentation="view" label=${strings.search}
                 placeholder=${`${strings.search} ${site.title}`}
                 ref=${(el) => { bar = el; }}
                 @input=${onInput} @submit=${onSubmit} @clear=${reset} @click=${onPick}>
        ${() => (busy() ? html`<ui-progress class="la-search-busy" label=${strings.loading}></ui-progress>` : null)}
        ${each(rows, (row) => (row().href
          ? html`<ui-list-item href=${() => row().href} supporting=${() => row().hint}>
                   <ui-icon slot="leading" name=${() => row().icon}></ui-icon>${() => row().text}
                 </ui-list-item>`
          : html`<div class="la-search-label" role="presentation">${() => row().label}</div>`), (r) => r.key)}
        ${() => (rows().length || busy() ? null : html`<p class="la-search-empty">${strings.none_available}</p>`)}
      </ui-search>`;
  },
});

// ---------------------------------------------------------------- <la-status>

/** Loading failures and missing pages, shared by the views. */
define('la-status', {
  shadow: false,
  props: { error: null, title: '' },
  setup({ error, title }, host) {
    const info = computed(() => {
      const err = error();
      const status = err instanceof ApiError ? err.status : -1;
      const detail = err?.data?.detail || err?.message || '';
      if (status === 404) return { icon: 'explore', head: detail || 'Not found.', retry: false };
      if (status === 403) return { icon: 'lock', head: detail || strings.no_permission, retry: false };
      return { icon: 'error', head: detail || 'Something went wrong.', retry: true };
    });
    return html`
      <div class="la-status" role="alert">
        <span class="la-status-mark"><ui-icon name=${() => info().icon} size="32px"></ui-icon></span>
        <h1>${() => title() || info().head}</h1>
        <div class="la-status-actions">
          ${() => (info().retry
            ? html`<ui-button variant="filled" @click=${() => host.emit('retry')}>
                     <ui-icon slot="icon" name="refresh"></ui-icon>Retry</ui-button>`
            : null)}
          <ui-button variant="text" href=${site.root}>${strings.home}</ui-button>
        </div>
      </div>`;
  },
});

// ---------------------------------------------------------------- <la-app>

define('la-app', {
  shadow: false,
  setup() {
    const media = window.matchMedia(LARGE);
    const large = signal(media.matches);
    // On a compact window the top bar keeps only what is used constantly
    // (navigation, search, account); the theme switch moves into the account menu.
    const compactMedia = window.matchMedia(COMPACT);
    const compact = signal(compactMedia.matches);
    compactMedia.addEventListener('change', () => compact.set(compactMedia.matches));
    const themeLabel = () => (scheme() === 'dark' ? 'Light theme' : 'Dark theme');
    const themeIcon = () => (scheme() === 'dark' ? 'light-mode' : 'dark-mode');
    media.addEventListener('change', () => large.set(media.matches));

    const navPinned = signal(localStorage.getItem(NAV_KEY) !== 'closed');
    const navModal = signal(false);
    const announce = signal('');
    let searchEl = null;

    const toggleNav = () => {
      if (large()) {
        navPinned.set(!navPinned());
        localStorage.setItem(NAV_KEY, navPinned() ? 'open' : 'closed');
      } else {
        navModal.set(!navModal());
      }
    };

    // Leaving a page with unsaved changes asks first.
    const leave = signal(null);
    setLeaveGuard(() => new Promise((resolve) => leave.set({ resolve })));
    const answer = (ok) => { const pending = leave(); leave.set(null); pending?.resolve(ok); };

    const allowed = computed(() => session().allowed);

    // The login page is for signed-out visitors; everything else needs a session.
    effect(() => {
      const v = view();
      if (v.kind === 'login' && allowed()) {
        const next = new URLSearchParams(untrack(route).query).get('next');
        const ok = next && next.startsWith(site.root) && !next.includes('//') && !next.includes('\\');
        navigate(ok ? next : site.root, { replace: true, force: true });
      }
    });

    // Move focus to the page on navigation, and say where we are.
    let firstRender = true;
    effect(() => {
      view();
      untrack(() => { navModal.set(false); });
      if (firstRender) { firstRender = false; return; }
      queueMicrotask(() => {
        document.getElementById('la-main')?.removeAttribute('data-scrolled');
        document.getElementById('la-main')?.focus({ preventScroll: true });
        announce.set(document.title);
      });
    });

    // The pane header shows a divider while its body is scrolled. Scroll events
    // do not bubble, so one capturing listener on the pane hears every body.
    const onPaneScroll = (e) => {
      const body = e.target;
      if (!(body instanceof HTMLElement) || !body.classList.contains('la-pane-body')) return;
      e.currentTarget.toggleAttribute('data-scrolled', body.scrollTop > 0);
    };

    const onKey = (e) => {
      const typing = e.composedPath().some((n) => n instanceof HTMLElement
        && (n.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(n.tagName)));
      const palette = e.key === 'k' && (e.metaKey || e.ctrlKey);
      const slash = e.key === '/' && !typing && !e.metaKey && !e.ctrlKey && !e.altKey;
      if ((palette || slash) && allowed()) {
        e.preventDefault();
        searchEl?.focusSearch();
      }
    };
    document.addEventListener('keydown', onKey);

    const logout = async () => {
      const { data } = await api('logout/', { method: 'POST' });
      dirty.set(false);
      session.set(data.session);
      navigate(`${site.root}login/`, { force: true });
    };

    // The interface's own settings (caching), for those allowed to change them.
    const adminSettings = computed(() => models().get('django_lightning/adminsettings'));

    const onAccount = (e) => {
      const choice = e.detail.value;
      if (choice === 'theme') toggleTheme();
      else if (choice === 'settings') navigate(adminSettings().url);
      else if (choice === 'password') navigate(`${site.root}password_change/`);
      else if (choice === 'site') location.assign(site.site_url);
      else if (choice === 'logout') logout().catch((err) => notify([{ level: 'error', text: err.message }]));
    };

    const page = () => {
      const v = view();
      switch (v.kind) {
        case 'dashboard': return html`<la-dashboard class="la-view" info=${v}></la-dashboard>`;
        case 'changelist': return html`<la-changelist class="la-view" info=${v}></la-changelist>`;
        case 'form': return html`<la-changeform class="la-view" info=${v}></la-changeform>`;
        case 'delete': return html`<la-delete class="la-view" info=${v}></la-delete>`;
        case 'history': return html`<la-history class="la-view" info=${v}></la-history>`;
        case 'password': return html`<la-password class="la-view"></la-password>`;
        default: return html`<la-status class="la-view" error=${new ApiError(404, { detail: 'Page not found.' })}></la-status>`;
      }
    };

    const drawer = () => (large()
      ? html`<ui-drawer class="la-drawer" variant="standard" open=${navPinned}
                        label=${strings.site_administration}><la-nav></la-nav></ui-drawer>`
      : html`<ui-drawer class="la-drawer-modal" open=${navModal}
                        label=${strings.site_administration}
                        @close=${() => navModal.set(false)}>
               <a class="la-brand la-brand-drawer" href=${site.root}>
                 <span class="la-brand-mark"><ui-icon name="bolt"></ui-icon></span><span>${site.header}</span>
               </a>
               <la-nav></la-nav>
             </ui-drawer>`);

    const windowFrame = () => html`
      <div class="la-window">
        <header class="la-topbar">
          <div class="la-topbar-start">
            <ui-icon-button icon="menu" label=${strings.site_administration}
                            aria-expanded=${() => String(large() ? navPinned() : navModal())}
                            @click=${toggleNav}></ui-icon-button>
            <a class="la-brand" href=${site.root}>
              <span class="la-brand-mark"><ui-icon name="bolt"></ui-icon></span><span>${site.header}</span>
            </a>
          </div>
          <la-search class="la-topbar-search" ref=${(el) => { searchEl = el; }}></la-search>
          <div class="la-topbar-end">
            ${() => (compact() ? null : html`
              <ui-tooltip text=${themeLabel} position="bottom">
                <ui-icon-button icon=${themeIcon} label=${() => `Switch to ${themeLabel().toLowerCase()}`}
                                @click=${toggleTheme}></ui-icon-button>
              </ui-tooltip>`)}
            <ui-menu placement="bottom-end" @select=${onAccount}>
              <ui-icon-button slot="anchor" class="la-account-button"
                              label=${() => session().user?.full_name || 'Account'}>
                <ui-avatar name=${() => session().user?.full_name || ''} size="32px"></ui-avatar>
              </ui-icon-button>
              <div class="la-account" role="presentation">
                <ui-avatar name=${() => session().user?.full_name || ''} size="40px"></ui-avatar>
                <div>
                  <div class="la-account-name">${() => session().user?.full_name || ''}</div>
                  <div class="la-account-user">${() => session().user?.username || ''}</div>
                </div>
              </div>
              <ui-divider></ui-divider>
              ${() => (compact()
                ? html`<ui-menu-item value="theme" icon=${themeIcon}>${themeLabel}</ui-menu-item>` : null)}
              ${() => (adminSettings()
                ? html`<ui-menu-item value="settings" icon="settings">${strings.settings}</ui-menu-item>` : null)}
              ${() => (session().user?.can_change_password
                ? html`<ui-menu-item value="password" icon="key">${strings.change_password}</ui-menu-item>` : null)}
              ${site.site_url
                ? html`<ui-menu-item value="site" icon="open-in-new">${strings.view_site}</ui-menu-item>` : null}
              <ui-menu-item value="logout" icon="logout">${strings.log_out}</ui-menu-item>
            </ui-menu>
          </div>
        </header>
        <div class="la-body">
          ${drawer}
          <main id="la-main" class="la-pane" tabindex="-1" @scroll.capture=${onPaneScroll}>
            ${() => [keyed(view().key, page())]}
          </main>
        </div>
      </div>`;

    return html`
      ${() => (allowed() ? windowFrame() : html`<la-login></la-login>`)}
      <ui-dialog open=${() => leave() !== null} label=${strings.are_you_sure}
                 @close=${() => answer(false)}>
        <span slot="headline">Discard unsaved changes?</span>
        You have changes on this page that are not saved.
        <ui-button slot="actions" variant="text" @click=${() => answer(false)}>Keep editing</ui-button>
        <ui-button slot="actions" variant="text" @click=${() => answer(true)}>Discard</ui-button>
      </ui-dialog>
      <div class="la-visually-hidden" aria-live="polite" role="status">${announce}</div>`;
  },
});

// ---------------------------------------------------------------- pane header

/**
 * The header of a pane: an optional back control, the title with supporting
 * text, and trailing actions. `back` is `{ href, label }`.
 */
export function paneHead({ back = null, title, supporting = null, actions = null }) {
  return html`
    <header class="la-pane-head">
      ${back ? html`
        <ui-tooltip text=${back.label} position="bottom">
          <ui-icon-button icon="arrow-back" label=${back.label}
                          @click=${() => navigate(back.href)}></ui-icon-button>
        </ui-tooltip>` : null}
      <div class="la-pane-titles">
        <h1>${title}</h1>
        ${supporting ? html`<p>${supporting}</p>` : null}
      </div>
      ${actions ? html`<div class="la-pane-actions">${actions}</div>` : null}
    </header>`;
}

export { t };
