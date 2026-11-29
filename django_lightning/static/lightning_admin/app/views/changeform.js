// The add / change page of one object: sections, inline formsets and the docked
// action area. Saving posts the same field names the stock admin form would, to
// the same ModelAdmin view, and shows whatever that view answers.

import {
  define, html, signal, computed, effect, each, untrack,
  strings, t, api, resource, route, navigate, notify, safeHtml, setTitle,
  url, dirty, ApiError,
} from '../lib.js';
import { createFormContext, rowContext, fieldView, prepopulate } from '../fields.js';
import { paneHead } from '../shell.js';

const PLACEHOLDER = '__prefix__';
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

/** Rewrite "members-3-user" as "members-__prefix__-user" so a row can move. */
function generalize(form, prefix) {
  const exact = `${form.prefix}-`;
  const general = `${prefix}-${PLACEHOLDER}-`;
  const fix = (name) => (name && name.startsWith(exact) ? general + name.slice(exact.length) : name);
  return {
    ...form,
    fields: form.fields.map((f) => ({ ...f, name: fix(f.name), clear_name: fix(f.clear_name) })),
    hidden: form.hidden.map((h) => ({ ...h, name: fix(h.name) })),
    delete_name: fix(form.delete_name),
  };
}

function inlineView(inline, ctx, errors, id) {
  let uid = 0;
  const row = (form) => ({ uid: uid++, form: generalize(form, inline.prefix), deleted: signal(false) });
  const rows = signal(inline.forms.map(row));
  const fixed = inline.management.filter((h) => !h.name.endsWith('-TOTAL_FORMS'));
  const totalName = `${inline.prefix}-TOTAL_FORMS`;
  const full = computed(() => inline.max_num != null && rows().length >= inline.max_num);

  const add = () => {
    if (!inline.template || full()) return;
    rows.set([...rows(), row(JSON.parse(JSON.stringify(inline.template)))]);
    ctx.touch();
  };

  const rowView = (item, index) => {
    const r = item();
    const resolve = (raw) => (raw ? raw.replace(PLACEHOLDER, String(index())) : raw);
    const local = rowContext(ctx, resolve);
    const formPrefix = () => `${inline.prefix}-${index()}`;
    const formErrors = () => (errors()?.forms?.[formPrefix()] || []).join(' ');
    const fields = r.form.fields.map((f) => fieldView(f, local));
    if (r.form.original == null) prepopulate(local, inline.prepopulated, resolve);
    const existing = r.form.original != null;
    return html`
      <li class=${() => (r.deleted() ? 'la-inline-row la-inline-deleted' : 'la-inline-row')}>
        ${r.form.hidden.map((h) => html`<input type="hidden" name=${() => resolve(h.name)} value=${h.value}>`)}
        ${() => (r.deleted() && r.form.delete_name
          ? html`<input type="hidden" name=${() => resolve(r.form.delete_name)} value="on">` : null)}
        <div class="la-inline-head">
          <span class="la-inline-title">
            ${existing
              ? (r.form.change_url
                ? html`<a class="la-link" href=${r.form.change_url}>${r.form.original}</a>`
                : r.form.original)
              : html`${inline.singular} ${() => index() + 1}`}
          </span>
          ${existing
            ? (r.form.delete_name ? html`
                <ui-tooltip text=${() => (r.deleted() ? 'Keep' : strings.delete)} position="left">
                  <ui-icon-button icon=${() => (r.deleted() ? 'undo' : 'delete')}
                                  label=${() => `${r.deleted() ? 'Keep' : strings.delete} ${r.form.original}`}
                                  @click=${() => { r.deleted.set(!r.deleted()); ctx.touch(); }}>
                  </ui-icon-button>
                </ui-tooltip>` : null)
            : html`
                <ui-tooltip text=${strings.remove} position="left">
                  <ui-icon-button icon="close" label=${`${strings.remove} ${inline.singular}`}
                                  @click=${() => { rows.set(rows().filter((x) => x !== r)); ctx.touch(); }}>
                  </ui-icon-button>
                </ui-tooltip>`}
        </div>
        <div class=${`la-inline-fields la-inline-${inline.layout}`} ?inert=${r.deleted}>${fields}</div>
        ${() => (formErrors() ? html`<div class="la-error" role="alert">${formErrors}</div>` : null)}
      </li>`;
  };

  return html`
    <section class="la-section la-inline" id=${id} aria-labelledby=${`${id}-title`}>
      <header class="la-section-head">
        <h2 id=${`${id}-title`}>${inline.name}</h2>
      </header>
      ${fixed.map((h) => html`<input type="hidden" name=${h.name} value=${h.value}>`)}
      <input type="hidden" name=${totalName} value=${() => String(rows().length)}>
      ${() => {
        const list = [...inline.errors, ...(errors()?.formsets?.[inline.prefix] || [])];
        return list.length ? html`<ui-alert severity="error" role="alert">${list.join(' ')}</ui-alert>` : null;
      }}
      <ul class="la-inline-rows">${each(rows, rowView, (r) => r.uid)}</ul>
      ${() => (rows().length || inline.template ? null : html`<p class="la-empty">${strings.none_available}</p>`)}
      ${inline.template ? html`
        <ui-button class="la-inline-add" variant="tonal" disabled=${full} @click=${add}>
          <ui-icon slot="icon" name="add"></ui-icon>${t('add_row', { verbose_name: inline.singular.toLowerCase() })}
        </ui-button>` : null}
    </section>`;
}

