// CarVault frontend logic (plain JS). API calls go to /api, proxied by nginx to the backend.
const $ = (id) => document.getElementById(id);
let items = [];

const money = (n) => '$' + Number(n).toLocaleString('en-US', { maximumFractionDigits: 0 });
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

function toast(msg) {
  const t = $('toast');
  t.textContent = msg;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 2500);
}

async function api(path, opts = {}) {
  const token = localStorage.getItem('token');
  const res = await fetch(path, {
    ...opts,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: 'Bearer ' + token } : {}) },
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && token) logout();
  if (!res.ok) throw new Error(data.error || 'Request failed');
  return data;
}

// animated count-up for the stat tiles
function countUp(el, to, fmt = (x) => x) {
  const from = Number(el.dataset.v || 0);
  const start = performance.now();
  (function step(now) {
    const p = Math.min((now - start) / 600, 1);
    el.textContent = fmt(Math.round(from + (to - from) * p));
    if (p < 1) requestAnimationFrame(step); else el.dataset.v = to;
  })(start);
}

function render() {
  const q = $('search').value.toLowerCase();
  const shown = items.filter((i) => (i.name + ' ' + i.brand).toLowerCase().includes(q));
  $('item-list').innerHTML = shown.map((i, n) => `
    <li class="item" data-id="${i.id}" style="animation-delay:${n * 50}ms">
      <div><h3>${esc(i.brand)} ${esc(i.name)}</h3><small>${esc(i.year)}</small></div>
      <div class="right">
        <div class="meta">
          <div class="price">${money(i.price)}</div>
          <select class="status-select ${esc(i.status)}" data-act="status" aria-label="Status">
            ${['available', 'reserved', 'sold'].map((s) => `<option value="${s}" ${s === i.status ? 'selected' : ''}>${s}</option>`).join('')}
          </select>
        </div>
        <button class="icon-btn" data-act="edit" title="Edit" aria-label="Edit">✏️</button>
        <button class="icon-btn danger" data-act="delete" title="Delete" aria-label="Delete">🗑️</button>
      </div>
    </li>`).join('');
  $('empty').classList.toggle('hidden', shown.length > 0);
  countUp($('stat-total'), items.length);
  countUp($('stat-available'), items.filter((i) => i.status === 'available').length);
  countUp($('stat-value'), items.reduce((s, i) => s + Number(i.price), 0), money);
}

async function loadItems() {
  items = await api('/api/items');
  render();
}

function showApp(username) {
  $('login-view').classList.add('hidden');
  $('app-view').classList.remove('hidden');
  $('whoami').textContent = '👤 ' + username;
  loadItems().catch((e) => toast(e.message));
}

function logout() {
  localStorage.clear();
  $('app-view').classList.add('hidden');
  $('login-view').classList.remove('hidden');
}

let mode = 'login';
function setMode(m) {
  mode = m;
  $('tab-login').classList.toggle('active', m === 'login');
  $('tab-register').classList.toggle('active', m === 'register');
  $('login-btn').textContent = m === 'login' ? 'Sign in' : 'Create account';
  $('login-sub').textContent = m === 'login' ? 'Sign in to manage your showroom' : 'Pick a username and a password (8+ characters)';
  $('password').autocomplete = m === 'login' ? 'current-password' : 'new-password';
  $('login-error').textContent = '';
}
$('tab-login').addEventListener('click', () => setMode('login'));
$('tab-register').addEventListener('click', () => setMode('register'));

$('login-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  $('login-error').textContent = '';
  try {
    const path = mode === 'login' ? '/api/login' : '/api/register';
    const d = await api(path, { method: 'POST', body: JSON.stringify({ username: $('username').value, password: $('password').value }) });
    localStorage.setItem('token', d.token);
    localStorage.setItem('user', d.username);
    showApp(d.username);
  } catch (err) {
    $('login-error').textContent = err.message;
  }
});

// ---- create / edit form ----
let editingId = null;
function setEditing(item) {
  editingId = item ? item.id : null;
  $('form-title').textContent = item ? 'Edit car' : 'Add a car';
  $('add-btn').textContent = item ? 'Save changes' : 'Add to inventory';
  $('cancel-btn').classList.toggle('hidden', !item);
  $('item-name').value = item ? item.name : '';
  $('item-brand').value = item ? item.brand : '';
  $('item-year').value = item ? item.year : 2024;
  $('item-price').value = item ? Math.round(Number(item.price)) : '';
  $('item-status').value = item ? item.status : 'available';
  $('item-error').textContent = '';
}
const formData = () => ({
  name: $('item-name').value, brand: $('item-brand').value, year: $('item-year').value,
  price: $('item-price').value, status: $('item-status').value,
});

$('item-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  $('item-error').textContent = '';
  try {
    if (editingId) {
      await api('/api/items/' + editingId, { method: 'PUT', body: JSON.stringify(formData()) });
      toast('💾 Car updated');
    } else {
      await api('/api/items', { method: 'POST', body: JSON.stringify(formData()) });
      toast('✅ Car added to inventory');
    }
    setEditing(null);
    await loadItems();
  } catch (err) {
    $('item-error').textContent = err.message;
  }
});
$('cancel-btn').addEventListener('click', () => setEditing(null));

// ---- per-car actions (event delegation): edit, delete, change status ----
$('item-list').addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-act]');
  if (!btn || btn.tagName === 'SELECT') return;
  const id = Number(btn.closest('.item').dataset.id);
  const item = items.find((i) => i.id === id);
  if (btn.dataset.act === 'edit') {
    setEditing(item);
    $('item-name').focus();
  } else if (btn.dataset.act === 'delete') {
    if (!confirm(`Delete ${item.brand} ${item.name}?`)) return;
    try {
      await api('/api/items/' + id, { method: 'DELETE' });
      if (editingId === id) setEditing(null);
      toast('🗑️ Car deleted');
      await loadItems();
    } catch (err) { toast(err.message); }
  }
});
$('item-list').addEventListener('change', async (e) => {
  if (e.target.dataset.act !== 'status') return;
  const id = Number(e.target.closest('.item').dataset.id);
  const item = items.find((i) => i.id === id);
  try {
    await api('/api/items/' + id, { method: 'PUT', body: JSON.stringify({ ...item, status: e.target.value }) });
    toast('🔄 Status set to ' + e.target.value);
    await loadItems();
  } catch (err) { toast(err.message); await loadItems(); }
});

$('search').addEventListener('input', render);
$('logout-btn').addEventListener('click', logout);

if (localStorage.getItem('token')) showApp(localStorage.getItem('user') || 'admin');
