// ============================================================================
// Sign-in page.
//
// ELI5: email + password. In demo mode the page also lists one sample account per
// role (Admin, Executive, PM, Superintendent, Scheduler, Viewer); clicking one
// signs in as that person so you can see AjaxOS through their eyes.
// ============================================================================

import { api } from '../core/api.js';
import { html, mount, raw } from '../core/dom.js';
import { icon } from '../ui/icons.js';

/** The sign-in screen: email and password, and in demo mode a one-click list of demo people to try each role. */
export async function render(root, onSignedIn) {
  let demo = [];
  try { demo = await api.get('/api/auth/demo-accounts'); } catch { /* not in demo mode */ }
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
      <div><h2>Sign in to AjaxOS</h2><p class="muted" style="margin-top:6px">Use your Ajax email.</p></div>
      <form novalidate>
        <div class="field"><label for="em">Email</label><input class="input" id="em" type="email" autocomplete="username" required style="height:40px"></div>
        <div class="field"><label for="pw">Password</label><input class="input" id="pw" type="password" autocomplete="current-password" required style="height:40px"></div>
        <div class="login-error" role="alert"></div>
        <button class="btn btn-primary" type="submit">Sign in</button>
      </form>
      ${demo.length ? html`<div class="demo-accounts">
        <h3>Try a demo account</h3>
        <div class="demo-grid">${demo.map((d) => html`<button class="demo-card" data-email="${d.email}" data-pw="${d.password}" type="button">
          <span class="avatar">${initials(d.name)}</span><span><b>${d.role_label}</b><small>${d.name}, ${d.title}</small></span></button>`)}</div>
        <p class="small muted row" style="margin-top:10px;gap:6px">${raw(icon('info', 14))}<span>Demo accounts see made-up projects only. Password for every demo account: <b>${demo[0].password}</b></span></p>
      </div>` : ''}
    </section></div>`);

  const form = root.querySelector('form');
  const err = root.querySelector('.login-error');
  const signIn = async (email, password) => {
    err.textContent = '';
    const btn = form.querySelector('button[type=submit]');
    btn.disabled = true;
    btn.textContent = 'Signing in…';
    try {
      await api.post('/api/auth/login', { email, password });
      await onSignedIn();
    } catch (e) {
      err.textContent = e.message;
      btn.disabled = false;
      btn.textContent = 'Sign in';
    }
  };
  form.addEventListener('submit', (e) => { e.preventDefault(); signIn(form.em.value.trim(), form.pw.value); });
  root.querySelectorAll('.demo-card').forEach((b) => b.addEventListener('click', () => {
    form.em.value = b.dataset.email;
    form.pw.value = b.dataset.pw;
    signIn(b.dataset.email, b.dataset.pw);
  }));
  form.em.focus();
}