define('la-changeform', {
  shadow: false,
  props: { info: null },
  setup({ info }) {
    const m = info();
    const here = untrack(route).path;
    const endpoint = m.password
      ? `m/${m.app}/${m.model}/${m.id}/password/`
      : m.id ? `m/${m.app}/${m.model}/${m.id}/change/` : `m/${m.app}/${m.model}/add/`;
    // `_changelist_filters` rides along so saving returns to the filtered list.
    const query = untrack(route).query;
    const errors = signal(null);
    const busy = signal(false);
    const ctx = createFormContext(errors);
    let form = null;
    let alertEl = null;

    const res = resource(async (abort) => {
      const { ok, status, data } = await api(endpoint, { query, signal: abort });
      if (!ok) { notify(data.messages); throw new ApiError(status, data); }
      notify(data.messages);
      return data;
    });
    const data = res.data;

    effect(() => {
      const d = data();
      if (d) setTitle(d.object || d.title, m.info.name);
    });

    const save = async (mode) => {
      if (busy() || !form) return;
      busy.set(true);
      const body = ctx.collect(new FormData(form));
      body.append(mode, '1');
      try {
        const r = await api(endpoint, { method: 'POST', body, query });
        notify(r.data.messages);
        if (r.ok) {
          errors.set(null);
          dirty.set(false);
          const target = new URL(r.data.redirect, location.href);
          if (target.pathname === here) res.reload();
          await navigate(target.pathname + target.search, { force: true });
        } else if (r.data.errors) {
          errors.set(r.data.errors);
          queueMicrotask(() => { alertEl?.scrollIntoView({ block: 'start' }); alertEl?.focus(); });
        } else {
          errors.set({ fields: {}, non_field: [r.data.detail || 'The form could not be saved.'] });
        }
      } catch (err) {
        if (err.status !== 401) errors.set({ fields: {}, non_field: [err.message] });
      } finally {
        busy.set(false);
      }
    };

    // Enter in a single-line field saves; Ctrl/⌘+S saves and keeps the page open.
    const onKey = (e) => {
      if (e.key !== 'Enter' || e.shiftKey || e.isComposing || e.defaultPrevented) return;
      const path = e.composedPath();
      if (path.some((n) => n.classList?.contains('la-lookup'))) return;
      const field = path.find((n) => n.localName === 'ui-text-field');
      if (field && field.type !== 'textarea' && data()?.buttons.save) {
        e.preventDefault();
        save('_save');
      }
    };
    effect(() => {
      const onShortcut = (e) => {
        if (e.key !== 's' || !(e.metaKey || e.ctrlKey) || e.altKey) return;
        const buttons = data()?.buttons;
        if (!buttons?.save) return;
        e.preventDefault();
        save(buttons.save_continue ? '_continue' : '_save');
      };
      document.addEventListener('keydown', onShortcut);
      return () => document.removeEventListener('keydown', onShortcut);
    });

    const errorCount = computed(() => {
      const e = errors();
      if (!e) return 0;
      return Object.keys(e.fields || {}).length + Object.keys(e.forms || {}).length
        + Object.keys(e.formsets || {}).length + (e.non_field || []).length;
    });

    const lines = (fs) => html`
      <div class="la-fields">
        ${fs.lines.map((line) => html`
          <div class=${line.length > 1 ? `la-line la-cols-${Math.min(line.length, 3)}` : 'la-line'}>
            ${line.map((f) => fieldView(f, ctx))}
          </div>`)}
      </div>`;

    const fieldset = (fs, id) => {
      const description = fs.description ? safeHtml(fs.description, 'p', 'la-html') : null;
      if (!fs.collapsed) {
        return html`
          <section class="la-section" id=${id} aria-label=${fs.name || data().title}>
            ${fs.name || description ? html`
              <header class="la-section-head">
                ${fs.name ? html`<h2>${fs.name}</h2>` : null}${description}
              </header>` : null}
            ${lines(fs)}
          </section>`;
      }
      // A collapsed fieldset opens by itself when one of its fields is in error.
      const names = fs.lines.flat().map((f) => f.name);
      const expanded = signal(false);
      effect(() => {
        const failed = errors()?.fields || {};
        if (names.some((n) => failed[n])) expanded.set(true);
      });
      return html`
        <section class="la-section la-section-collapse" id=${id}>
          <ui-accordion>
            <ui-accordion-item value=${id} headline=${fs.name || strings.view} expanded=${expanded}
                               @ui-accordion-toggle=${(e) => expanded.set(!!e.detail.expanded)}>
              ${description ? html`<div class="la-section-head">${description}</div>` : null}
              ${lines(fs)}
            </ui-accordion-item>
          </ui-accordion>
        </section>`;
    };

    const jump = (id) => document.getElementById(id)?.scrollIntoView({
      behavior: reducedMotion.matches ? 'auto' : 'smooth', block: 'start',
    });

    const page = (d) => {
      const readOnly = !d.buttons.save && !d.buttons.save_continue && !d.buttons.save_add_another;
      const outline = [];
      const sections = d.fieldsets.map((fs, i) => {
        const id = `la-section-${i}`;
        if (fs.name) outline.push({ id, label: fs.name });
        return fieldset(fs, id);
      });
      const inlines = d.inlines.map((inline) => {
        const id = `la-inline-${inline.prefix}`;
        outline.push({ id, label: inline.name });
        return inlineView(inline, ctx, errors, id);
      });
      if (d.add) prepopulate(ctx, d.prepopulated);
      const others = [
        d.buttons.save_add_another && ['_addanother', strings.save_add_another],
        d.buttons.save_continue && ['_continue', strings.save_continue],
        d.buttons.save_as_new && ['_saveasnew', strings.save_as_new],
      ].filter(Boolean);
      const back = m.password
        ? { href: url.change(m, m.id), label: d.object }
        : { href: d.list_url, label: d.name };
      return html`
        ${paneHead({
          back,
          title: m.password ? d.title : (d.object || d.title),
          supporting: d.object && !m.password ? d.title : null,
          actions: html`
            ${d.history_url ? html`
              <ui-tooltip text=${strings.history} position="bottom">
                <ui-icon-button icon="history" label=${strings.history}
                                @click=${() => navigate(d.history_url)}></ui-icon-button>
              </ui-tooltip>` : null}
            ${d.view_on_site ? html`
              <ui-tooltip text=${strings.view_on_site} position="bottom">
                <ui-icon-button icon="open-in-new" label=${strings.view_on_site}
                                @click=${() => window.open(d.view_on_site, '_blank', 'noopener')}></ui-icon-button>
              </ui-tooltip>` : null}`,
        })}
        <div class="la-pane-body">
          <div class=${outline.length > 2 ? 'la-form-layout la-form-outlined' : 'la-form-layout'}>
            <form class="la-form" novalidate ref=${(el) => { form = el; }}
                  @submit=${(e) => e.preventDefault()} @keydown=${onKey}>
              ${() => (errorCount() ? html`
                <ui-alert class="la-form-alert" severity="error" role="alert" tabindex="-1"
                          ref=${(el) => { alertEl = el; }}>
                  ${errorCount() === 1 ? strings.fix_error : strings.fix_errors}
                  ${(errors().non_field || []).join(' ')}
                </ui-alert>` : null)}
              ${d.hidden.map((h) => html`<input type="hidden" name=${h.name} value=${h.value}>`)}
              ${sections}
              ${inlines}
            </form>
            ${outline.length > 2 ? html`
              <nav class="la-outline" aria-label="On this page">
                <h2>On this page</h2>
                ${outline.map((item) => html`
                  <button type="button" @click=${() => jump(item.id)}>${item.label}</button>`)}
              </nav>` : null}
          </div>
        </div>
        <footer class="la-pane-foot" role="group" aria-label=${strings.save}>
          ${d.buttons.delete ? html`
            <ui-button variant="text" class="la-danger" href=${url.remove(m, m.id)}>
              <ui-icon slot="icon" name="delete"></ui-icon>${strings.delete}</ui-button>` : null}
          <span class="la-grow"></span>
          ${readOnly ? html`<ui-button variant="text" href=${back.href}>${strings.close}</ui-button>` : null}
          ${others.map(([mode, label]) => html`
            <ui-button class="la-save-wide" variant="text" disabled=${busy} @click=${() => save(mode)}>${label}</ui-button>`)}
          ${d.buttons.save ? html`
            <ui-button class=${others.length ? 'la-save-wide' : ''} variant="filled" disabled=${busy}
                       @click=${() => save('_save')}>
              ${() => (busy() ? html`<ui-spinner slot="icon" size="18px" label=${strings.loading}></ui-spinner>` : null)}
              ${strings.save}
            </ui-button>` : null}
          ${d.buttons.save && others.length ? html`
            <ui-split-button class="la-save-narrow" variant="filled" disabled=${busy}
                             @click=${(e) => {
                               // The chevron opens the menu; only the leading segment saves.
                               if (e.composedPath().some((n) => n.getAttribute?.('part') === 'action')) save('_save');
                             }}
                             @select=${(e) => save(e.detail.value)}>
              ${strings.save}
              ${others.map(([mode, label]) => html`<ui-menu-item slot="menu" value=${mode}>${label}</ui-menu-item>`)}
            </ui-split-button>` : null}
        </footer>`;
    };

    return html`
      ${() => {
        if (res.error()) return html`<la-status error=${res.error} @retry=${res.reload}></la-status>`;
        const d = data();
        if (!d) {
          return html`
            <header class="la-pane-head" aria-busy="true"><ui-skeleton width="220px" height="28px"></ui-skeleton></header>
            <div class="la-pane-body"><div class="la-form-layout"><div class="la-form la-form-skeleton">
              <ui-skeleton variant="rectangular" height="56px"></ui-skeleton>
              <ui-skeleton variant="rectangular" height="56px"></ui-skeleton>
              <ui-skeleton variant="rectangular" height="56px"></ui-skeleton>
            </div></div></div>`;
        }
        return page(d);
      }}`;
  },
});
