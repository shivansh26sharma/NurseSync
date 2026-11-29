/* Shared client helpers: token storage, authenticated fetch, page shell. */
const API = '';   // same origin: the backend serves this frontend

const Auth = {
  get token() { return localStorage.getItem('ns_token'); },
  get user() { try { return JSON.parse(localStorage.getItem('ns_user')); } catch (e) { return null; } },
  set(token, user) { localStorage.setItem('ns_token', token); localStorage.setItem('ns_user', JSON.stringify(user)); },
  clear() { localStorage.removeItem('ns_token'); localStorage.removeItem('ns_user'); },
};

function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

async function api(path, opts = {}) {
  const headers = Object.assign({}, opts.headers || {});
  if (Auth.token) headers['Authorization'] = 'Bearer ' + Auth.token;
  if (opts.json !== undefined) { headers['Content-Type'] = 'application/json'; opts.body = JSON.stringify(opts.json); }
  const res = await fetch(API + path, Object.assign({}, opts, { headers }));
  if (res.status === 401 && !path.startsWith('/api/auth/login')) { Auth.clear(); location.href = 'login.html'; throw new Error(tSrv('Session expired')); }
  if (!res.ok) {
    let detail = 'Request failed (' + res.status + ')';
    try { const j = await res.json(); if (j.detail) detail = typeof j.detail === 'string' ? tSrv(j.detail) : JSON.stringify(j.detail); } catch (e) {}
    throw new Error(detail);
  }
  return res.json();
}

function requireLogin() {
  if (!Auth.token) { location.href = 'login.html'; return false; }
  return true;
}

function initials(name) { return (name || '?').split(/\s+/).map((w) => w[0]).join('').slice(0, 2).toUpperCase(); }

function renderShell(active) {
  const u = Auth.user || { name: '?', role: '' };
  document.getElementById('sidebar').innerHTML = `
    <div class="brand"><span class="dot"></span>NurseSync AI</div>
    <div class="navlinks">
      <a href="dashboard.html" class="${active === 'dashboard' ? 'active' : ''}">${esc(t('nav.dashboard'))}</a>
      <a href="patients.html" class="${active === 'patients' ? 'active' : ''}">${esc(t('nav.patients'))}</a>
      ${u.role === 'admin' ? `<a href="admin.html" class="${active === 'admin' ? 'active' : ''}">${esc(t('nav.assignments'))}</a>` : ''}
      ${u.role === 'admin' ? `<a href="audit.html" class="${active === 'audit' ? 'active' : ''}">${esc(t('nav.audit'))}</a>` : ''}
    </div>
    <div style="margin-bottom:14px">${langPicker()}</div>
    <div class="user-chip"><div class="avatar">${esc(initials(tData(u.name)))}</div>
      <div>${esc(tData(u.name))} · ${esc(t('role.' + u.role))}<br><a href="#" id="logoutLink" style="font-size:12px;color:var(--text-muted)">${esc(t('signout'))}</a></div></div>`;
  document.getElementById('logoutLink').addEventListener('click', (e) => { e.preventDefault(); Auth.clear(); location.href = 'login.html'; });
}

function badge(level, label) {
  const cls = level || 'pending';
  return `<span class="badge ${cls}">${esc(t('lvl.' + (level || 'none')))}</span>`;
}

function fmtTime(iso) {
  if (!iso) return '';
  const d = new Date(iso + 'Z');
  return d.toLocaleString(LANG === 'hi' ? 'hi-IN' : undefined);
}
