// Log in and change-password pages. Both render whatever form the server
// describes, so a project's own `AdminSite.login_form` shows its extra fields.

import {
  define, html, signal, session, site, strings, t, api, resource, navigate,
  notify, setTitle, dirty,
} from '../lib.js';
import { createFormContext, fieldView } from '../fields.js';
import { paneHead } from '../shell.js';

/**
 * A plain Django form posted to one API endpoint.
 * Emits `done` with the response data when the server accepts it.
 */
define('la-simple-form', {
  shadow: false,
  props: { endpoint: '', submitLabel: '', track: false },
  setup({ endpoint, submitLabel, track }, host) {
    const errors = signal(null);
    const busy = signal(false);
    const ctx = createFormContext(errors, { trackDirty: track.peek() });
    let form = null;
    const res = resource((abort) => api(endpoint(), { signal: abort }).then((r) => r.data));

    const submit = async () => {
      if (busy() || !form) return;
      busy.set(true);
      try {
        const r = await api(endpoint(), { method: 'POST', body: ctx.collect(new FormData(form)) });
        if (r.ok) {
          errors.set(null);
          dirty.set(false);
          host.emit('done', r.data);
        } else {
          errors.set(r.data.errors || { fields: {}, non_field: [r.data.detail || 'The form could not be saved.'] });
        }
      } catch (err) {
        if (err.status !== 401) errors.set({ fields: {}, non_field: [err.message] });
      } finally {
        busy.set(false);
      }
    };

    const onKey = (e) => {
      if (e.key !== 'Enter' || e.shiftKey || e.isComposing) return;
      if (e.composedPath().some((n) => n.localName === 'ui-text-field' && n.type !== 'textarea')) {
        e.preventDefault();
        submit();
      }
    };

    return html`
      ${() => {
        if (res.error()) return html`<la-status error=${res.error} @retry=${res.reload}></la-status>`;
        const data = res.data();
        if (!data?.form) {
          return html`<div class="la-form-skeleton" aria-busy="true">
            <ui-skeleton variant="rectangular" height="56px"></ui-skeleton>
            <ui-skeleton variant="rectangular" height="56px"></ui-skeleton>
          </div>`;
        }
        return html`
          <form class="la-simple-form" novalidate ref=${(el) => { form = el; }}
                @submit=${(e) => { e.preventDefault(); submit(); }} @keydown=${onKey}>
            ${() => (errors()?.non_field?.length
              ? html`<ui-alert severity="error" role="alert">${errors().non_field.join(' ')}</ui-alert>` : null)}
            ${data.form.hidden.map((h) => html`<input type="hidden" name=${h.name} value=${h.value}>`)}
            ${data.form.fields.map((f) => fieldView(f, ctx))}
            <div class="la-simple-actions">
              <ui-button variant="filled" disabled=${busy} @click=${submit}>${submitLabel}</ui-button>
            </div>
          </form>`;
      }}`;
  },
});

define('la-login', {
  shadow: false,
  setup() {
    setTitle(strings.log_in);
    const onDone = (e) => { session.set(e.detail.session); };
    const logout = async () => {
      const { data } = await api('logout/', { method: 'POST' });
      session.set(data.session);
    };
    return html`
      <main id="la-main" class="la-auth" tabindex="-1">
        <div class="la-auth-card">
          <div class="la-auth-brand">
            <span class="la-brand-mark la-brand-mark-lg"><ui-icon name="bolt" size="28px"></ui-icon></span>
            <h1>${strings.log_in}</h1>
            <p>${site.header}</p>
          </div>
          ${() => (session().user && !session().allowed ? html`
            <ui-alert severity="warning" role="alert">
              ${t('not_authorized', { username: session().user.username })}
              <ui-button slot="action" variant="text" @click=${logout}>${strings.log_out}</ui-button>
            </ui-alert>` : null)}
          <la-simple-form endpoint="login/" submit-label=${strings.log_in} @done=${onDone}></la-simple-form>
        </div>
      </main>`;
  },
});

define('la-password', {
  shadow: false,
  setup() {
    setTitle(strings.change_password);
    const onDone = (e) => {
      notify(e.detail.messages);
      navigate(e.detail.redirect || site.root, { force: true });
    };
    return html`
      ${paneHead({ back: { href: site.root, label: strings.home }, title: strings.change_password })}
      <div class="la-pane-body la-pane-pad">
        <div class="la-column">
          <la-simple-form endpoint="password-change/" submit-label=${strings.change_password}
                          track @done=${onDone}></la-simple-form>
        </div>
      </div>`;
  },
});
