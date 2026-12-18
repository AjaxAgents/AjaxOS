// ============================================================================
// Sign-in page.
//
// ELI5: email + password. Two extras:
// - "First time here?" swaps the form for email + one-time setup code + the password
//   you choose. An admin gives you the code when they add you (the very first admin of a
//   live site uses the server's own code). The code works once; after that you just sign in.
// - In demo mode the page also lists one sample account per role (Admin, Executive, PM,
//   Superintendent, Scheduler, Viewer); clicking one signs in as that person so you can
//   see AjaxOS through their eyes. A link ending #/login?demo=admin signs straight in as
//   that role's demo person.
// - A live site has no demo accounts. If it knows where the separate demo site is, it shows
//   a "Demo" button that opens that site signed in as the demo administrator: made-up
//   projects on another server, so nothing there can touch the live data.
// ============================================================================

import { api } from '../core/api.js';
import { html, mount, raw } from '../core/dom.js';
import { icon } from '../ui/icons.js';

const MIN_PASSWORD = 12; // services/accounts.py MIN_PASSWORD (rule ACC-3); the server checks again

/** The sign-in screen: email and password (or first-time setup with a code), and in demo mode a list of demo people. */
export async function render(root, onSignedIn) {
  let demo = [];
  let demoUrl = '';
  try { [demo, { url: demoUrl }] = await Promise.all([api.get('/api/auth/demo-accounts'), api.get('/api/auth/demo-link')]); } catch { /* older server */ }
  const initials = (n) => n.split(' ').map((x) => x[0]).join('');
  mount(root, html`<div class="login">
    <section class="login-art" aria-hidden="true">
      <img src="static/img/ajax-logo-white.png" alt="">
      <div class="dims">Ajax Building Company<br>An STO Building Group company</div>
      <h1>Every project.<br>One screen.</h1>
      <p>Schedule, submittals, RFIs, field logs and job cost - pulled together, cross-checked, and ready when you are.</p>
      <div class="systems"><span>Procore</span><span>Primavera P6</span><span>Outbuild</span><span>CMiC</span><span>AHJ portals</span></div>
    </section>
    <section class="login-form">
      <div data-slot="head"></div>
      <form novalidate data-mode="signin">
        <div class="field"><label for="em">Email</label><input class="input" id="em" name="em" type="email" autocomplete="username" required style="height:40px"></div>
        <div class="field" data-only="setup"><label for="code">Setup code</label><input class="input" id="code" name="code" autocomplete="one-time-code" spellcheck="false" placeholder="XXXX-XXXX-XXXX" style="height:40px;text-transform:uppercase;letter-spacing:.08em"></div>
        <div class="field"><label for="pw" data-slot="pw-label">Password</label><input class="input" id="pw" name="pw" type="password" autocomplete="current-password" required style="height:40px"></div>
        <div class="field" data-only="setup"><label for="pw2">Type it again</label><input class="input" id="pw2" name="pw2" type="password" autocomplete="new-password" style="height:40px"></div>
        <div class="login-error" role="alert"></div>
        <button class="btn btn-primary" type="submit"></button>
        <button class="btn btn-ghost" type="button" data-act="mode" style="align-self:flex-start"></button>
      </form>
      ${demoUrl ? html`<div class="demo-accounts" data-only="signin">
        <h3>Just looking?</h3>
        <a class="btn" href="${demoUrl}/#/login?demo=admin" style="align-self:flex-start">${raw(icon('layout-grid', 16))}Demo</a>
        <p class="small muted row" style="margin-top:10px;gap:6px">${raw(icon('info', 14))}<span>Opens the demo site as its administrator: made-up projects, kept apart from the real ones.</span></p>
      </div>` : ''}
      ${demo.length ? html`<div class="demo-accounts" data-only="signin">
        <h3>Try a demo account</h3>
        <div class="demo-grid">${demo.map((d) => html`<button class="demo-card" data-email="${d.email}" data-pw="${d.password}" type="button">
          <span class="avatar">${initials(d.name)}</span><span><b>${d.role_label}</b><small>${d.name}, ${d.title}</small></span></button>`)}</div>
        <p class="small muted row" style="margin-top:10px;gap:6px">${raw(icon('info', 14))}<span>Demo accounts see made-up projects only. Password for every demo account: <b>${demo[0].password}</b></span></p>
      </div>` : ''}
    </section></div>`);

  const form = root.querySelector('form');
  const err = root.querySelector('.login-error');
  const submit = form.querySelector('button[type=submit]');

  // Switch between signing in and first-time setup: same email box, different fields and wording.
  const setMode = (mode) => {
    form.dataset.mode = mode;
    const setup = mode === 'setup';
    mount(root.querySelector('[data-slot=head]'), setup
      ? html`<h2>Choose your password</h2><p class="muted" style="margin-top:6px">Enter your Ajax email, the one-time setup code you were given, and a password of at least ${MIN_PASSWORD} characters.</p>`
      : html`<h2>Sign in to AjaxOS</h2><p class="muted" style="margin-top:6px">Use your Ajax email.</p>`);
    root.querySelectorAll('[data-only]').forEach((n) => { n.hidden = n.dataset.only !== mode; });
    root.querySelector('[data-slot=pw-label]').textContent = setup ? 'New password' : 'Password';
    form.pw.autocomplete = setup ? 'new-password' : 'current-password';
    submit.textContent = setup ? 'Set password and sign in' : 'Sign in';
    form.querySelector('[data-act=mode]').textContent = setup ? 'Back to sign in' : 'First time here? Use a setup code';
    err.textContent = '';
  };

  // Send the form (or a demo card's details), show the server's message if it says no, and go in if it says yes.
  const send = async (path, body, busyLabel) => {
    err.textContent = '';
    const label = submit.textContent;
    submit.disabled = true;
    submit.textContent = busyLabel;
    try {
      await api.post(path, body);
      await onSignedIn();
    } catch (e) {
      err.textContent = e.message;
      submit.disabled = false;
      submit.textContent = label;
    }
  };

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const email = form.em.value.trim();
    if (form.dataset.mode === 'signin') { send('/api/auth/login', { email, password: form.pw.value }, 'Signing in…'); return; }
    if (form.pw.value.length < MIN_PASSWORD) { err.textContent = `Use at least ${MIN_PASSWORD} characters.`; return; }
    if (form.pw.value !== form.pw2.value) { err.textContent = "The two passwords don't match."; return; }
    send('/api/auth/setup', { email, code: form.code.value, password: form.pw.value }, 'Setting password…');
  });
  form.querySelector('[data-act=mode]').addEventListener('click', () => setMode(form.dataset.mode === 'signin' ? 'setup' : 'signin'));
  root.querySelectorAll('.demo-card').forEach((b) => b.addEventListener('click', () => {
    form.em.value = b.dataset.email;
    form.pw.value = b.dataset.pw;
    send('/api/auth/login', { email: b.dataset.email, password: b.dataset.pw }, 'Signing in…');
  }));
  const query = new URLSearchParams(location.hash.split('?')[1] || '');
  setMode(query.has('setup') ? 'setup' : 'signin');
  form.em.focus();
  // #/login?demo=admin (the live site's Demo button): sign straight in as that role's demo person.
  const pick = demo.find((d) => d.role === query.get('demo'));
  if (pick) { form.em.value = pick.email; form.pw.value = pick.password; send('/api/auth/login', { email: pick.email, password: pick.password }, 'Signing in…'); }
}
