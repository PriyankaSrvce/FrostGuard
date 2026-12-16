const content = document.querySelector('#content');
let pendingIngestion = {payload:null,key:null};
let csrf = '', view = 'login', authenticated = false;
let eventSeverityFilter = 'all', selectedQuarantineId = null;
const escapeHtml = value => String(value ?? '—').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const badge = value => {
  const key = String(value ?? '').toLowerCase();
  const cls = ['intact','monitor','assess','compromised','nominal','low','medium','high','critical','pending','acknowledged','released','discarded'].includes(key)
    ? (key === 'low' ? 'nominal' : key === 'medium' || key === 'high' ? 'amber' : key)
    : '';
  return `<span class="badge ${cls}">${escapeHtml(value)}</span>`;
};
const number = value => Number(value).toLocaleString();
const formatDateTime = value => {
  if (!value) return '—';
  const dt = new Date(value);
  if (Number.isNaN(dt.getTime())) return escapeHtml(value);
  return dt.toLocaleString('en-GB', {day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',hour12:false}).replace(',', '');
};

// Resolve backend base URL: explicit window global > <meta> tag (Vercel) > local dev fallback (port 3000 -> 5050).
const _metaApiBase = document.querySelector('meta[name="frostguard-api-base"]')?.content || '';
const _localFallback = ['3000', '5173'].includes(window.location.port) ? `${window.location.protocol}//${window.location.hostname}:5050` : '';
const API_BASE = (window.FROSTGUARD_API_BASE || _metaApiBase || _localFallback).replace(/\/+$/, '');
async function api(path, options = {}) {
  const response = await fetch(API_BASE + '/api/' + path, {
    credentials: 'include',
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'X-CSRF-Token': csrf,
      'X-FrostGuard-Dataset': activeDataset.id,
      ...options.headers,
    },
  });
  const data = await response.json();
  if (response.status === 401 && path !== 'login' && path !== 'session' && path !== 'register') {
    setAuthUI(false);
    view = 'login';
    render();
  }
  if (!response.ok) {
    const err = new Error(data.error || 'Request failed');
    err.status = response.status;
    throw err;
  }
  return data;
}

function showError(error) { document.querySelector('#message').textContent = error.message; }

// Toggle between public navigation (Home / About / Sign in) and authenticated workspace sidebar + topbar.
function setAuthUI(isAuthed) {
  authenticated = isAuthed;
  document.querySelector('#public-topbar').hidden = isAuthed;
  document.querySelector('#public-nav').hidden = isAuthed;
  document.querySelector('#app-sidebar').hidden = !isAuthed;
  document.querySelector('#app-nav').hidden = !isAuthed;
  document.querySelector('#workspace-topbar').hidden = !isAuthed;
  document.querySelector('#page-header').hidden = !isAuthed;
  if (!isAuthed) document.querySelector('#dataset-region').hidden = true;
}

function renderHome() {
  content.innerHTML = `
    <section class="hero">
      <p class="eyebrow">PHARMACEUTICAL COLD-CHAIN INTELLIGENCE</p>
      <h1>Monitor batch integrity from storage to delivery.</h1>
      <p class="hero-copy">FrostGuard combines relational batch lineage in MySQL with high-frequency sensor telemetry in MongoDB to compute multi-factor integrity scores, track excursions, and manage quarantine decisions in real time.</p>
      <div class="hero-actions">
        <button class="primary" data-public-go="login">Sign in to workspace</button>
        <button data-public-go="about">About FrostGuard</button>
      </div>
    </section>
    <section class="feature-grid">
      <article class="card">
        <h2>Hybrid SQL–NoSQL core</h2>
        <p>Structured batch, facility, shipment, and quarantine state in MySQL paired with time-series sensor observations in MongoDB.</p>
      </article>
      <article class="card">
        <h2>Multi-factor scoring</h2>
        <p>Evaluates thermal, humidity, light, mechanical shock, and age stresses into CPIS, Mean Kinetic Temperature, and remaining shelf life.</p>
      </article>
      <article class="card">
        <h2>Lineage &amp; quarantine</h2>
        <p>Traces exposure propagation across split batches and co-located storage zones with optimistic-locked quarantine workflows.</p>
      </article>
    </section>`;
}

function renderAbout() {
  content.innerHTML = `
    <section class="about-section">
      <p class="eyebrow">ABOUT FROSTGUARD</p>
      <h1>Hybrid SQL–NoSQL Cold-Chain Intelligence</h1>
      <p class="about-lead">FrostGuard is a research and decision-support platform built for pharmaceutical and vaccine cold-chain integrity monitoring.</p>
      <div class="feature-grid">
        <article class="card">
          <h2>CPIS &amp; Stress Profile</h2>
          <p>Weighted Composite Product Integrity Score across five normalized stress dimensions: thermal, humidity, light, mechanical shock, and batch age.</p>
        </article>
        <article class="card">
          <h2>MKT &amp; ERSL</h2>
          <p>Stable logarithmic Mean Kinetic Temperature (MKT) across recorded intervals and Effective Remaining Shelf Life (ERSL) adjusted for excursion penalties.</p>
        </article>
        <article class="card">
          <h2>BRPE Propagation</h2>
          <p>Evidence-backed Batch Risk Propagation Engine connecting sensor breach events, co-located storage occupancy, shipments, and split-batch lineage.</p>
        </article>
      </div>
      <div class="card about-stack">
        <h2>System Architecture</h2>
        <p><strong>Frontend:</strong> Static dashboard hosted on Vercel · <strong>Backend:</strong> FastAPI REST service with OpenAPI/Swagger on Render · <strong>Storage:</strong> MySQL relational core + MongoDB telemetry store.</p>
        <div class="hero-actions">
          <button class="primary" data-public-go="login">Sign in to workspace</button>
          <button data-public-go="home">Back to Home</button>
        </div>
      </div>
    </section>`;
}

function renderLogin(mode = 'login') {
  const isRegister = mode === 'register';
  content.innerHTML = `
    <section class="login-page">
      <div class="login-split">
        <div class="login-brand-panel">
          <div style="display:flex;flex-direction:column;gap:20px">
            <div class="brand">
              <svg width="34" height="34" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                <path d="M14 2L4 6V13C4 19.5 8.2 24.6 14 26C19.8 24.6 24 19.5 24 13V6L14 2Z" fill="#1D63B8" stroke="#13488A" stroke-width="1.5"/>
                <path d="M14 7V21M7.5 10.5L20.5 17.5M7.5 17.5L20.5 10.5" stroke="#FFFFFF" stroke-width="1.5" stroke-linecap="round"/>
                <circle cx="14" cy="14" r="2" fill="#FFFFFF"/>
              </svg>
              <span>FROSTGUARD<small>Biologics Cold-Chain Intelligence</small></span>
            </div>
            <div>
              <p class="eyebrow">Hybrid SQL–NoSQL Access</p>
              <h1>Cold-chain batch integrity &amp; risk console</h1>
              <p>${isRegister
                ? 'First time here? Create your operator account once, then sign in anytime with your username or email.'
                : 'Sign in with your username or email and password to monitor real-time telemetry, QA inspections, and quarantine propagation.'}</p>
            </div>
          </div>
        </div>
        <div class="login-form-panel">
          <h2>${isRegister ? 'Create your account' : 'Sign in to your account'}</h2>
          <p>${isRegister
            ? 'Register your username, email, and password to get started.'
            : 'Enter your username or email and password to start an audited session.'}</p>
          <form id="login-form">
            <label>${isRegister ? 'Username' : 'Username or email'}
              <div class="input-with-icon">
                <span class="material-symbols-outlined field-icon" aria-hidden="true">person</span>
                <input name="username" autocomplete="username" placeholder="${isRegister ? 'Choose a username' : 'Enter username or email'}" required>
              </div>
            </label>
            ${isRegister ? `
            <label>Email address
              <div class="input-with-icon">
                <span class="material-symbols-outlined field-icon" aria-hidden="true">mail</span>
                <input name="email" type="email" autocomplete="email" placeholder="you@example.com" required>
              </div>
            </label>` : ''}
            <label>Password
              <div class="input-with-icon">
                <span class="material-symbols-outlined field-icon" aria-hidden="true">lock</span>
                <input id="login-password" name="password" type="password" autocomplete="${isRegister ? 'new-password' : 'current-password'}" placeholder="${isRegister ? 'At least 5 characters' : 'Enter password'}" required>
                <button type="button" id="toggle-pw" class="pw-toggle" aria-label="Show or hide password">
                  <span class="material-symbols-outlined" aria-hidden="true">visibility</span>
                </button>
              </div>
            </label>
            <p id="login-error" role="alert"></p>
            <button class="primary" type="submit" style="display:inline-flex;align-items:center;justify-content:center;gap:8px">
              <span class="material-symbols-outlined" aria-hidden="true">${isRegister ? 'person_add' : 'login'}</span>
              <span>${isRegister ? 'Create account & sign in' : 'Sign in to console'}</span>
            </button>
          </form>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:14px;flex-wrap:wrap">
            <button class="link-btn" type="button" id="switch-auth-mode">${isRegister ? 'Already have an account? Sign in' : 'First time here? Create account'}</button>
            <button class="link-btn" type="button" data-public-go="home">← Back to Home</button>
          </div>
        </div>
      </div>
    </section>`;
  document.querySelector('#toggle-pw').onclick = () => {
    const pw = document.querySelector('#login-password');
    pw.type = pw.type === 'password' ? 'text' : 'password';
  };
  document.querySelector('#switch-auth-mode').onclick = () => renderLogin(isRegister ? 'login' : 'register');
  document.querySelector('#login-form').onsubmit = async event => {
    event.preventDefault();
    const errorEl = document.querySelector('#login-error');
    errorEl.textContent = '';
    const submit = event.target.querySelector('button[type="submit"]');
    const label = submit.querySelector('span:last-child');
    const originalLabel = label ? label.textContent : '';
    submit.disabled = true;
    if (label) label.textContent = isRegister ? 'Creating account…' : 'Signing in…';
    try {
      const user = await api(isRegister ? 'register' : 'login', {
        method: 'POST',
        body: JSON.stringify(Object.fromEntries(new FormData(event.target))),
      });
      await startSession(user);
    } catch (error) {
      errorEl.textContent = error.message;
      submit.disabled = false;
      if (label) label.textContent = originalLabel;
    }
  };
}

function batchTable(items) {
  if (!items.length) return '<div class="card empty">No batches match this search.</div>';
  return `<div class="table-wrap"><table><thead><tr><th>Batch ID</th><th>Product &amp; Lot</th><th>Location</th><th>CPIS</th><th>Shelf Life</th><th>Status</th><th>Action</th></tr></thead><tbody>${items.map(row=>`<tr><td><button class="link" data-batch="${escapeHtml(row.batch_id)}">${escapeHtml(row.batch_id)}</button></td><td>${escapeHtml(row.product_name)}</td><td>${escapeHtml(row.facility_name)}</td><td class="mono">${Number(row.cpis_value).toFixed(3)}</td><td class="mono">${number(row.effective_remaining_days)} days</td><td>${badge(row.risk_tier)}</td><td><button class="link" data-batch="${escapeHtml(row.batch_id)}">Inspect</button></td></tr>`).join('')}</tbody></table></div>`;
}

const explorerDefaults = {
  batches: {batch_id: '', product_id: '', facility_id: '', tier: '', sort: 'batch_id', direction: 'asc'},
  history: {batch_id: '', product_id: '', facility_id: '', date: '', hour: '', kind: '', sort: 'time', direction: 'desc'}
};
const explorerState = {
  batches: {...explorerDefaults.batches, page: 1},
  history: {...explorerDefaults.history, page: 1}
};
let dashboardOptionsPromise;
let renderGeneration = 0;

function dashboardOptions() {
  if (!dashboardOptionsPromise) {
    dashboardOptionsPromise = api('dashboard-options').catch(error => {
      dashboardOptionsPromise = undefined;
      throw error;
    });
  }
  return dashboardOptionsPromise;
}

function dropdown(label, name, value, choices) {
  const options = choices.map(([key, text]) =>
    `<option value="${escapeHtml(key)}" ${String(value) === String(key) ? 'selected' : ''}>${escapeHtml(text)}</option>`
  ).join('');
  return `<label>${label}<span class="select-wrap"><select name="${name}">${options}</select></span></label>`;
}

function recordedDates(options) {
  const dates = [['', 'All recorded dates']];
  if (!options.first_date || !options.last_date) return dates;
  const start = new Date(options.first_date + 'T00:00:00Z');
  const end = new Date(options.last_date + 'T00:00:00Z');
  for (let day = end; day >= start; day.setUTCDate(day.getUTCDate() - 1)) {
    const value = day.toISOString().slice(0, 10);
    dates.push([value, day.toLocaleDateString('en-GB', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'})]);
  }
  return dates;
}

function historyTable(items) {
  if (!items.length) return '<div class="empty">No source records match these filters. Try another date, hour, batch, or facility.</div>';
  const formatTime = value => new Date(value).toLocaleString('en-GB', {
    day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', timeZone: 'UTC'
  });
  const body = items.map(row => {
    const shipment = row.kind === 'shipment';
    const location = shipment
      ? `${escapeHtml(row.facility_name)}<small>To ${escapeHtml(row.destination_name)}</small>`
      : escapeHtml(row.facility_name);
    const time = `${formatTime(row.occurred_at)}${shipment ? `<small>Until ${formatTime(row.ended_at)}</small>` : ''}`;
    return `<tr>
      <td class="mono">${time}</td>
      <td><button class="link" data-batch="${escapeHtml(row.batch_id)}">${escapeHtml(row.batch_id)}</button><small>${escapeHtml(row.product_name)}</small></td>
      <td>${location}</td>
      <td><span class="badge">${shipment ? 'Shipment interval' : 'Sensor observation'}</span></td>
      <td class="mono">${shipment ? '—' : Number(row.temperature_c).toFixed(2) + ' °C'}</td>
    </tr>`;
  }).join('');
  return `<div class="table-wrap"><table><caption class="sr-only">Recorded batch locations and shipment intervals in UTC</caption>
    <thead><tr><th>RECORDED TIME · UTC</th><th>BATCH / PRODUCT</th><th>FACILITY / ROUTE</th><th>EVIDENCE</th><th>TEMPERATURE</th></tr></thead>
    <tbody>${body}</tbody></table></div>`;
}

// Render filterable, sortable, 25-row paginated explorer for Batch inventory or Location history.
async function renderExplorer(explorer, generation) {
  const state = explorerState[explorer];
  const history = explorer === 'history';
  const options = await dashboardOptions();
  if (generation !== renderGeneration) return;
  const parameters = new URLSearchParams(state);
  const data = await api((history ? 'location-history?' : 'batches?') + parameters);
  if (generation !== renderGeneration) return;
  const availableBatches = options.batches.filter(batch =>
    (!state.product_id || batch.product_id === state.product_id) &&
    (history || !state.facility_id || batch.current_location === state.facility_id)
  );
  let fields = dropdown('Product', 'product_id', state.product_id,
    [['', 'All products'], ...options.products.map(row => [row.product_id, row.name])]);
  fields += dropdown(history ? 'Facility or route endpoint' : 'Snapshot facility', 'facility_id', state.facility_id,
    [['', 'All facilities'], ...options.facilities.map(row => [row.location_id, row.name])]);
  fields += dropdown('Batch', 'batch_id', state.batch_id,
    [['', 'All batches'], ...availableBatches.map(row => [row.batch_id, row.batch_id])]);
  if (history) {
    fields += dropdown('Date · UTC', 'date', state.date, recordedDates(options));
    const hours = Array.from({length: 24}, (_, hour) => {
      const start = String(hour).padStart(2, '0');
      const end = String(hour + 1).padStart(2, '0');
      return [String(hour), `${start}:00–${end}:00 UTC`];
    });
    fields += dropdown('Time window', 'hour', state.hour, [['', 'All day'], ...hours]);
    fields += dropdown('Evidence', 'kind', state.kind,
      [['', 'All source records'], ['observation', 'Sensor observations'], ['shipment', 'Shipment intervals']]);
  } else {
    fields += dropdown('Integrity tier', 'tier', state.tier,
      [['', 'All integrity tiers'], ['intact', 'Intact'], ['monitor', 'Monitor'], ['assess', 'Assess'], ['compromised', 'Compromised']]);
  }
  const sortFields = history
    ? [['time', 'Recorded time'], ['batch_id', 'Batch ID'], ['product', 'Product'], ['facility', 'Facility'], ['kind', 'Evidence type']]
    : [['batch_id', 'Batch ID'], ['product', 'Product'], ['facility', 'Facility'], ['cpis', 'CPIS score'], ['shelf_life', 'Remaining shelf life'], ['expiry', 'Expiry date'], ['tier', 'Integrity tier']];
  fields += dropdown('Sort by', 'sort', state.sort, sortFields);
  fields += dropdown('Order', 'direction', state.direction,
    [['asc', 'Ascending · A–Z / lowest first'], ['desc', 'Descending · Z–A / highest first']]);
  const totalPages = Math.max(1, Math.ceil(data.total / data.page_size));
  const tierPills = history ? '' : `
    <div class="view-toolbar">
      <div class="pill-row">
        ${[['','All Batches'],['intact','Intact'],['monitor','Monitor'],['assess','Assess'],['compromised','Compromised']].map(([key,label])=>`<button type="button" class="filter-pill ${state.tier===key?'active':''}" data-tier-pill="${key}">${label}</button>`).join('')}
      </div>
      <span class="tag-pill mono">SQL + NoSQL Registry</span>
    </div>`;
  const corridorDiagram = history ? `
    <div class="grid" style="margin-top:0;margin-bottom:20px">
      <section class="card">
        <div class="table-card-head" style="padding:0 0 14px;border-bottom:0">
          <h2>Active transit corridor</h2>
          <span class="tag-pill mono">UTC Custody Ledger</span>
        </div>
        <div class="corridor-box">
          ${(() => {
            const stops = [];
            for (const row of data.items) {
              for (const name of [row.facility_name, row.destination_name]) {
                if (name && !stops.includes(name)) stops.push(name);
                if (stops.length === 4) break;
              }
              if (stops.length === 4) break;
            }
            if (!stops.length) return '<p style="margin:12px 0;text-align:center">No corridor records in current filter.</p>';
            const xs = [60, 235, 410, 580];
            return `<svg viewBox="0 0 640 88" style="width:100%;height:88px" role="img" aria-label="Cold-chain custody corridor">
              <line x1="60" y1="34" x2="${xs[stops.length - 1]}" y2="34" stroke="#1D63B8" stroke-width="3" stroke-dasharray="6 4"/>
              ${stops.map((name, i) => `
                <circle cx="${xs[i]}" cy="34" r="10" fill="${i === 0 ? '#1D63B8' : '#FFFFFF'}" stroke="#1D63B8" stroke-width="3"/>
                <text x="${xs[i]}" y="68" text-anchor="middle" fill="#13488A" font-size="11" font-weight="700" font-family="Plus Jakarta Sans, sans-serif">${escapeHtml(String(name).slice(0, 18))}</text>
              `).join('')}
            </svg>`;
          })()}
        </div>
      </section>
      <section class="card">
        <div class="table-card-head" style="padding:0 0 14px;border-bottom:0">
          <div>
            <h2>Hop Thermal Profile</h2>
            <p style="margin-top:2px">Recorded °C across displayed observations</p>
          </div>
          <span class="tag-pill mono">UTC Telemetry</span>
        </div>
        <div class="corridor-box" style="padding:12px 16px">
          ${(() => {
            const obs = data.items.filter(r => r.kind !== 'shipment' && r.temperature_c != null).slice(0, 4);
            if (!obs.length) return '<p style="margin:12px 0;text-align:center">No temperature observations in current filter.</p>';
            return `<svg viewBox="0 0 360 88" style="width:100%;height:88px" role="img" aria-label="Hop thermal profile bars">
              ${obs.map((r, i) => {
                const t = Number(r.temperature_c);
                const h = Math.max(16, Math.min(46, Math.abs(t) * 2.5 + 16));
                const x = 24 + i * 86;
                const y = 62 - h;
                const warn = t > 8 || t < -75;
                return `<rect x="${x}" y="${y}" width="38" height="${h}" rx="4" fill="${warn ? '#B45309' : '#256EC7'}"/>
                  <text x="${x + 19}" y="${y - 5}" text-anchor="middle" fill="${warn ? '#B45309' : '#13488A'}" font-size="10" font-weight="700" font-family="JetBrains Mono, monospace">${t.toFixed(1)}°</text>
                  <text x="${x + 19}" y="79" text-anchor="middle" fill="#224A73" font-size="9.5" font-family="Plus Jakarta Sans, sans-serif">${escapeHtml(String(r.facility_name || 'Hop').slice(0, 10))}</text>`;
              }).join('')}
            </svg>`;
          })()}
        </div>
      </section>
    </div>` : '';
  content.innerHTML = `${tierPills}${corridorDiagram}<section class="card filter-panel" aria-label="${history ? 'Location history' : 'Batch inventory'} filters">
      <div class="filter-heading"><h2>Browse ${history ? 'location history' : 'batches'}</h2><button id="clear-filters" type="button">Reset filters</button></div>
      <form id="explorer-filters" class="filter-grid">${fields}</form>
      ${history ? '<p class="filter-note">Times use UTC. Sensor rows identify a recorded facility. Shipment rows show travel between the listed facilities during the recorded interval.</p>' : '<p class="filter-note">Locations and integrity scores come from the imported batch snapshot. Open Location history to browse recorded dates and movements.</p>'}
    </section>
    <div class="results-heading"><p role="status">${number(data.total)} matching ${history ? 'records' : 'batches'}</p>${history ? '' : '<button id="browse-history">Browse location history</button>'}</div>
    ${history ? historyTable(data.items) : batchTable(data.items)}
    <div class="pagination"><span>Page ${data.page} of ${totalPages}</span>
      <button id="previous" ${data.page <= 1 ? 'disabled' : ''}>Previous</button>
      <button id="next" ${data.page >= totalPages ? 'disabled' : ''}>Next</button>
    </div>`;
  content.querySelectorAll('button[data-tier-pill]').forEach(btn => {
    btn.onclick = () => { state.tier = btn.dataset.tierPill; state.page = 1; render(); };
  });
  const form = document.querySelector('#explorer-filters');
  form.onsubmit = event => event.preventDefault();
  form.onchange = event => {
    state[event.target.name] = event.target.value;
    if (event.target.name === 'product_id' || (!history && event.target.name === 'facility_id')) {
      const selected = options.batches.find(batch => batch.batch_id === state.batch_id);
      if (selected && ((state.product_id && selected.product_id !== state.product_id) ||
          (!history && state.facility_id && selected.current_location !== state.facility_id))) state.batch_id = '';
    }
    if (history && event.target.name === 'date' && !state.date) state.hour = '';
    if (history && event.target.name === 'hour' && state.hour && !state.date) state.date = options.last_date;
    state.page = 1;
    render();
  };
  document.querySelector('#clear-filters').onclick = () => {
    explorerState[explorer] = {...explorerDefaults[explorer], page: 1};
    render();
  };
  document.querySelector('#previous').onclick = () => { state.page--; render(); };
  document.querySelector('#next').onclick = () => { state.page++; render(); };
  if (!history) document.querySelector('#browse-history').onclick = () => {
    explorerState.history = {...explorerDefaults.history, product_id: state.product_id, batch_id: state.batch_id, facility_id: state.facility_id, page: 1};
    view = 'history';
    render();
  };
}

async function render() {
  if (switchingDataset) return;
  const generation = ++renderGeneration;
  document.querySelector('#message').textContent = '';

  if (!authenticated) {
    document.querySelectorAll('#public-nav button').forEach(button => {
      button.classList.toggle('active', button.dataset.publicView === view);
    });
    if (view === 'about') renderAbout();
    else if (view === 'login') renderLogin();
    else renderHome();
    return;
  }

  const titles={overview:'Cold-chain overview',batches:'Batch inventory',history:'Batch location history',readings:'Sensor feed','live-assessments':'Live assessments',events:'Sensor events',quarantine:'Quarantine management',audit:'Audit trail',alerts:'Alerts and incidents',expiring:'Expiring batches',users:'Users and access'};
  document.querySelector('#title').textContent=titles[view];
  document.querySelector('#subtitle').textContent = view === 'history' ? 'Find recorded batch locations and shipment intervals by place and time.' : 'Browse your cold-chain records with filters and sorting.';
  document.querySelector('#section').textContent=view.toUpperCase();
  document.querySelectorAll('#app-nav button[data-view]').forEach(button=>button.classList.toggle('active',button.dataset.view===view));
  try {
    if (view === 'simulation') { await renderSim(generation); return; }
    if (OPS_VIEWS.includes(view)) { await renderOps(view, generation); return; }
    if(view==='overview') {
      const [overview,batches]=await Promise.all([api('overview'),api('batches?tier=assess')]);
      if (generation !== renderGeneration) return;
      const c=overview.counts;
      const totalBatches = Math.max(1, Number(c.batches));
      const kpis = [
        ['Total batches', number(c.batches), 'Across the cold-chain network', 'inventory_2', ''],
        ['Intact batches', number(c.intact), 'Within the highest integrity tier', 'verified_user', ''],
        ['Need attention', number(c.attention), 'Assessment or quarantine', 'warning', 'kpi-warn'],
        ['Average CPIS', Number(c.average_cpis).toFixed(3), 'Product-specific weighted score', 'analytics', Number(c.attention) > 0 ? 'kpi-error' : '']
      ];
      content.innerHTML=`
        <div class="stats">${kpis.map(([label,value,hint,icon,cls])=>`<article class="card ${cls}"><div class="kpi-head"><label>${label}</label><span class="material-symbols-outlined" aria-hidden="true">${icon}</span></div><div class="number">${value}</div><div class="hint">${hint}</div></article>`).join('')}</div>
        <div class="grid">
          <div class="card">
            <div class="table-card-head" style="padding:0 0 14px;border-bottom:0">
              <h2>Integrity distribution</h2>
              <span class="tag-pill mono">MySQL + MongoDB</span>
            </div>
            ${overview.tiers.map(item=>`<div class="bar-row"><span>${badge(item.risk_tier)}</span><div class="bar"><i style="width:${Number(item.count)/totalBatches*100}%"></i></div><strong class="mono">${item.count}</strong></div>`).join('')}
          </div>
          <div class="card inspector-card">
            <p class="eyebrow">Hybrid Persistence</p>
            <h2>Network snapshot</h2>
            <div class="summary-list">
              <div><label>Facilities</label><strong class="mono">${overview.facilities}</strong></div>
              <div><label>Sensor readings</label><strong class="mono">${number(overview.observations)}</strong></div>
              <div><label>SQL database</label><strong>MySQL</strong></div>
              <div><label>Telemetry store</label><strong>MongoDB</strong></div>
            </div>
            <p style="margin-top:16px">Historical source data is anchored to June 2024. Imported risk assessments retain their original evidence and timestamps.</p>
          </div>
        </div>
        <div class="section-title-row">
          <h2>Batches requiring assessment</h2>
          <button type="button" class="link-btn" data-go-view="batches" style="margin:0;padding:0">View all ${number(c.batches)} batches →</button>
        </div>
        ${batchTable(batches.items)}`;
      renderLiveScores(generation);
    } else if (view === 'batches' || view === 'history') {
      await renderExplorer(view, generation);
    } else {
      const data=await api(view);
      if (generation !== renderGeneration) return;
      if (view === 'readings') {
        const ingestGuardCard = `
          <aside class="card guard-blue-card">
            <p class="eyebrow">3-Layer Ingestion Guard</p>
            <h2>Sensor Telemetry Validation</h2>
            <p style="margin-top:4px">Validates input bounds, Idempotency-Key, and batch timestamp chronology before writing to MySQL and MongoDB.</p>
            <div class="timeline-box" style="margin:14px 0">
              <svg viewBox="0 0 280 48" style="width:100%;height:48px" role="img" aria-label="Sensor ingestion pipeline">
                <path d="M 28 20 C 80 6, 110 34, 140 20 C 170 6, 200 34, 252 20" fill="none" stroke="#BDE3FF" stroke-width="2.5" stroke-dasharray="4 3"/>
                <circle cx="28" cy="20" r="7" fill="#79D5D9" stroke="#FFFFFF" stroke-width="2"/>
                <circle cx="140" cy="20" r="7" fill="#BDE3FF" stroke="#FFFFFF" stroke-width="2"/>
                <circle cx="252" cy="20" r="8" fill="#E5A078" stroke="#FFFFFF" stroke-width="2"/>
                <text x="10" y="42" fill="#EEF3FF" font-size="10" font-weight="700" font-family="JetBrains Mono, monospace">Bounds</text>
                <text x="114" y="42" fill="#EEF3FF" font-size="10" font-weight="700" font-family="JetBrains Mono, monospace">FastAPI</text>
                <text x="218" y="42" fill="#FFEDE5" font-size="10" font-weight="700" font-family="JetBrains Mono, monospace">SQL+Mongo</text>
              </svg>
            </div>
            <div class="watch-list" style="margin-bottom:12px">
              <div class="validation-step"><div><strong style="font-size:13px">1. Input Bounds</strong><div class="mono" style="font-size:11.5px">Temp &gt; -273.15°C · RH 0–100% · 1–1440m</div></div><span id="guard-step-1" class="badge nominal">Awaiting input</span></div>
              <div class="validation-step"><div><strong style="font-size:13px">2. API Schema &amp; Key</strong><div class="mono" style="font-size:11.5px">SensorReadingPayload · Idempotency-Key</div></div><span id="guard-step-2" class="badge passed">Enforced</span></div>
              <div class="validation-step"><div><strong style="font-size:13px">3. Outbox &amp; Chronology</strong><div class="mono" style="font-size:11.5px">Recorded &gt; prior assessment · MongoDB</div></div><span id="guard-step-3" class="badge passed">Transactional</span></div>
            </div>
            <p style="font-size:12px;margin:0;display:flex;align-items:center;gap:6px;color:#BDE3FF"><span class="pulse-dot" style="background:#79D5D9"></span>Enforced by POST /api/sensor-readings and SQL transaction.</p>
          </aside>`;
        const ingestSplit = !activeDataset.read_only ? `
          <div class="split-12">
            <section class="card card-accent-top">
              <div class="card-accent-body">
                <div class="table-card-head" style="padding:0 0 12px;margin-bottom:12px;border-bottom:1px solid var(--surface-low)">
                  <div>
                    <h2>Submit a sensor reading</h2>
                    <p>Exposure calculations use the documented prototype calibration and the declared interval duration.</p>
                  </div>
                </div>
                <form id="ingest-form" class="sensor-form">
                  <label>Batch ID (existing batch)<input name="batch_id" list="batch-id-list" required placeholder="e.g. BATCH-BCG-202401-0057"><datalist id="batch-id-list"></datalist></label>
                  <label>Device ID (a registered device; unknown devices are refused)<input name="device_id" required maxlength="100" placeholder="e.g. DEV-TEL-02"></label>
                  <label>Recorded time (local · after last reading)<input name="recorded_at" type="datetime-local" required></label>
                  <label>Interval duration (0.01–1440 min)<input name="duration_minutes" type="number" value="10" min="0.01" max="1440" step="any" required></label>
                  <label>Temperature (°C · &gt; -273.15, nominal 2–8)<input name="temperature_c" type="number" step="any" min="-273.14" required placeholder="e.g. 4.5"></label>
                  <label>Humidity (% · 0–100)<input name="humidity_pct" type="number" min="0" max="100" step="any" required placeholder="e.g. 50"></label>
                  <label>Light (lux · ≥ 0)<input name="light_lux" type="number" min="0" step="any" required placeholder="e.g. 10"></label>
                  <label>Shock (g · ≥ 0)<input name="shock_g" type="number" min="0" step="any" required placeholder="e.g. 0.1"></label>
                  <button class="primary" style="grid-column:1 / -1">Submit reading</button>
                </form>
              </div>
            </section>
            ${ingestGuardCard}
          </div>` : '';
        content.innerHTML = `
          ${ingestSplit}
          <div class="table-card">
            <div class="table-card-head">
              <h2>Sensor feed</h2>
              <span class="mono" style="font-size:12px;color:var(--on-surface-variant)">${data.items.length} readings</span>
            </div>
            ${data.items.length ? `<div class="overflow-x-auto"><table><thead><tr><th>Batch ID</th><th>Device ID</th><th>Recorded At</th><th>Temperature</th><th>Humidity</th><th>Source</th></tr></thead><tbody>${data.items.map(row=>`<tr>
              <td><button class="link" data-batch="${escapeHtml(row.batch_id)}">${escapeHtml(row.batch_id)}</button></td>
              <td class="mono">${escapeHtml(row.device_id)}</td>
              <td class="mono">${formatDateTime(row.recorded_at)}</td>
              <td class="mono" style="font-weight:700;color:${Number(row.temperature_c)>8?'var(--warning)':'var(--deep-teal)'}">${Number(row.temperature_c).toFixed(2)} °C</td>
              <td class="mono">${escapeHtml(row.humidity_pct)}%</td>
              <td>${badge(row.source)}</td>
            </tr>`).join('')}</tbody></table></div>` : '<div class="empty">No records yet.</div>'}
          </div>`;
      } else if (view === 'live-assessments') {
        const assessmentGuardCard = `
          <aside class="card guard-blue-card">
            <p class="eyebrow">Calibrated Scoring Engine</p>
            <h2>Live Assessment Pipeline</h2>
            <p style="margin-top:4px">Each submitted sensor reading evaluates excursion thresholds, multi-factor integrity, and downstream propagation.</p>
            <div class="timeline-box" style="margin:14px 0">
              <svg viewBox="0 0 280 48" style="width:100%;height:48px" role="img" aria-label="Live assessment scoring pipeline">
                <path d="M 28 20 C 80 6, 110 34, 140 20 C 170 6, 200 34, 252 20" fill="none" stroke="#BDE3FF" stroke-width="2.5" stroke-dasharray="4 3"/>
                <circle cx="28" cy="20" r="7" fill="#79D5D9" stroke="#FFFFFF" stroke-width="2"/>
                <circle cx="140" cy="20" r="7" fill="#BDE3FF" stroke="#FFFFFF" stroke-width="2"/>
                <circle cx="252" cy="20" r="8" fill="#E5A078" stroke="#FFFFFF" stroke-width="2"/>
                <text x="6" y="42" fill="#EEF3FF" font-size="10" font-weight="700" font-family="JetBrains Mono, monospace">Excursion</text>
                <text x="114" y="42" fill="#EEF3FF" font-size="10" font-weight="700" font-family="JetBrains Mono, monospace">CPIS/ERSL</text>
                <text x="218" y="42" fill="#FFEDE5" font-size="10" font-weight="700" font-family="JetBrains Mono, monospace">Quarantine</text>
              </svg>
            </div>
            <div class="watch-list" style="margin-bottom:12px">
              <div class="validation-step"><div><strong style="font-size:13px">1. Excursion Detection</strong><div class="mono" style="font-size:11.5px">Product thermal, RH, light &amp; shock bounds</div></div><span class="badge nominal">${data.items.length} Persisted</span></div>
              <div class="validation-step"><div><strong style="font-size:13px">2. CPIS · MKT · ERSL</strong><div class="mono" style="font-size:11.5px">Weighted stress &amp; shelf-life update</div></div><span class="badge passed">Calibrated</span></div>
              <div class="validation-step"><div><strong style="font-size:13px">3. Lineage &amp; Quarantine</strong><div class="mono" style="font-size:11.5px">Downstream risk &amp; threshold holds</div></div><span class="badge passed">Active</span></div>
            </div>
            <p style="font-size:12px;margin:0;display:flex;align-items:center;gap:6px;color:#BDE3FF"><span class="pulse-dot" style="background:#79D5D9"></span>Computed in SQL transaction during sensor ingestion.</p>
          </aside>`;
        content.innerHTML = `
          <div class="split-12">
            <section class="card card-accent-top">
              <div class="card-accent-body">
                <div class="table-card-head" style="padding:0 0 14px;margin-bottom:14px;border-bottom:1px solid var(--surface-low)">
                  <div>
                    <h2>Live assessments</h2>
                    <p>Evaluates CPIS, Effective Remaining Shelf Life (ERSL), and Mean Kinetic Temperature (MKT) from ingested sensor telemetry.</p>
                  </div>
                  <span class="tag-pill">QA Ledger</span>
                </div>
                <div class="summary-list">
                  <div><label>Recorded Live Assessments</label><strong class="mono">${data.items.length}</strong></div>
                  <div><label>Scoring Engine</label><strong>CPIS · ERSL · MKT</strong></div>
                </div>
                <p style="margin-top:14px">Submit a sensor reading in <strong>Sensor feed</strong> to create a persisted live assessment.</p>
              </div>
            </section>
            ${assessmentGuardCard}
          </div>
          <div class="table-card">
            <div class="table-card-head"><h2>Recorded live assessments</h2><span class="mono" style="font-size:12px;color:var(--on-surface-variant)">${data.items.length} records</span></div>
            ${data.items.length ? `<div class="overflow-x-auto"><table><thead><tr><th>Batch ID</th><th>Recorded At</th><th>CPIS</th><th>Risk Tier</th><th>ERSL</th><th>MKT (°C)</th></tr></thead><tbody>${data.items.map(row=>`<tr>
              <td><button class="link" data-batch="${escapeHtml(row.batch_id)}">${escapeHtml(row.batch_id)}</button></td>
              <td class="mono">${formatDateTime(row.recorded_at)}</td>
              <td class="mono">${Number(row.cpis_value).toFixed(3)}</td>
              <td>${badge(row.risk_tier)}</td>
              <td class="mono">${number(row.ersl_days)} days</td>
              <td class="mono">${Number(row.mkt_celsius).toFixed(2)}°C</td>
            </tr>`).join('')}</tbody></table></div>` : '<div class="empty">No records yet.</div>'}
          </div>`;
      } else if (view === 'events') {
        const counts = {
          all: data.items.length,
          critical: data.items.filter(r => String(r.severity).toLowerCase() === 'critical').length,
          amber: data.items.filter(r => ['high','medium','warning'].includes(String(r.severity).toLowerCase())).length,
          low: data.items.filter(r => ['low','nominal'].includes(String(r.severity).toLowerCase())).length,
        };
        const filtered = data.items.filter(r => {
          const sev = String(r.severity).toLowerCase();
          if (eventSeverityFilter === 'critical') return sev === 'critical';
          if (eventSeverityFilter === 'amber') return ['high','medium','warning'].includes(sev);
          if (eventSeverityFilter === 'low') return ['low','nominal'].includes(sev);
          return true;
        });
        content.innerHTML = `
          <div class="view-toolbar">
            <div class="pill-row">
              <button type="button" class="filter-pill ${eventSeverityFilter==='all'?'active':''}" data-event-sev="all">All Events (${counts.all})</button>
              <button type="button" class="filter-pill ${eventSeverityFilter==='critical'?'active':''}" data-event-sev="critical">Critical (${counts.critical})</button>
              <button type="button" class="filter-pill ${eventSeverityFilter==='amber'?'active':''}" data-event-sev="amber">High / Medium (${counts.amber})</button>
              <button type="button" class="filter-pill ${eventSeverityFilter==='low'?'active':''}" data-event-sev="low">Low (${counts.low})</button>
            </div>
          </div>
          <div class="table-card">
            <div class="table-card-head"><h2>Sensor events &amp; excursions</h2><span class="mono" style="font-size:12px;color:var(--on-surface-variant)">${filtered.length} shown</span></div>
            ${filtered.length ? `<div class="overflow-x-auto"><table><thead><tr><th>Event ID</th><th>Event Type</th><th>Severity</th><th>Detected At</th><th>Duration (min)</th></tr></thead><tbody>${filtered.map(row=>`<tr>
              <td class="mono" style="font-weight:700;color:var(--deep-teal)">${escapeHtml(row.event_id)}</td>
              <td>${escapeHtml(row.event_type)}</td>
              <td>${badge(row.severity)}</td>
              <td class="mono">${formatDateTime(row.detected_at)}</td>
              <td class="mono">${escapeHtml(row.breach_duration_min)}</td>
            </tr>`).join('')}</tbody></table></div>` : '<div class="empty">No records yet.</div>'}
          </div>`;
        content.querySelectorAll('button[data-event-sev]').forEach(btn => {
          btn.onclick = () => { eventSeverityFilter = btn.dataset.eventSev; render(); };
        });
      } else if (view === 'quarantine') {
        const selected = data.items.find(r => String(r.id) === String(selectedQuarantineId)) || data.items[0];
        if (selected) selectedQuarantineId = selected.id;
        const nextActions = row => !activeDataset.read_only
          ? (row.status==='pending'?['acknowledged']:row.status==='acknowledged'?['released','discarded']:[])
          : [];
        content.innerHTML = `
          <div class="split-12">
            <section class="table-card">
              <div class="table-card-head">
                <h2>Held &amp; quarantined batches</h2>
                ${badge(data.items.length + ' Orders')}
              </div>
              ${data.items.length ? `<div class="overflow-x-auto"><table><thead><tr><th>Batch ID</th><th>Product</th><th>Status</th><th>Reason</th>${!activeDataset.read_only?'<th>Actions</th>':''}</tr></thead><tbody>${data.items.map(row=>`<tr class="${selected && String(selected.id)===String(row.id)?'row-selected':''}" data-select-order="${escapeHtml(row.id)}" style="cursor:pointer">
                <td><button class="link" data-batch="${escapeHtml(row.batch_id)}">${escapeHtml(row.batch_id)}</button></td>
                <td>${escapeHtml(row.product_name)}</td>
                <td>${badge(row.status)}</td>
                <td>${escapeHtml(row.reason)}</td>
                ${!activeDataset.read_only?`<td class="actions">${nextActions(row).map(status=>`<button data-order="${row.id}" data-version="${row.version}" data-status="${status}">${status}</button>`).join('')}</td>`:''}
              </tr>`).join('')}</tbody></table></div>` : '<div class="empty">No records yet.</div>'}
            </section>
            <aside class="card inspector-card">
              <p class="eyebrow">QA Disposition</p>
              ${selected ? `
                <h2>Batch ${escapeHtml(selected.batch_id)}</h2>
                <p>${escapeHtml(selected.product_name)}</p>
                <div style="margin:12px 0">${badge(selected.status)}</div>
                <div class="watch-item"><p><strong>Reason:</strong> ${escapeHtml(selected.reason)}</p></div>
                <div class="actions" style="margin-top:14px">
                  ${nextActions(selected).map(status=>`<button class="${status==='discarded'?'':'primary'}" data-order="${selected.id}" data-version="${selected.version}" data-status="${status}">${status}</button>`).join('') || '<p>No further transitions available for this order.</p>'}
                </div>
              ` : '<h2>No batch selected</h2><p>Select a quarantine record to review QA disposition.</p>'}
            </aside>
          </div>`;
        content.querySelectorAll('tr[data-select-order]').forEach(tr => {
          tr.onclick = event => {
            if (event.target.closest('button')) return;
            selectedQuarantineId = tr.dataset.selectOrder;
            render();
          };
        });
      } else if (view === 'audit') {
        content.innerHTML = `
          <div class="table-card">
            <div class="table-card-head"><h2>Audit trail</h2><span class="tag-pill mono">${data.items.length} entries</span></div>
            ${data.items.length ? `<div class="overflow-x-auto"><table><thead><tr><th>ID</th><th>Actor</th><th>Action</th><th>Batch ID</th><th>Detail</th><th>Created At</th></tr></thead><tbody>${data.items.map(row=>`<tr>
              <td class="mono">${escapeHtml(row.id)}</td>
              <td class="mono" style="font-weight:700;color:var(--deep-teal)">${escapeHtml(row.actor)}</td>
              <td>${escapeHtml(row.action)}</td>
              <td>${row.batch_id ? `<button class="link" data-batch="${escapeHtml(row.batch_id)}">${escapeHtml(row.batch_id)}</button>` : '—'}</td>
              <td>${escapeHtml(row.detail)}</td>
              <td class="mono">${formatDateTime(row.created_at)}</td>
            </tr>`).join('')}</tbody></table></div>` : '<div class="empty">No records yet.</div>'}
          </div>`;
      }
    }
    if (generation !== renderGeneration) return;
    if(view==='readings' && !activeDataset.read_only) {
      const batchList = document.querySelector('#batch-id-list');
      if (batchList) {
        dashboardOptions().then(opts => {
          if (generation === renderGeneration) {
            batchList.innerHTML = opts.batches.map(b => `<option value="${escapeHtml(b.batch_id)}"></option>`).join('');
          }
        }).catch(() => {});
      }
      const ingestForm = document.querySelector('#ingest-form');
      const guard1 = document.querySelector('#guard-step-1');
      const guard2 = document.querySelector('#guard-step-2');
      const guard3 = document.querySelector('#guard-step-3');
      ingestForm.oninput = () => {
        if (!guard1) return;
        const filled = Array.from(ingestForm.querySelectorAll('input')).every(el => el.value !== '');
        if (!filled) { guard1.className = 'badge nominal'; guard1.textContent = 'Awaiting input'; return; }
        const ok = ingestForm.checkValidity();
        guard1.className = ok ? 'badge passed' : 'badge critical';
        guard1.textContent = ok ? '✓ Ready' : 'Check bounds';
      };
      ingestForm.onsubmit=async event=>{
        event.preventDefault();
        const submittedGeneration = datasetGeneration;
        const form=event.target, submit=form.querySelector('button');
        const data=Object.fromEntries(new FormData(form));
        data.recorded_at=new Date(data.recorded_at).toISOString();
        for(const key of ['duration_minutes','temperature_c','humidity_pct','light_lux','shock_g']) data[key]=Number(data[key]);
        const payload=JSON.stringify(data);
        if(pendingIngestion.payload!==payload) pendingIngestion={payload,key:crypto.randomUUID()};
        submit.disabled=true;
        try {
          const result=await api('sensor-readings',{method:'POST',headers:{'Idempotency-Key':pendingIngestion.key},body:payload});
          if (submittedGeneration !== datasetGeneration) return;
          pendingIngestion={payload:null,key:null};
          await render();
          document.querySelector('#message').textContent=`Reading ${result.status}. Excursions: ${result.excursions.join(', ')||'none'}. Assessment available in Live assessments.`;
        } catch(error){if (submittedGeneration === datasetGeneration) {
          showError(error);
          if (guard2) { guard2.className = 'badge critical'; guard2.textContent = error.status ? `✕ ${error.status}` : '✕ Rejected'; }
          if (guard3) { guard3.className = 'badge critical'; guard3.textContent = '✕ Not stored'; }
          submit.disabled=false;
        }}
      };
    }
  } catch(error){if (generation === renderGeneration) showError(error);}
}

// Open the Batch Detail modal with stress profile bars, canvas temperature chart, and risk propagation.
async function openBatch(id) {
  const generation = datasetGeneration;
  try {
    const data=await api('batches/'+encodeURIComponent(id)), b=data.batch;
    if (generation !== datasetGeneration) return;
    document.querySelector('#detail-content').innerHTML=`
      <div class="detail-heading">
        <div>
          <p class="eyebrow">Batch Integrity Record</p>
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">
            <h2 class="mono" style="font-size:22px">${escapeHtml(id)}</h2>
            ${badge(b.risk_tier)}
          </div>
          <p>${escapeHtml(b.product_name)} · ${escapeHtml(b.facility_name)}</p>
        </div>
      </div>
      <div class="stats" style="margin-bottom:18px">
        <article class="card"><div class="kpi-head"><label>CPIS Score</label></div><div class="number mono">${Number(b.cpis_value).toFixed(3)}</div><div class="hint">Composite integrity</div></article>
        <article class="card"><div class="kpi-head"><label>Remaining Shelf Life</label></div><div class="number mono">${number(b.effective_remaining_days)}</div><div class="hint">Effective days</div></article>
        <article class="card"><div class="kpi-head"><label>Shipments</label></div><div class="number mono">${data.shipments.length}</div><div class="hint">Recorded legs</div></article>
        <article class="card"><div class="kpi-head"><label>Child Batches</label></div><div class="number mono">${data.children.length}</div><div class="hint">Lineage links</div></article>
      </div>
      <div class="grid">
        <div class="card">
          <h2>Temperature history</h2>
          ${data.readings.length?'<canvas id="temperature" width="1000" height="280" role="img" aria-label="Temperature history chart"></canvas>':'<p>No telemetry is available for this batch.</p>'}
          <p style="margin-top:10px">Sensor review flags · <strong>${escapeHtml(data.sensor_flags.join(', ')||'None detected')}</strong></p>
        </div>
        <div class="card inspector-card">
          <p class="eyebrow">Multi-Factor Stress</p>
          <h2>Stress profile</h2>
          ${data.stress.length?['thermal','humidity','light','mechanical','age'].map(factor=>`<div class="bar-row"><span>${factor}</span><div class="bar"><i style="width:${Math.max(0,Math.min(100,Number(data.stress[0][factor+'_stress'])*100))}%"></i></div><span class="mono">${Number(data.stress[0][factor+'_stress']).toFixed(2)}</span></div>`).join(''):'<p>No assessment</p>'}
        </div>
      </div>
      <div class="section-title-row"><h2>Risk propagation</h2><span class="mono" style="font-size:12px;color:var(--on-surface-variant)">${data.risk.length} displayed assessments</span></div>
      <div class="table-wrap"><table><thead><tr><th>Event</th><th>Propagation Path</th><th>Risk</th></tr></thead><tbody>${data.risk.map(row=>`<tr><td class="mono">${escapeHtml(row.source_event_id)}</td><td>${escapeHtml(row.propagation_path)}</td><td>${badge(row.risk_tier)}</td></tr>`).join('')}</tbody></table></div>`;
    document.querySelector('#detail').showModal();
    if(data.readings.length) drawChart(data.readings);
    enrichBatch(id, data, generation);
  } catch(error){if (generation === datasetGeneration) showError(error);}
}

function drawChart(readings) {
  const canvas=document.querySelector('#temperature'),ctx=canvas.getContext('2d');
  const values=readings.map(row=>Number(row.temperature_c)), low=Math.min(...values)-1,high=Math.max(...values)+1;
  ctx.font='18px Arial';ctx.lineWidth=1;
  for(let i=0;i<=4;i++){let y=20+i*52;ctx.strokeStyle='#BDD2F7';ctx.beginPath();ctx.moveTo(65,y);ctx.lineTo(980,y);ctx.stroke();ctx.fillStyle='#224A73';ctx.fillText((high-(high-low)*i/4).toFixed(1)+'°',5,y+6);}
  const grad=ctx.createLinearGradient(65,0,980,0);grad.addColorStop(0,'#256EC7');grad.addColorStop(1,'#1D5BA8');ctx.strokeStyle=grad;ctx.lineWidth=3;ctx.beginPath();values.forEach((value,index)=>{let x=65+index/Math.max(1,values.length-1)*915,y=20+(high-value)/(high-low)*208;index?ctx.lineTo(x,y):ctx.moveTo(x,y);});ctx.stroke();ctx.fillStyle='#224A73';ctx.fillText(`${values.length} observations in chronological order`,65,265);
}

let activeDataset = {id: 'original', label: 'Original V3 synthetic', read_only: false};
let datasetGeneration = 0;
let switchingDataset = false;

function clearDatasetView() {
  datasetGeneration++;
  renderGeneration++;
  dashboardOptionsPromise = undefined;
  pendingIngestion = {payload: null, key: null};
  for (const key of Object.keys(explorerDefaults)) explorerState[key] = {...explorerDefaults[key], page: 1};
  document.querySelector('#detail').close();
  document.querySelector('#detail-content').innerHTML = '';
  content.innerHTML = '';
}

function showDatasetDescription() {
  const expanded = activeDataset.read_only;
  document.querySelector('#dataset-description').textContent = expanded
    ? '10× replicated demo · Read only. Records repeat the source measurements and timestamps with new identifiers. They are generated copies, not additional independent observations.'
    : 'Original V3 synthetic dataset · Reference snapshot 30 Jun 2024.';
  document.querySelector('#dataset-region').classList.toggle('replicated', expanded);
  document.querySelector('#sidebar-dataset').textContent = activeDataset.label;
  document.querySelector('#dataset-region').hidden = false;
}

async function loadDatasetChoices() {
  const generation = datasetGeneration;
  const catalog = await api('datasets');
  if (generation !== datasetGeneration) return;
  activeDataset = catalog.items.find(item => item.id === catalog.selected) || catalog.items[0];
  const select = document.querySelector('#dataset-select');
  select.innerHTML = catalog.items.map(item => `<option value="${escapeHtml(item.id)}" ${item.id === activeDataset.id ? 'selected' : ''} ${item.available ? '' : 'disabled'}>${escapeHtml(item.label)}${item.available ? ' · ' + number(item.batches) + ' batches' : ' · not ready'}</option>`).join('');
  select.disabled = false;
  showDatasetDescription();
}

async function startSession(user) {
  csrf = user.csrf;
  userRole = user.role || 'viewer';
  setAuthUI(true);
  view = 'overview';
  clearDatasetView();
  await loadDatasetChoices();
  await render();
}

document.querySelector('#dataset-select').onchange = async event => {
  const select = event.target;
  const selected = select.value;
  const previous = activeDataset.id;
  let switchError;
  switchingDataset = true;
  select.disabled = true;
  clearDatasetView();
  document.querySelector('#message').textContent = 'Loading the selected dataset…';
  try {
    const result = await api('dataset', {method: 'POST', body: JSON.stringify({dataset: selected})});
    activeDataset = result.dataset;
    showDatasetDescription();
    document.querySelector('#message').textContent = '';
  } catch (error) {
    select.value = previous;
    switchError = error;
  } finally {
    switchingDataset = false;
    select.disabled = false;
  }
  await render();
  if (switchError) showError(switchError);
};

document.querySelector('#brand-link').onclick = event => {
  event.preventDefault();
  view = authenticated ? 'overview' : 'home';
  render();
};

document.querySelector('#sidebar-brand-link').onclick = event => {
  event.preventDefault();
  view = authenticated ? 'overview' : 'home';
  render();
};

document.querySelector('#quick-search-btn').onclick = () => {
  if (!authenticated) return;
  view = 'batches';
  render();
};

document.addEventListener('keydown', event => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k' && authenticated) {
    event.preventDefault();
    view = 'batches';
    render();
  }
});

document.querySelector('#public-nav').onclick = event => {
  const target = event.target.closest('button[data-public-view]');
  if (!target) return;
  view = target.dataset.publicView;
  render();
};

document.querySelector('#app-nav').onclick = event => {
  const target = event.target.closest('button[data-view]');
  if (!target) return;
  view = target.dataset.view;
  render();
};

content.onclick = async event => {
  const goBtn = event.target.closest('button[data-go-view]');
  if (goBtn) {
    view = goBtn.dataset.goView;
    render();
    return;
  }
  const publicBtn = event.target.closest('button[data-public-go]');
  if (publicBtn) {
    view = publicBtn.dataset.publicGo;
    render();
    return;
  }
  const button = event.target.closest('button');
  if (!button) return;
  if (button.dataset.batch) openBatch(button.dataset.batch);
  if (button.dataset.order) {
    button.disabled = true;
    try {
      await api('quarantine/' + button.dataset.order, {
        method: 'POST',
        body: JSON.stringify({status: button.dataset.status, version: Number(button.dataset.version)}),
      });
      render();
    } catch (error) {
      showError(error);
      button.disabled = false;
    }
  }
};

document.querySelector('#close-detail').onclick = () => document.querySelector('#detail').close();
document.querySelector('#refresh').onclick = render;
document.querySelector('#logout').onclick = async () => {
  try { await api('logout', {method: 'POST', body: '{}'}); } catch (_) {}
  csrf = '';
  clearDatasetView();
  setAuthUI(false);
  view = 'login';
  render();
};

api('session')
  .then(startSession)
  .catch(error => {
    setAuthUI(false);
    view = 'login';
    render();
    if (error.status && error.status !== 401) showError(error);
  });

setInterval(() => {
  const typingInIngest = document.activeElement?.closest('#ingest-form') || Array.from(document.querySelectorAll('#ingest-form input')).some(i => i.name !== 'duration_minutes' && i.value);
  if (authenticated && !document.hidden && !typingInIngest && !document.querySelector('#detail').open && ['overview', 'readings', 'events'].includes(view)) {
    render();
  }
}, 30000);
