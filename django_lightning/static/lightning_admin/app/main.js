// Lightning Admin entry point: theme, router, components, mount.

import { initTheme, startRouter, render, html } from './lib.js';
import './shell.js';
import './views/auth.js';
import './views/dashboard.js';
import './views/changelist.js';
import './views/changeform.js';
import './views/object.js';

initTheme();
startRouter();

const root = document.getElementById('la-root');
root.textContent = '';
root.removeAttribute('aria-busy');
render(html`<la-app></la-app>`, root);
