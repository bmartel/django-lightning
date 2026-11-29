// Pages about one object: the delete confirmation and the change history.

import {
  define, html, strings, t, api, resource, navigate, notify, rich, setTitle,
  url, ApiError,
} from '../lib.js';
import { paneHead } from '../shell.js';

/** Nested lists of related objects, as the delete confirmation reports them. */
export function objectTree(items) {
  if (!items?.length) return null;
  return html`<ul class="la-tree">${items.map((item) => (Array.isArray(item)
    ? html`<li class="la-tree-nested">${objectTree(item)}</li>`
    : html`<li>${rich(item)}</li>`))}</ul>`;
}

const waiting = (m) => html`
  <header class="la-pane-head" aria-busy="true"><ui-skeleton width="220px" height="28px"></ui-skeleton></header>
  <div class="la-pane-body"><ui-progress label=${`${strings.loading} ${m.info.name}`}></ui-progress></div>`;

define('la-delete', {
  shadow: false,
  props: { info: null },
  setup({ info }) {
    const m = info();
    const endpoint = `m/${m.app}/${m.model}/${m.id}/delete/`;
    const busy = { now: false };
    setTitle(strings.delete, m.info.name);
    const res = resource(async (abort) => {
      const { ok, status, data } = await api(endpoint, { signal: abort });
      if (!ok) { notify(data.messages); throw new ApiError(status, data); }
      return data;
    });

    const remove = async () => {
      if (busy.now) return;
      busy.now = true;
      const body = new FormData();
      body.append('post', 'yes');
      try {
        const r = await api(endpoint, { method: 'POST', body });
        notify(r.data.messages);
        if (r.ok) navigate(r.data.redirect || url.list(m), { force: true });
        else res.reload();
      } catch (err) {
        notify([{ level: 'error', text: err.message }]);
      } finally {
        busy.now = false;
      }
    };

    return html`${() => {
      if (res.error()) return html`<la-status error=${res.error} @retry=${res.reload}></la-status>`;
      const d = res.data();
      if (!d) return waiting(m);
      const blocked = d.perms_lacking.length || d.protected.length;
      const names = { object_name: m.info.singular.toLowerCase(), escaped_object: d.object };
      const back = { href: url.change(m, m.id), label: d.object };
      return html`
        ${paneHead({ back, title: blocked ? d.title : strings.are_you_sure, supporting: d.object })}
        <div class="la-pane-body la-pane-pad">
          <div class="la-column">
            ${d.perms_lacking.length ? html`
              <ui-alert severity="error" role="alert">${t('delete_perms_lacking', names)}</ui-alert>
              <ul class="la-tree">${d.perms_lacking.map((p) => html`<li>${p}</li>`)}</ul>` : null}
            ${d.protected.length ? html`
              <ui-alert severity="error" role="alert">${t('delete_protected', names)}</ui-alert>
              ${objectTree(d.protected)}` : null}
            ${blocked ? null : html`
              <p class="la-lead">${t('delete_confirm', names)}</p>
              <section class="la-section">
                <header class="la-section-head"><h2>${strings.summary}</h2></header>
                <div class="la-chips">${d.model_count.map(([name, count]) => html`
                  <ui-chip>${name.charAt(0).toUpperCase() + name.slice(1)}: ${count}</ui-chip>`)}</div>
              </section>
              <section class="la-section">
                <header class="la-section-head"><h2>${strings.objects}</h2></header>
                ${objectTree(d.objects)}
              </section>`}
          </div>
        </div>
        <footer class="la-pane-foot">
          <span class="la-grow"></span>
          <ui-button variant="text" href=${back.href}>${strings.confirm_no}</ui-button>
          ${blocked ? null : html`
            <ui-button variant="filled" class="la-danger-filled" @click=${remove}>${strings.confirm_yes}</ui-button>`}
        </footer>`;
    }}`;
  },
});

const ACTION_ICON = { add: 'add', change: 'edit', delete: 'delete' };

define('la-history', {
  shadow: false,
  props: { info: null },
  setup({ info }) {
    const m = info();
    setTitle(strings.history, m.info.name);
    const res = resource(async (abort) => {
      const { ok, status, data } = await api(`m/${m.app}/${m.model}/${m.id}/history/`, { signal: abort });
      if (!ok) { notify(data.messages); throw new ApiError(status, data); }
      return data;
    });
    return html`${() => {
      if (res.error()) return html`<la-status error=${res.error} @retry=${res.reload}></la-status>`;
      const d = res.data();
      if (!d) return waiting(m);
      return html`
        ${paneHead({
          back: { href: url.change(m, m.id), label: d.object },
          title: strings.history,
          supporting: d.object,
        })}
        <div class="la-pane-body la-pane-pad">
          <div class="la-column">
            ${d.entries.length ? html`
              <ui-list class="la-history" label=${strings.history}>
                ${d.entries.map((entry) => html`
                  <ui-list-item headline=${entry.message || strings[`action_${entry.action}`]}
                                supporting=${`${entry.time_display} · ${entry.user}`}>
                    <span slot="leading" class="la-row-icon">
                      <ui-icon name=${ACTION_ICON[entry.action]} label=${strings[`action_${entry.action}`]}></ui-icon>
                    </span>
                  </ui-list-item>`)}
              </ui-list>` : html`<p class="la-empty">${strings.no_history}</p>`}
          </div>
        </div>`;
    }}`;
  },
});
