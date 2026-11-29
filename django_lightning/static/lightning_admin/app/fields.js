// Form fields: one Alacris control per Django widget.
//
// The server describes each field (see admin_ui/schema.py `field`). A control
// keeps its value in a signal and registers it with the form context; on save
// the form asks every registered control for its current values. Nothing is
// read back out of the DOM, so a row of an inline can be renumbered (its input
// names change) without losing what was typed.

import {
  html, signal, computed, effect, onCleanup, each,
  site, strings, api, rich, safeHtml, debounce, dirty, autoUpdate,
} from './lib.js';

// ---------------------------------------------------------------- form context

/**
 * `errors` is a signal holding the last validation result:
 * `{ fields: { inputName: [messages] }, forms: {}, formsets: {}, non_field: [] }`.
 */
export function createFormContext(errors, { trackDirty = true } = {}) {
  const entries = new Set();
  return {
    entries,
    /** Final input name for a described name (inline rows substitute their index). */
    name: (raw) => raw,
    error: (name) => (errors()?.fields?.[name] || []).join(' '),
    /** Register `{ name(), values(), value?, edited? }`; removed with the owning scope. */
    register(entry) {
      entries.add(entry);
      onCleanup(() => entries.delete(entry));
      return entry;
    },
    touch: () => { if (trackDirty) dirty.set(true); },
    /** Append every control's values to a FormData. */
    collect(data) {
      for (const entry of entries) {
        const name = entry.name();
        for (const value of entry.values()) data.append(name, value);
      }
      return data;
    },
    /** The registered entry for a final input name (prepopulated fields). */
    find(name) {
      for (const entry of entries) if (entry.name() === name) return entry;
      return null;
    },
  };
}

/** A context whose names are resolved for one row of an inline formset. */
export function rowContext(ctx, resolve) {
  return { ...ctx, name: resolve };
}

// ---------------------------------------------------------------- pieces

const isMarkup = (s) => /<[a-z][\s\S]*>/i.test(s || '');

function help(f) {
  if (!f.help) return null;
  return isMarkup(f.help)
    ? safeHtml(f.help, 'div', 'la-help la-html')
    : html`<div class="la-help">${f.help}</div>`;
}

const errorBlock = (error) => html`
  ${() => (error() ? html`<div class="la-error" role="alert">${error}</div>` : null)}`;

/**
 * Give the inner control of a label-less field its accessible name. The
 * component names its input from `label`; where a column header already shows
 * that text, the name is set on the input directly.
 */
const nameControl = (label) => (el) => requestAnimationFrame(() => {
  el.shadowRoot?.querySelector('input, textarea, [role="combobox"]')?.setAttribute('aria-label', label);
});

const optionLabel = (c) => {
  const label = /^-+$/.test(c.label) ? '—' : c.label;
  return c.group ? `${c.group} › ${label}` : label;
};

// ---------------------------------------------------------------- lookup

/**
 * A relation too large to list (or declared with `autocomplete_fields` /
 * `raw_id_fields`): type to search the related rows on the server.
 */
