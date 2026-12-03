const content = document.querySelector('#content');
let pendingIngestion = {payload:null,key:null};
let csrf = '', view = 'home', authenticated = false;
const escapeHtml = value => String(value ?? '—').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const badge = value => `<span class="badge ${['intact','monitor','assess','compromised'].includes(value)?value:''}">${escapeHtml(value)}</span>`;
const number = value => Number(value).toLocaleString();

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
  if (response.status === 401 && path !== 'login' && path !== 'session') {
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

function setAuthUI(isAuthed) {
  authenticated = isAuthed;
  document.querySelector('#public-nav').hidden = isAuthed;
  document.querySelector('#app-nav').hidden = !isAuthed;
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

function renderLogin() {
  content.innerHTML = `
    <section class="login-page">
      <div class="card login-card">
        <div class="login-mark">❄</div>
        <h1>Welcome to FrostGuard</h1>
        <p>Sign in to access your cold-chain workspace.</p>
        <form id="login-form">
          <label>Username
            <input name="username" autocomplete="username" placeholder="Enter username" required>
          </label>
          <label>Password
            <input name="password" type="password" autocomplete="current-password" placeholder="Enter password" required>
          </label>
          <p id="login-error" role="alert"></p>
          <button class="primary" type="submit">Sign in</button>
        </form>
        <button class="link-btn" type="button" data-public-go="home">← Back to Home</button>
      </div>
    </section>`;
  document.querySelector('#login-form').onsubmit = async event => {
    event.preventDefault();
    const errorEl = document.querySelector('#login-error');
    errorEl.textContent = '';
    const submit = event.target.querySelector('button[type="submit"]');
    submit.disabled = true;
    try {
      const user = await api('login', {
        method: 'POST',
        body: JSON.stringify(Object.fromEntries(new FormData(event.target))),
      });
      await startSession(user);
    } catch (error) {
      errorEl.textContent = error.message;
      submit.disabled = false;
    }
  };
}

function batchTable(items) {
  if (!items.length) return '<div class="empty">No batches match this search.</div>';
  return `<div class="table-wrap"><table><thead><tr><th>BATCH / PRODUCT</th><th>LOCATION</th><th>INTEGRITY</th><th>CPIS</th><th>SHELF LIFE</th></tr></thead><tbody>${items.map(row=>`<tr><td><button class="link" data-batch="${escapeHtml(row.batch_id)}">${escapeHtml(row.batch_id)}</button><small>${escapeHtml(row.product_name)}</small></td><td>${escapeHtml(row.facility_name)}</td><td>${badge(row.risk_tier)}</td><td>${Number(row.cpis_value).toFixed(3)}</td><td>${number(row.effective_remaining_days)} days</td></tr>`).join('')}</tbody></table></div>`;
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
      <td>${time}</td>
      <td><button class="link" data-batch="${escapeHtml(row.batch_id)}">${escapeHtml(row.batch_id)}</button><small>${escapeHtml(row.product_name)}</small></td>
      <td>${location}</td>
      <td><span class="badge">${shipment ? 'Shipment interval' : 'Sensor observation'}</span></td>
      <td>${shipment ? '—' : Number(row.temperature_c).toFixed(2) + ' °C'}</td>
    </tr>`;
  }).join('');
  return `<div class="table-wrap"><table><caption class="sr-only">Recorded batch locations and shipment intervals in UTC</caption>
    <thead><tr><th>RECORDED TIME · UTC</th><th>BATCH / PRODUCT</th><th>FACILITY / ROUTE</th><th>EVIDENCE</th><th>TEMPERATURE</th></tr></thead>
    <tbody>${body}</tbody></table></div>`;
}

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
  content.innerHTML = `<section class="card filter-panel" aria-label="${history ? 'Location history' : 'Batch inventory'} filters">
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

  const titles={overview:'Cold-chain overview',batches:'Batch inventory',history:'Batch location history',readings:'Sensor feed','live-assessments':'Live assessments',events:'Sensor events',quarantine:'Quarantine management',audit:'Audit trail'};
  document.querySelector('#title').textContent=titles[view];
  document.querySelector('#subtitle').textContent = view === 'history' ? 'Find recorded batch locations and shipment intervals by place and time.' : 'Browse your cold-chain records with filters and sorting.';
  document.querySelector('#section').textContent=view.toUpperCase();
  document.querySelectorAll('#app-nav button[data-view]').forEach(button=>button.classList.toggle('active',button.dataset.view===view));
  try {
    if(view==='overview') {
      const [overview,batches]=await Promise.all([api('overview'),api('batches?tier=assess')]);
      if (generation !== renderGeneration) return;
      const c=overview.counts;
      content.innerHTML=`<div class="stats">${[['Total batches',number(c.batches),'Across the cold-chain network'],['Intact batches',number(c.intact),'Within the highest integrity tier'],['Need attention',number(c.attention),'Assessment or quarantine'],['Average CPIS',Number(c.average_cpis).toFixed(3),'Product-specific weighted score']].map(([label,value,hint])=>`<div class="card"><label>${label}</label><div class="number">${value}</div><div class="hint">${hint}</div></div>`).join('')}</div><div class="grid"><div class="card"><h2>Integrity distribution</h2>${overview.tiers.map(item=>`<div class="bar-row"><span>${badge(item.risk_tier)}</span><div class="bar"><i style="width:${Number(item.count)/Number(c.batches)*100}%"></i></div><strong>${item.count}</strong></div>`).join('')}</div><div class="card"><h2>Network snapshot</h2><div class="summary-list"><div><label>Facilities</label><strong>${overview.facilities}</strong></div><div><label>Sensor readings</label><strong>${number(overview.observations)}</strong></div><div><label>SQL database</label><strong>MySQL</strong></div><div><label>Telemetry store</label><strong>MongoDB</strong></div></div><p style="margin-top:26px">Historical source data is anchored to June 2024. Imported risk assessments retain their original evidence and timestamps.</p></div></div><h2>Batches requiring assessment</h2>${batchTable(batches.items)}`;
    } else if (view === 'batches' || view === 'history') {
      await renderExplorer(view, generation);
    } else {
      const data=await api(view);
      if (generation !== renderGeneration) return;
      const columns=view==='live-assessments'?['batch_id','recorded_at','cpis_value','risk_tier','ersl_days','mkt_celsius']:view==='readings'?['batch_id','device_id','recorded_at','temperature_c','humidity_pct','source']:view==='events'?['event_id','event_type','severity','detected_at','breach_duration_min']:view==='audit'?['id','actor','action','batch_id','detail','created_at']:['batch_id','product_name','status','reason'];
      content.innerHTML=data.items.length?`<div class="table-wrap"><table><thead><tr>${columns.map(col=>`<th>${col.replaceAll('_',' ').toUpperCase()}</th>`).join('')}${view==='quarantine' && !activeDataset.read_only?'<th>ACTIONS</th>':''}</tr></thead><tbody>${data.items.map(row=>`<tr>${columns.map(col=>`<td>${escapeHtml(row[col])}</td>`).join('')}${view==='quarantine' && !activeDataset.read_only?`<td class="actions">${(row.status==='pending'?['acknowledged']:row.status==='acknowledged'?['released','discarded']:[]).map(status=>`<button data-order="${row.id}" data-version="${row.version}" data-status="${status}">${status}</button>`).join('')}</td>`:''}</tr>`).join('')}</tbody></table></div>`:'<div class="card empty">No records yet.</div>';
    }
    if (generation !== renderGeneration) return;
    if(view==='readings' && !activeDataset.read_only) {
      content.insertAdjacentHTML('afterbegin', `<details class="card" style="margin-bottom:20px"><summary>Submit a sensor reading</summary><form id="ingest-form" class="sensor-form"><label>Batch ID<input name="batch_id" required placeholder="Existing batch ID"></label><label>Device ID<input name="device_id" required maxlength="100"></label><label>Recorded time (local)<input name="recorded_at" type="datetime-local" required></label><label>Interval duration (minutes)<input name="duration_minutes" type="number" value="10" min="0.01" max="1440" step="any" required></label><label>Temperature (°C)<input name="temperature_c" type="number" step="any" min="-273.14" required></label><label>Humidity (%)<input name="humidity_pct" type="number" min="0" max="100" step="any" required></label><label>Light (lux)<input name="light_lux" type="number" min="0" step="any" required></label><label>Shock (g)<input name="shock_g" type="number" min="0" step="any" required></label><button class="primary">Submit reading</button></form><p>Exposure calculations use the documented prototype calibration and the declared interval duration.</p></details>`);
      document.querySelector('#ingest-form').onsubmit=async event=>{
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
        } catch(error){if (submittedGeneration === datasetGeneration) {showError(error);submit.disabled=false;}}
      };
    }
  } catch(error){if (generation === renderGeneration) showError(error);}
}

async function openBatch(id) {
  const generation = datasetGeneration;
  try {
    const data=await api('batches/'+encodeURIComponent(id)), b=data.batch;
    if (generation !== datasetGeneration) return;
    document.querySelector('#detail-content').innerHTML=`<div class="detail-heading"><p class="eyebrow">BATCH DETAIL</p><h2>${escapeHtml(b.product_name)}</h2><p>${escapeHtml(id)} · ${escapeHtml(b.facility_name)}</p>${badge(b.risk_tier)}</div><div class="grid"><div class="card"><label>CPIS</label><div class="number">${Number(b.cpis_value).toFixed(3)}</div><label>Remaining shelf life</label><div class="number">${number(b.effective_remaining_days)} <small>days</small></div></div><div class="card"><h2>Stress profile</h2>${data.stress.length?['thermal','humidity','light','mechanical','age'].map(factor=>`<div class="bar-row"><span>${factor}</span><div class="bar"><i style="width:${Math.max(0,Math.min(100,Number(data.stress[0][factor+'_stress'])*100))}%"></i></div><span>${Number(data.stress[0][factor+'_stress']).toFixed(2)}</span></div>`).join(''):'No assessment'}</div></div><h2>Temperature history</h2>${data.readings.length?'<canvas id="temperature" width="1000" height="280" role="img" aria-label="Temperature history chart"></canvas>':'<p>No telemetry is available for this batch.</p>'}<p>Sensor review flags · ${escapeHtml(data.sensor_flags.join(', ')||'None detected')}</p><h2>Risk propagation</h2><p>${data.risk.length} displayed assessments · ${data.shipments.length} shipments · ${data.children.length} child batches</p><div class="table-wrap"><table><thead><tr><th>EVENT</th><th>PATH</th><th>RISK</th></tr></thead><tbody>${data.risk.map(row=>`<tr><td>${escapeHtml(row.source_event_id)}</td><td>${escapeHtml(row.propagation_path)}</td><td>${badge(row.risk_tier)}</td></tr>`).join('')}</tbody></table></div>`;
    document.querySelector('#detail').showModal();
    if(data.readings.length) drawChart(data.readings);
  } catch(error){if (generation === datasetGeneration) showError(error);}
}

function drawChart(readings) {
  const canvas=document.querySelector('#temperature'),ctx=canvas.getContext('2d');
  const values=readings.map(row=>Number(row.temperature_c)), low=Math.min(...values)-1,high=Math.max(...values)+1;
  ctx.font='18px Arial';ctx.lineWidth=1;
  for(let i=0;i<=4;i++){let y=20+i*52;ctx.strokeStyle='#e5edf5';ctx.beginPath();ctx.moveTo(65,y);ctx.lineTo(980,y);ctx.stroke();ctx.fillStyle='#71849a';ctx.fillText((high-(high-low)*i/4).toFixed(1)+'°',5,y+6);}
  ctx.strokeStyle='#16845b';ctx.lineWidth=3;ctx.beginPath();values.forEach((value,index)=>{let x=65+index/Math.max(1,values.length-1)*915,y=20+(high-value)/(high-low)*208;index?ctx.lineTo(x,y):ctx.moveTo(x,y);});ctx.stroke();ctx.fillText(`${values.length} observations in chronological order`,65,265);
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
  view = 'home';
  render();
};

api('session')
  .then(startSession)
  .catch(error => {
    setAuthUI(false);
    view = 'home';
    render();
    if (error.status && error.status !== 401) showError(error);
  });

setInterval(() => {
  if (authenticated && !document.hidden && !document.querySelector('details[open]') && !document.querySelector('#detail').open && ['overview', 'readings', 'events'].includes(view)) {
    render();
  }
}, 30000);
