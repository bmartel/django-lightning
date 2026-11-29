// The home page: what happened lately, the charts the project pinned here, and
// every model the user may open with its row count. The app index is the same
// page narrowed to one app.

import {
  define, html, computed, each, session, site, strings, t, api, resource, setTitle, ago, navigate,
} from '../lib.js';
import { paneHead, modelIcon } from '../shell.js';
import '../chart.js';

const ACTION_ICON = { add: 'add', change: 'edit', delete: 'delete' };
const count = new Intl.NumberFormat(document.documentElement.lang || 'en');

define('la-dashboard', {
  shadow: false,
  props: { info: null },
  setup({ info }) {
    const only = info()?.app || null;
    const apps = computed(() => session().apps.filter((a) => !only || a.app_label === only));
    const heading = computed(() => (only ? (apps()[0]?.name || only) : site.index_title));
    setTitle(only ? heading() : strings.site_administration);
    // Counts and charts may come from the admin's cache. "Refresh" asks the
    // server to compute them again for this user.
    let force = false;
    const overview = resource((abort) => {
      const query = force ? 'refresh=1' : '';
      force = false;
      return api('index/', { query, signal: abort }).then((r) => r.data);
    });
    const data = overview.data;
    const refresh = () => { force = true; overview.reload(); };
    const age = () => (data()?.cache?.hit ? `Updated ${ago(data().cache.at)}` : '');

    // One model: its name, its row count, and "add" as a separate action.
    const tile = (m) => {
      const key = () => `${m().app_label}/${m().model_name}`;
      const total = () => data()?.counts?.[key()];
      const addLabel = () => t('add_name', { name: m().singular.toLowerCase() });
      return html`
        <li class="la-tile">
          <ui-card variant="outlined">
            <a class="la-tile-link" href=${() => m().url || m().add_url}>
              <span class="la-row-icon"><ui-icon name=${() => modelIcon(m())}></ui-icon></span>
              <span class="la-tile-label">${() => m().name}</span>
              <span class="la-tile-value">${() => {
                if (!data()) return html`<ui-skeleton width="28px"></ui-skeleton>`;
                return typeof total() === 'number' ? count.format(total()) : '';
              }}</span>
            </a>
            ${() => (m().add_url ? html`
              <ui-tooltip class="la-tile-add" text=${addLabel} position="left">
                <ui-icon-button icon="add" label=${addLabel}
                                @click=${() => navigate(m().add_url)}></ui-icon-button>
              </ui-tooltip>` : null)}
          </ui-card>
        </li>`;
    };

    const recent = () => {
      if (!data()) {
        return html`<div class="la-recent-wait" aria-busy="true">
          <ui-skeleton width="80%"></ui-skeleton><ui-skeleton width="60%"></ui-skeleton>
          <ui-skeleton width="70%"></ui-skeleton></div>`;
      }
      const rows = data().recent || [];
      if (!rows.length) return html`<p class="la-chart-empty">${strings.none_available}</p>`;
      return html`
        <ui-list label=${strings.my_actions}>
          ${rows.map((row) => html`
            <ui-list-item href=${row.url || ''} headline=${row.object}
                          supporting=${`${row.model} · ${ago(row.time)}`}>
              <span slot="leading" class="la-row-icon la-row-icon-plain">
                <ui-icon name=${ACTION_ICON[row.action]} label=${strings[`action_${row.action}`]}></ui-icon>
              </span>
            </ui-list-item>`)}
        </ui-list>`;
    };

    const activityNote = () => (data()?.activity?.scope === 'all' ? 'Everyone' : strings.my_actions);

    return html`
      ${paneHead({
        back: only ? { href: site.root, label: strings.home } : null,
        title: heading,
        supporting: only ? null : html`${strings.welcome} ${() => session().user?.name || ''}`,
        actions: html`
          <span class="la-dash-age" aria-live="polite">${age}</span>
          <ui-tooltip text=${() => (age() ? `Refresh · ${age()}` : 'Refresh')} position="bottom">
            <ui-icon-button icon="refresh" label="Refresh" disabled=${overview.loading}
                            @click=${refresh}></ui-icon-button>
          </ui-tooltip>`,
      })}
      <div class="la-pane-body la-pane-pad">
        ${() => (overview.error() ? html`
          <ui-alert class="la-dash-alert" severity="error" role="alert">${overview.error().message}
            <ui-button slot="action" variant="text" @click=${overview.reload}>Retry</ui-button>
          </ui-alert>` : null)}
        <div class=${only ? 'la-dash' : 'la-dash la-dash-two'}>
          <div class="la-dash-main">
            ${() => (!only && data()?.charts?.length ? html`
              <section class="la-dash-charts" aria-label="Charts">
                ${data().charts.map((chart) => html`
                  <la-chart-card spec=${chart} href=${chart.url}></la-chart-card>`)}
              </section>` : null)}
            ${() => (apps().length ? null : html`<ui-alert severity="info">${strings.no_permission}</ui-alert>`)}
            ${each(apps, (app) => html`
              <section class="la-dash-app" aria-labelledby=${() => `la-app-${app().app_label}`}>
                <h2 id=${() => `la-app-${app().app_label}`}>
                  ${only ? html`${() => app().name}` : html`<a href=${() => app().url}>${() => app().name}</a>`}
                </h2>
                <ul class="la-tiles" aria-label=${() => t('models_in_app', { name: app().name })}>
                  ${each(() => app().models, tile, (m) => m.model_name)}
                </ul>
              </section>`, (app) => app.app_label)}
          </div>
          ${only ? null : html`
            <aside class="la-dash-side" aria-label=${strings.recent_actions}>
              <la-chart-card spec=${() => data()?.activity || null} supporting=${activityNote}></la-chart-card>
              <ui-card variant="outlined" class="la-recent-card">
                <header class="la-chart-head">
                  <div class="la-chart-titles"><h3>${strings.recent_actions}</h3><p>${strings.my_actions}</p></div>
                </header>
                ${recent}
              </ui-card>
            </aside>`}
        </div>
      </div>`;
  },
});