function lookupField(f, ctx, name, error) {
  const multiple = !!f.multiple;
  const labels = new Map((f.choices || []).map((c) => [String(c.value), c.label]));
  const selected = signal(multiple ? [...(f.value || [])].map(String) : (f.value ? [String(f.value)] : []));
  const labelOf = (v) => labels.get(v) ?? v;
  const text = signal(multiple ? '' : (selected()[0] ? labelOf(selected()[0]) : ''));
  const results = signal([]);
  const open = signal(false);
  const busy = signal(false);
  const related = f.related || {};
  const source = f.autocomplete ? 'autocomplete' : (related.registered && related.can_view ? 'changelist' : 'none');
  let controller = null;
  let panel = null;
  let field = null;

  ctx.register({
    name,
    values: () => {
      if (source === 'none' && !multiple) return [text().trim()];
      if (source === 'none') return [text().trim()];
      if (f.raw && multiple) return [selected().join(',')];
      return multiple ? selected() : [selected()[0] ?? ''];
    },
  });

  if (source === 'none') {
    // The related model is not in this admin: its key is typed by hand.
    text.set(multiple ? selected().join(',') : (selected()[0] ?? ''));
    return html`
      <ui-text-field variant="outlined" label=${f.label} value=${text}
                     required=${f.required} disabled=${f.disabled}
                     helper=${isMarkup(f.help) ? '' : f.help} error=${error}
                     autocomplete="off"
                     @input=${(e) => { if (typeof e.detail?.value === 'string') { text.set(e.detail.value); ctx.touch(); } }}>
        <ui-icon slot="leading" name="key"></ui-icon>
      </ui-text-field>
      ${isMarkup(f.help) ? help(f) : null}`;
  }

  const load = debounce(async (term) => {
    controller?.abort();
    controller = new AbortController();
    busy.set(true);
    try {
      let rows;
      if (source === 'autocomplete') {
        const q = new URLSearchParams({ ...f.autocomplete, term });
        const res = await fetch(`${site.root}autocomplete/?${q}`, {
          headers: { Accept: 'application/json' }, signal: controller.signal, credentials: 'same-origin',
        });
        rows = res.ok ? (await res.json()).results.map((r) => ({ value: String(r.id), label: r.text })) : [];
      } else {
        const q = new URLSearchParams({ q: term });
        if (related.to_field) q.set('_to_field', related.to_field);
        const { ok, data } = await api(`m/${related.app_label}/${related.model_name}/`, {
          query: q.toString(), signal: controller.signal,
        });
        rows = ok ? data.rows.map((r) => ({ value: String(r.to_field ?? r.pk), label: r.label })) : [];
      }
      results.set(rows);
      open.set(true);
    } catch (err) {
      if (err.name !== 'AbortError') results.set([]);
    }
    busy.set(false);
  }, 160);

  const pick = (row) => {
    labels.set(row.value, row.label);
    if (multiple) {
      if (!selected().includes(row.value)) selected.set([...selected(), row.value]);
      text.set('');
    } else {
      selected.set([row.value]);
      text.set(row.label);
      open.set(false);
    }
    ctx.touch();
    field?.focus();
  };
  const unpick = (value) => { selected.set(selected().filter((v) => v !== value)); ctx.touch(); };
  const close = () => {
    open.set(false);
    // Text that was typed but not chosen is not a value.
    if (!multiple) text.set(selected()[0] ? labelOf(selected()[0]) : '');
    else text.set('');
  };
  const onInput = (e) => {
    if (typeof e.detail?.value !== 'string') return;
    text.set(e.detail.value);
    if (!multiple && e.detail.value === '' && selected().length) { selected.set([]); ctx.touch(); }
    load(e.detail.value);
  };
  // The menu opens in the top layer, anchored to the field, so no scrolling
  // ancestor or docked action area can clip it.
  const showPanel = (el) => {
    panel = el;
    requestAnimationFrame(() => {
      if (!el.isConnected || !field) return;
      el.showPopover?.();
      const stop = autoUpdate(el, field, { placement: 'bottom-start', matchWidth: true, offset: 4 });
      const watch = new MutationObserver(() => { if (!el.isConnected) { stop?.(); watch.disconnect(); } });
      watch.observe(el.parentNode, { childList: true });
    });
  };
  const options = () => [...(panel?.querySelectorAll('button') || [])];
  const onFieldKey = (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (!open()) load(text());
      else options()[0]?.focus();
    } else if (e.key === 'Escape' && open()) {
      e.stopPropagation();
      close();
    } else if (e.key === 'Enter' && open() && results().length) {
      e.preventDefault();
      e.stopPropagation();
      pick(results()[0]);
    }
  };
  const onPanelKey = (e) => {
    const list = options();
    const i = list.indexOf(e.target.closest('button'));
    if (e.key === 'ArrowDown') { e.preventDefault(); list[Math.min(i + 1, list.length - 1)]?.focus(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); i <= 0 ? field?.focus() : list[i - 1].focus(); }
    else if (e.key === 'Escape') { e.stopPropagation(); close(); field?.focus(); }
  };
  const onFocusOut = (e) => {
    if (e.relatedTarget && e.currentTarget.contains(e.relatedTarget)) return;
    if (open() || text() !== (multiple ? '' : (selected()[0] ? labelOf(selected()[0]) : ''))) close();
  };

  return html`
    <div class="la-lookup" @focusout=${onFocusOut}>
      <ui-text-field variant="outlined" label=${f.label} value=${text}
                     required=${f.required} disabled=${f.disabled} autocomplete="off"
                     helper=${isMarkup(f.help) ? '' : f.help} error=${error}
                     ref=${(el) => { field = el; }}
                     @input=${onInput} @keydown=${onFieldKey}
                     @click=${() => { if (!open() && !f.disabled) load(text() && !multiple && selected().length ? '' : text()); }}>
        <ui-icon slot="leading" name="search"></ui-icon>
        ${() => (busy() ? html`<ui-spinner slot="trailing" size="20px" label=${strings.search}></ui-spinner>` : null)}
      </ui-text-field>
      ${() => (open() ? html`
        <div class="la-lookup-panel" popover="manual" ref=${showPanel} @keydown=${onPanelKey}>
          <div class="la-lookup-list" role="group" aria-label=${f.label}>
            ${() => (results().length ? null : html`<p>${strings.none_available}</p>`)}
            ${each(results, (row) => html`
              <button type="button" class="la-lookup-option"
                      aria-pressed=${() => String(selected().includes(row().value))}
                      @click=${() => pick(row())}>${() => row().label}</button>`, (r) => r.value)}
          </div>
        </div>` : null)}
      ${multiple ? html`
        <div class="la-chips" role="list" aria-label=${f.label}>
          ${each(selected, (value) => html`
            <span role="listitem">
              <ui-chip variant="input" dismissible @dismiss=${() => unpick(value())}>${() => labelOf(value())}</ui-chip>
            </span>`, (v) => v)}
        </div>` : null}
      ${isMarkup(f.help) ? help(f) : null}
    </div>`;
}

