// The list page of a model: search, filters, sorting, paging, bulk actions and
// `list_editable` cells. Every control changes the query string; the server
// (the ModelAdmin's own changelist) answers with the rows to show.

import {
  define, html, signal, computed, effect, each, untrack,
  site, strings, t, api, resource, route, params, setQuery, notify, rich, plainText,
  setTitle, debounce, ApiError,
} from '../lib.js';
import { createFormContext, fieldView } from '../fields.js';
import { objectTree } from './object.js';
import { paneHead } from '../shell.js';
import '../chart.js';

const capitalize = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);
const prefKey = (m, what) => `lightning-admin:${what}:${m.app}.${m.model}`;
const loadPref = (key, fallback) => {
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
};

define('la-changelist', {
  shadow: false,
  props: { info: null },
  setup({ info }) {
    const m = info();
    const here = `${site.root}${m.app}/${m.model}/`;
    const endpoint = `m/${m.app}/${m.model}/`;
    setTitle(m.info.name);

    let last = null;
    const res = resource(async (abort) => {
      const r = route();
      // Leaving the page changes the route before this element goes away.
      if (r.path !== here) return last;
      const { ok, status, data } = await api(endpoint, { query: r.query, signal: abort });
      if (!ok) throw new ApiError(status, data);
      notify(data.messages);
      last = data;
      return data;
    });
    const data = res.data;

    // ---- rows -----------------------------------------------------------
    // Ids carry the load number so a reload re-renders cells whose row kept
    // its key but changed its content.
    let load = 0;
    const version = computed(() => { data(); return ++load; });
    const pkOf = (rid) => rid.slice(rid.indexOf(':') + 1);
    const rowId = (row) => row._rid;
    const rows = computed(() => {
      const v = version();
      return (data()?.rows || []).map((row) => {
        const flat = { _rid: `${v}:${row.pk}`, _row: row };
        for (const key in row.cells) flat[key] = plainText(row.cells[key]) || row.label;
        return flat;
      });
    });

    // ---- list_editable --------------------------------------------------
    const editErrors = signal(null);
    const edits = createFormContext(editErrors);
    const saving = signal(false);
    const cellContext = { ...edits, compact: true };

    const cell = (flat, col) => {
      const value = flat._row.cells[col.key];
      if (value && typeof value === 'object' && value.field) {
        return html`<div class="la-cell-field">${fieldView(value.field, cellContext)}</div>`;
      }
      const content = rich(value);
      if (col.link && flat._row.url) {
        return html`<a class="la-link" href=${flat._row.url}>${content === '' ? flat._row.label : content}</a>`;
      }
      return content;
    };

    const columns = computed(() => (data()?.columns || []).map((c) => ({
      key: c.key,
      label: capitalize(c.label),
      sortable: c.sortable,
      link: c.link,
      render: cell,
    })));

    const saveEdits = async () => {
      const d = data();
      if (!d?.editable || saving()) return;
      saving.set(true);
      const body = new FormData();
      for (const h of d.editable.management) body.append(h.name, h.value);
      for (const row of d.rows) for (const h of row.hidden || []) body.append(h.name, h.value);
      edits.collect(body);
      body.append('_save', '1');
      try {
        const r = await api(endpoint, { method: 'POST', body, query: route().query });
        notify(r.data.messages);
        if (r.ok) { editErrors.set(null); res.reload(); }
        else editErrors.set(r.data.errors);
      } catch (err) {
        notify([{ level: 'error', text: err.message }]);
      } finally {
        saving.set(false);
      }
    };

    // ---- query string ---------------------------------------------------
    const change = (mutate, opts) => {
      const next = new URLSearchParams(untrack(params));
      mutate(next);
      setQuery(next.toString(), opts);
    };
    const sorted = computed(() => (data()?.columns || []).find((c) => c.sorted && c.priority === 1));
    const onSort = (e) => {
      const col = (data()?.columns || []).find((c) => c.key === e.detail.key);
      change((q) => {
        q.delete('p');
        if (!col || e.detail.dir === 'none') q.delete('o');
        else q.set('o', `${e.detail.dir === 'desc' ? '-' : ''}${col.index}`);
      });
    };
    const onPage = (e) => change((q) => {
      if (e.detail.page > 1) q.set('p', String(e.detail.page)); else q.delete('p');
      q.delete('all');
    });
    const search = (value, opts) => change((q) => {
      if (value) q.set('q', value); else q.delete('q');
      q.delete('p');
    }, opts);
    const liveSearch = debounce((value) => search(value, { replace: true }), 320);

    // ---- selection and actions ------------------------------------------
    const selected = signal([]);
    const across = signal(false);
    effect(() => { version(); untrack(() => { selected.set([]); across.set(false); }); });
    const confirm = signal(null); // { action, body, info } for "delete selected"
    const running = signal(false);

    const actionBody = (name) => {
      const body = new FormData();
      body.append('action', name);
      body.append('index', '0');
      body.append('select_across', across() ? '1' : '0');
      for (const rid of selected()) body.append('_selected_action', pkOf(rid));
      return body;
    };
    const send = async (body) => {
      running.set(true);
      try {
        const r = await api(endpoint, { method: 'POST', body, query: route().query });
        if (r.data.confirm) return r.data.confirm;
        notify(r.data.messages);
        if (!r.data.downloaded) res.reload();
      } catch (err) {
        notify([{ level: 'error', text: err.message }]);
      } finally {
        running.set(false);
      }
      return null;
    };
    const runAction = async (name) => {
      const body = actionBody(name);
      const ask = await send(body);
      if (ask) confirm.set({ name, info: ask });
    };
    const confirmAction = async () => {
      const pending = confirm();
      confirm.set(null);
      const body = actionBody(pending.name);
      body.append('post', 'yes');
      await send(body);
    };

    // ---- display preferences --------------------------------------------
    const density = signal(loadPref(prefKey(m, 'density'), 'standard'));
    const hidden = signal(loadPref(prefKey(m, 'hidden'), []));
    const remember = (what, sig) => (value) => {
      sig.set(value);
      localStorage.setItem(prefKey(m, what), JSON.stringify(value));
    };

    // ---- insights -------------------------------------------------------
    // Charts over the rows this list shows. Nothing is computed until the
    // panel is opened; after that it follows the filters and the search.
    const insightsOpen = signal(loadPref(prefKey(m, 'insights'), false));
    let lastCharts = null;
    const insights = resource(async (abort) => {
      const r = route();
      if (!insightsOpen() || r.path !== here) return lastCharts;
      const { ok, data: body } = await api(`${endpoint}charts/`, { query: r.query, signal: abort });
      lastCharts = ok ? body.charts : [];
      return lastCharts;
    });
    // The panel is rebuilt only when it opens or the number of charts changes;
    // new numbers for the same charts flow into the existing canvases.
    const hasCharts = computed(() => !!data()?.charts);
    const chartCount = computed(() => (insights.data() ? insights.data().length : -1));
    const insightsPanel = () => {
      if (!insightsOpen() || !hasCharts()) return null;
      const n = chartCount();
      if (n < 0) {
        return html`<div class="la-insights" aria-busy="true">
          <ui-skeleton variant="rectangular" height="240px"></ui-skeleton></div>`;
      }
      return html`
        <section class="la-insights" aria-label="Insights">
          ${Array.from({ length: n }, (_, i) => html`
            <la-chart-card spec=${() => insights.data()?.[i] || null}
                           busy=${insights.loading}></la-chart-card>`)}
        </section>`;
    };

    // ---- pieces ---------------------------------------------------------
    // One `list_filter`: a filter chip that opens its choices.
    const filterChip = (spec) => {
      const active = spec.choices.findIndex((c) => c.selected) > 0;
      const current = spec.choices.find((c) => c.selected);
      return html`
        <ui-menu @select=${(e) => setQuery(e.detail.value)}>
          <ui-chip slot="anchor" variant="filter" selected=${active}
                   @change=${(e) => { e.stopPropagation(); e.currentTarget.selected = active; }}>
            <span class="la-chip-label">
              ${active ? `${capitalize(spec.title)}: ${current.label}` : capitalize(spec.title)}
              <ui-icon name="arrow-drop-down" size="18px"></ui-icon>
            </span>
          </ui-chip>
          ${spec.choices.map((c) => html`
            <ui-menu-item value=${c.query} icon=${c.selected ? 'check' : 'check-box-blank'}
                          aria-current=${c.selected ? 'true' : null}>${c.label}</ui-menu-item>`)}
        </ui-menu>`;
    };

    const filterBar = () => {
      const d = data();
      if (!d || (!d.filters.length && !d.date_hierarchy)) return null;
      return html`
        <div class="la-filters" role="group" aria-label=${strings.filter}>
          ${d.filters.map(filterChip)}
          ${d.has_active_filters ? html`
            <ui-button class="la-filters-clear" variant="text" @click=${() => setQuery(d.clear_filters_query)}>
              ${strings.clear_filters}
            </ui-button>` : null}
          ${d.date_hierarchy ? html`
            ${d.filters.length ? html`<ui-divider orientation="vertical"></ui-divider>` : null}
            ${d.date_hierarchy.back ? html`
              <ui-chip icon="arrow-back" @click=${() => setQuery(d.date_hierarchy.back.query)}>
                ${d.date_hierarchy.back.label}</ui-chip>` : null}
            ${d.date_hierarchy.choices.map((c) => html`
              <ui-chip variant="suggestion" @click=${() => setQuery(c.query)}>${c.label}</ui-chip>`)}` : null}
        </div>`;
    };

    const summary = () => {
      const d = data();
      if (!d) return '';
      const total = d.full_count != null && d.full_count !== d.count ? ` (${d.full_count.toLocaleString()} ${strings.total})` : '';
      return `${d.count.toLocaleString()} ${d.count === 1 ? d.singular.toLowerCase() : d.name.toLowerCase()}${total}`;
    };

    const picking = computed(() => selected().length > 0);
    const clearSelection = () => { selected.set([]); across.set(false); };

    // While rows are selected the table toolbar becomes the contextual bar:
    // the count and the actions replace search and filters.
    const selectionHeadline = () => {
      const d = data();
      const n = selected().length;
      const wholePage = d && n === d.rows.length && d.count > d.rows.length;
      return html`
        <div slot="headline" class="la-selection">
          <ui-icon-button icon="close" label=${strings.clear_selection} @click=${clearSelection}></ui-icon-button>
          <span class="la-selection-count" aria-live="polite">${across()
            ? t('selected_count', { sel: d.count, cnt: d.count })
            : t('selected_count', { sel: n, cnt: d?.rows.length || n })}</span>
          ${wholePage && !across() ? html`
            <ui-button variant="text" @click=${() => across.set(true)}>
              ${t('select_all', { total_count: d.count, module_name: d.name.toLowerCase() })}
            </ui-button>` : null}
        </div>`;
    };
    const selectionActions = () => (data()?.actions || []).map((a) => html`
      <ui-button slot="actions" variant="text" class=${a.name === 'delete_selected' ? 'la-danger' : ''}
                 disabled=${running} @click=${() => runAction(a.name)}>
        ${a.name === 'delete_selected' ? html`<ui-icon slot="icon" name="delete"></ui-icon>` : null}
        ${capitalize(a.label.replace('%(verbose_name_plural)s', data().name.toLowerCase()))}
      </ui-button>`);

    const searchBar = () => (data()?.search.enabled ? html`
      <ui-search slot="headline" class="la-list-search"
                 label=${`${strings.search} ${m.info.name.toLowerCase()}`}
                 value=${() => params().get('q') || ''}
                 title=${() => data()?.search.help || ''}
                 @input=${(e) => { e.stopPropagation(); if (typeof e.detail?.value === 'string') liveSearch(e.detail.value); }}
                 @change=${(e) => e.stopPropagation()}
                 @submit=${(e) => search(e.detail.value)}
                 @clear=${() => search('')}></ui-search>` : null);

    const showAll = () => data()?.can_show_all && !data().show_all;

    return html`
      ${paneHead({
        title: m.info.name,
        supporting: html`<span aria-live="polite">${summary}</span>`,
        actions: html`
          ${() => (hasCharts() ? html`
            <ui-tooltip text="Insights" position="bottom">
              <ui-icon-button icon="insights" label="Insights" toggle selected=${insightsOpen}
                              @change=${(e) => { e.stopPropagation(); remember('insights', insightsOpen)(!!e.detail.selected); }}>
              </ui-icon-button>
            </ui-tooltip>` : null)}
          ${() => (data()?.perms.add ? html`
          <ui-button variant="filled" href=${data().add_url}>
            <ui-icon slot="icon" name="add"></ui-icon>${t('add_name', { name: m.info.singular.toLowerCase() })}
          </ui-button>` : null)}`,
      })}
      ${() => (res.error() && !data() ? html`<la-status error=${res.error} @retry=${res.reload}></la-status>` : html`
        <div class="la-pane-body la-list-body">
          ${filterBar}
          ${insightsPanel}
          ${() => (res.error() ? html`
            <ui-alert class="la-list-alert" severity="error" role="alert">${res.error().message}
              <ui-button slot="action" variant="text" @click=${() => setQuery('')}>${strings.clear_filters}</ui-button>
            </ui-alert>` : null)}
          ${() => (editErrors()?.non_field?.length
            ? html`<ui-alert class="la-list-alert" severity="error" role="alert">${editErrors().non_field.join(' ')}</ui-alert>` : null)}
          <div class="la-table-wrap">
            <ui-table class="la-table" label=${m.info.name} variant="standard" sticky-header
                      columns=${columns} rows=${rows} get-row-id=${() => rowId}
                      selectable=${() => (data()?.actions.length ? 'multiple' : 'none')}
                      selected=${selected}
                      sort-mode="server" pagination-mode="server"
                      sort-by=${() => sorted()?.key || ''}
                      sort-dir=${() => (sorted() && !sorted().ascending ? 'desc' : 'asc')}
                      page=${() => data()?.page || 1}
                      page-size=${() => (data()?.show_all ? 0 : data()?.per_page || 0)}
                      page-size-options=${() => [data()?.per_page || 100]}
                      row-count=${() => data()?.count || 0}
                      loading=${res.loading}
                      density=${density} hidden-columns=${hidden}
                      column-menu=${() => !picking()} density-menu=${() => !picking()}
                      csv-export=${() => !picking()}
                      csv-file-name=${`${m.model}.csv`}
                      empty-text=${strings.none_available}
                      @change=${(e) => { if (e.target.localName === 'ui-table' && Array.isArray(e.detail?.selected)) selected.set(e.detail.selected); }}
                      @sort=${onSort} @page=${onPage}
                      @density=${(e) => remember('density', density)(e.detail.density)}
                      @column-visibility=${(e) => remember('hidden', hidden)(e.detail.hidden)}>
              ${() => (picking() ? selectionHeadline() : searchBar())}
              ${() => (picking() ? selectionActions() : null)}
            </ui-table>
          </div>
        </div>
        ${() => (showAll() || data()?.editable ? html`
          <footer class="la-pane-foot">
            ${showAll() ? html`
              <ui-button variant="text" @click=${() => change((q) => { q.set('all', ''); q.delete('p'); })}>
                ${strings.show_all}</ui-button>` : null}
            <span class="la-grow"></span>
            ${data()?.editable ? html`
              <ui-button variant="filled" disabled=${saving} @click=${saveEdits}>${strings.save}</ui-button>` : null}
          </footer>` : null)}`)}

      <ui-dialog open=${() => confirm() !== null} label=${strings.are_you_sure}
                 @close=${() => confirm.set(null)}>
        <span slot="headline">${strings.are_you_sure}</span>
        ${() => {
          const c = confirm();
          if (!c) return null;
          const blocked = c.info.perms_lacking.length || c.info.protected.length;
          return html`
            <div class="la-confirm">
              <p>${t('delete_selected_confirm', { objects_name: (data()?.name || '').toLowerCase() })}</p>
              <div class="la-chips">${c.info.model_count.map(([name, count]) => html`
                <ui-chip>${capitalize(name)}: ${count}</ui-chip>`)}</div>
              ${blocked ? html`<ui-alert severity="error">${strings.no_permission}</ui-alert>` : null}
              ${objectTree(c.info.protected.length ? c.info.protected : c.info.objects)}
            </div>`;
        }}
        <ui-button slot="actions" variant="text" @click=${() => confirm.set(null)}>${strings.confirm_no}</ui-button>
        ${() => (confirm() && !(confirm().info.perms_lacking.length || confirm().info.protected.length) ? html`
          <ui-button slot="actions" variant="text" class="la-danger" @click=${confirmAction}>
            ${strings.confirm_yes}</ui-button>` : null)}
      </ui-dialog>`;
  },
});