// ---------------------------------------------------------------- the field

/** Render one described field inside a form context. */
export function fieldView(f, ctx) {
  const name = () => ctx.name(f.name);
  const error = () => ctx.error(name());
  const plainHelp = isMarkup(f.help) ? '' : (f.help || '');
  const markupHelp = isMarkup(f.help) ? help(f) : null;
  const changed = (set) => (e) => { set(e); ctx.touch(); };
  const reg = (entry) => (f.disabled ? entry : ctx.register({ name, ...entry }));

  switch (f.widget) {
    case 'readonly':
      return html`
        <div class="la-readonly">
          <div class="la-label">${f.label}</div>
          <div class="la-readonly-value">${rich(f.display)}</div>
          ${help(f)}
        </div>`;

    case 'hidden': {
      const values = Array.isArray(f.value) ? f.value : [f.value ?? ''];
      return html`${values.map((v) => html`<input type="hidden" name=${name} value=${String(v)}>`)}`;
    }

    case 'password-hash':
      return html`
        <div class="la-readonly la-password">
          <div>
            <div class="la-label">${f.label}</div>
            ${f.note ? html`<div class="la-readonly-value">${f.note}</div>` : null}
            ${f.summary.length ? html`
              <dl class="la-summary">
                ${f.summary.map((row) => html`<div><dt>${row.label}</dt><dd>${row.value}</dd></div>`)}
              </dl>` : null}
          </div>
          <ui-button variant="tonal" href=${new URL('../password/', location.href).pathname}>
            ${f.button || strings.change_password}
          </ui-button>
        </div>`;

    case 'html':
      // A widget without a component: its own inputs sit in the form and are
      // submitted with it.
      return html`
        <div class="la-native">
          <div class="la-label">${f.label}</div>
          ${safeHtml(f.html, 'div', 'la-native-widget')}
          ${help(f)}${errorBlock(error)}
        </div>`;

    case 'checkbox': {
      const checked = signal(!!f.value);
      reg({ values: () => (checked() ? ['on'] : []), value: checked });
      const set = (on) => { checked.set(on); ctx.touch(); };
      const control = html`
        <ui-switch class="la-switch" label=${f.label} checked=${checked} disabled=${f.disabled}
                   @change=${(e) => { e.stopPropagation(); set(!!e.detail.checked); }}></ui-switch>`;
      if (ctx.compact) return control;
      // A list row: the text is the label, the switch is its trailing control.
      return html`
        <div class="la-switch-row">
          <div class="la-switch-text" @click=${() => { if (!f.disabled) set(!checked()); }}>
            <span class="la-switch-label">${f.label}</span>
            ${f.help ? (isMarkup(f.help) ? safeHtml(f.help, 'span', 'la-switch-help la-html')
              : html`<span class="la-switch-help">${f.help}</span>`) : null}
            ${errorBlock(error)}
          </div>
          ${control}
        </div>`;
    }

    case 'select': {
      const value = signal(String(f.value ?? ''));
      reg({ values: () => [value()], value });
      const choices = [...f.choices];
      if (f.empty_label && !choices.some((c) => c.value === '')) choices.unshift({ value: '', label: '—' });
      return html`
        <div class="la-control">
          <ui-select variant="outlined" label=${f.label} value=${value}
                     required=${f.required} disabled=${f.disabled}
                     @change=${changed((e) => { if (e.detail && 'value' in e.detail) value.set(String(e.detail.value)); })}>
            ${choices.map((c) => html`<ui-option value=${c.value}>${optionLabel(c)}</ui-option>`)}
          </ui-select>
          ${help(f)}${errorBlock(error)}
        </div>`;
    }

    case 'multiselect': {
      const value = signal((f.value || []).map(String));
      reg({ values: () => value(), value });
      const options = f.choices.map((c) => ({ value: c.value, label: optionLabel(c) }));
      return html`
        <div class="la-control">
          <ui-chip-field variant="outlined" multiple label=${f.label}
                         options=${options} value=${value}
                         helper=${plainHelp} error=${error}
                         required=${f.required} disabled=${f.disabled}
                         @change=${changed((e) => { if (Array.isArray(e.detail?.value)) value.set(e.detail.value.map(String)); })}>
          </ui-chip-field>
          ${markupHelp}
        </div>`;
    }

    case 'radio': {
      const value = signal(String(f.value ?? ''));
      reg({ values: () => (value() === '' ? [] : [value()]), value });
      return html`
        <div class="la-control" role="group" aria-label=${f.label}>
          <div class="la-label">${f.label}</div>
          <ui-radio-group label=${f.label} value=${value} disabled=${f.disabled}
                          @change=${changed((e) => { if (e.detail && 'value' in e.detail) value.set(String(e.detail.value)); })}>
            ${f.choices.filter((c) => c.value !== '').map((c) => html`<ui-radio value=${c.value} label=${optionLabel(c)}></ui-radio>`)}
          </ui-radio-group>
          ${help(f)}${errorBlock(error)}
        </div>`;
    }

    case 'checkboxes': {
      const value = signal((f.value || []).map(String));
      reg({ values: () => value(), value });
      const toggle = (v, on) => value.set(on ? [...new Set([...value(), v])] : value().filter((x) => x !== v));
      return html`
        <div class="la-control" role="group" aria-label=${f.label}>
          <div class="la-label">${f.label}</div>
          <div class="la-checks">
            ${f.choices.map((c) => html`
              <ui-checkbox label=${optionLabel(c)} checked=${() => value().includes(c.value)}
                           disabled=${f.disabled}
                           @change=${changed((e) => toggle(c.value, !!e.detail.checked))}></ui-checkbox>`)}
          </div>
          ${help(f)}${errorBlock(error)}
        </div>`;
    }

    case 'date': {
      const value = signal(f.value || '');
      reg({ values: () => [value()], value });
      return html`
        <div class="la-control la-short">
          <ui-date-picker variant="outlined" label=${f.label} value=${value} locale=${document.documentElement.lang}
                          required=${f.required} disabled=${f.disabled}
                          @change=${changed((e) => { if (typeof e.detail?.value === 'string') value.set(e.detail.value); })}>
          </ui-date-picker>
          ${help(f)}${errorBlock(error)}
        </div>`;
    }

    case 'time': {
      // The picker works in minutes; seconds already stored are kept until the
      // time is changed.
      const value = signal(f.value || '');
      reg({ values: () => [value()], value });
      return html`
        <div class="la-control la-short">
          <ui-time-picker variant="outlined" label=${f.label} value=${() => value().slice(0, 5)}
                          hour-cycle="24" minute-step="1"
                          required=${f.required} disabled=${f.disabled}
                          @change=${changed((e) => { if (typeof e.detail?.value === 'string') value.set(e.detail.value ? `${e.detail.value}:00` : ''); })}>
          </ui-time-picker>
          ${help(f)}${errorBlock(error)}
        </div>`;
    }

    case 'datetime': {
      const parts = f.split ? (f.value || []) : String(f.value || '').split(' ');
      const date = signal(parts[0] || '');
      const time = signal(parts[1] || '');
      if (f.split) {
        reg({ name: () => `${name()}_0`, values: () => [date()], value: date });
        reg({ name: () => `${name()}_1`, values: () => [time()], value: time });
      } else {
        reg({ values: () => [date() ? `${date()} ${time() || '00:00:00'}`.trim() : ''] });
      }
      return html`
        <div class="la-control">
          <div class="la-datetime" role="group" aria-label=${f.label}>
            <ui-date-picker variant="outlined" label=${f.label} value=${date} locale=${document.documentElement.lang}
                            required=${f.required} disabled=${f.disabled}
                            @change=${changed((e) => { if (typeof e.detail?.value === 'string') date.set(e.detail.value); })}>
            </ui-date-picker>
            <ui-time-picker variant="outlined" label=${strings.time}
                            value=${() => time().slice(0, 5)} hour-cycle="24" minute-step="1"
                            disabled=${f.disabled}
                            @change=${changed((e) => { if (typeof e.detail?.value === 'string') time.set(e.detail.value ? `${e.detail.value}:00` : ''); })}>
            </ui-time-picker>
          </div>
          ${help(f)}${errorBlock(error)}
        </div>`;
    }

    case 'file': {
      const clear = signal(false);
      if (f.clear_name) {
        ctx.register({ name: () => ctx.name(f.clear_name), values: () => (clear() ? ['on'] : []) });
      }
      return html`
        <div class="la-control la-file">
          <div class="la-label">${f.label}</div>
          ${f.current ? html`
            <p class="la-file-current">${strings.currently}:
              ${f.current.url
                ? html`<a class="la-link" href=${f.current.url} target="_blank" rel="noopener">${f.current.name}</a>`
                : f.current.name}
            </p>` : null}
          ${f.current && f.clearable ? html`
            <ui-checkbox label=${strings.clear} checked=${clear} disabled=${f.disabled}
                         @change=${changed((e) => clear.set(!!e.detail.checked))}></ui-checkbox>` : null}
          <input type="file" name=${name} aria-label=${f.label}
                 ?multiple=${f.multiple} ?disabled=${f.disabled} ?required=${f.required && !f.current}
                 @change=${() => ctx.touch()}>
          ${help(f)}${errorBlock(error)}
        </div>`;
    }

    case 'lookup':
      return html`<div class="la-control">${lookupField(f, ctx, name, error)}</div>`;

    case 'textarea':
    case 'input':
    default: {
      const value = signal(f.value == null ? '' : String(f.value));
      const edited = signal(false);
      reg({ values: () => [value()], value, edited });
      const type = f.widget === 'textarea' ? 'textarea' : (f.type || 'text');
      const short = type === 'number' || (type !== 'textarea' && Number(f.attrs?.maxlength) > 0 && Number(f.attrs.maxlength) <= 40);
      const onInput = (e) => {
        if (typeof e.detail?.value !== 'string') return;
        value.set(e.detail.value);
        edited.set(true);
        ctx.touch();
      };
      if (ctx.compact) {
        // Inside a table cell the column header is the label.
        return html`
          <ui-text-field class="la-compact" variant="filled" type=${type} value=${value}
                         disabled=${f.disabled} error=${error} autocomplete="off"
                         ref=${nameControl(f.label)} @input=${onInput}></ui-text-field>`;
      }
      return html`
        <div class=${['la-control', short && 'la-short', f.code && 'la-code'].filter(Boolean).join(' ')}>
          <ui-text-field variant="outlined" label=${f.label} type=${type} value=${value}
                         required=${f.required} disabled=${f.disabled}
                         helper=${plainHelp} error=${error}
                         rows=${Math.min(Number(f.attrs?.rows) || 4, 6)}
                         autocomplete=${f.attrs?.autocomplete || (type === 'password' ? 'new-password' : 'off')}
                         spellcheck=${f.code || type !== 'textarea' ? 'false' : ''}
                         @input=${onInput}>
          </ui-text-field>
          ${markupHelp}
        </div>`;
    }
  }
}

// ---------------------------------------------------------------- prepopulated fields

/** Django's URLify, without the language tables: ASCII (or Unicode) slug. */
export function slugify(text, maxlength, unicode) {
  let s = String(text).normalize('NFKD');
  if (!unicode) s = s.replace(/[̀-ͯ]/g, '').replace(/[^\x00-\x7f]/g, '');
  s = s.toLowerCase().replace(unicode ? /[^\p{L}\p{N}\s_-]/gu : /[^a-z0-9\s_-]/g, '')
    .trim().replace(/[\s_-]+/g, '-').replace(/^-+|-+$/g, '');
  return maxlength ? s.slice(0, maxlength).replace(/-+$/, '') : s;
}

/**
 * Keep `prepopulated_fields` targets in step with their sources until the user
 * edits the target by hand. Call inside a reactive scope, after the fields
 * were rendered.
 */
export function prepopulate(ctx, rules, resolve = (n) => n) {
  for (const rule of rules || []) {
    const target = ctx.find(resolve(rule.target));
    const sources = rule.sources.map((s) => ctx.find(resolve(s))).filter(Boolean);
    if (!target?.value || !sources.length || target.value.peek() !== '') continue;
    effect(() => {
      const text = sources.map((s) => s.value()).filter(Boolean).join(' ');
      if (target.edited?.peek()) return;
      target.value.set(slugify(text, rule.maxlength, rule.unicode));
    });
  }
}

export { computed };
