// Phase 4 views: alerts, expiring batches and CSV upload, users and access, live scores, and the extra sections of the batch detail.
// Loaded after app.js and uses its helpers (api, badge, escapeHtml, content, number, formatDateTime).
const OPS_VIEWS = ['alerts', 'expiring', 'users'];
const OPS_TITLES = {alerts: 'Alerts and incidents', expiring: 'Expiring batches', users: 'Users and access'};
let userRole = 'viewer', alertState = 'unacknowledged', expiringDays = 30;
const canAck = () => ['admin', 'quality_manager', 'warehouse_officer'].includes(userRole);
const post = (path, body = {}) => api(path, {method: 'POST', body: JSON.stringify(body)});
const sevBadge = value => badge(value);
const csvLink = (kind, label, extra = '') => `<a class="link-btn" href="${API_BASE}/api/export/${kind}.csv${extra}" download>${label}</a>`;
const staleNote = () => activeDataset.read_only ? '<p class="hint" style="margin:0 0 12px">Alerts, trips and users belong to the original workspace and are shown from it, whichever dataset is selected.</p>' : '';

async function renderOps(name, generation) {
  document.querySelector('#title').textContent = OPS_TITLES[name];
  document.querySelector('#subtitle').textContent = {alerts: 'Incidents raised by the early-warning rules and models. Simulated trips.', expiring: 'Batches close to their expiry date, with export and CSV upload.', users: 'Roles, password reset and your own password.'}[name];
  if (name === 'alerts') await renderAlerts(generation);
  else if (name === 'expiring') await renderExpiring(generation);
  else await renderUsers(generation);
}

async function renderAlerts(generation) {
  const d = await api(`alerts?state=${alertState}&limit=200`);
  if (generation !== renderGeneration) return;
  const c = d.counts;
  content.innerHTML = `${staleNote()}
    <div class="stats">
      <article class="card kpi-error"><div class="kpi-head"><label>Waiting for acknowledgement</label></div><div class="number">${number(c.unacknowledged)}</div><div class="hint">of ${number(c.total)} incidents</div></article>
      <article class="card kpi-warn"><div class="kpi-head"><label>Escalated</label></div><div class="number">${number(c.escalated)}</div><div class="hint">unacknowledged after ${d.escalation_minutes} min (policy value)</div></article>
    </div>
    <div class="table-card">
      <div class="table-card-head"><h2>Incidents</h2>
        <span class="actions">
          <select id="alert-state">${['unacknowledged', 'acknowledged', 'all'].map(s => `<option value="${s}" ${s === alertState ? 'selected' : ''}>${s}</option>`).join('')}</select>
          ${['admin', 'quality_manager'].includes(userRole) ? '<button id="notify" type="button">Email critical incidents</button>' : ''}
          ${csvLink('alerts', 'Export CSV')}
        </span></div>
      ${d.items.length ? `<div class="overflow-x-auto"><table><thead><tr><th>#</th><th>Batch</th><th>Severity</th><th>Events</th><th>Level</th><th>Status</th><th></th></tr></thead><tbody>${d.items.map(r => `<tr>
        <td class="mono">${r.incident_id}</td>
        <td><button class="link" data-batch="${escapeHtml(r.batch_id)}">${escapeHtml(r.batch_id)}</button><br><small>${escapeHtml(r.product_name)}${r.high_value ? ' · <strong>high value</strong>' : ''}</small></td>
        <td>${sevBadge(r.severity)}</td><td>${r.events}${Number(r.forecasts) ? ` <small>(${r.forecasts} forecast)</small>` : ''}</td>
        <td>${r.escalation_level ? `<span class="badge critical">escalated ${r.escalation_level}</span>` : '—'}</td>
        <td>${r.acknowledged_at ? `acknowledged by ${escapeHtml(r.acknowledged_by)}` : 'open'}</td>
        <td class="actions"><button data-incident="${r.incident_id}">Details</button>${!r.acknowledged_at && canAck() ? `<button class="primary" data-ack="${r.incident_id}">Acknowledge</button>` : ''}</td></tr>`).join('')}</tbody></table></div>` : '<div class="empty">No incidents in this view.</div>'}
    </div>`;
  document.querySelector('#alert-state').onchange = e => { alertState = e.target.value; render(); };
  content.querySelectorAll('[data-ack]').forEach(b => b.onclick = async () => { try { await post(`alerts/${b.dataset.ack}/acknowledge`); render(); } catch (e) { showError(e); } });
  content.querySelectorAll('[data-incident]').forEach(b => b.onclick = () => openIncident(b.dataset.incident));
  const n = document.querySelector('#notify');
  if (n) n.onclick = async () => { try { const r = await post('alerts/notify'); document.querySelector('#message').textContent = r.queued ? `${r.queued} email message(s) ${r.smtp_configured ? 'sent' : 'saved to the outbox (no mail server set)'}.` : (r.note || 'Nothing new to send.'); } catch (e) { showError(e); } };
}

async function openIncident(id) {
  try {
    const d = await api('alerts/' + id), i = d.incident;
    document.querySelector('#detail-content').innerHTML = `<div class="detail-heading"><div><p class="eyebrow">Incident ${i.incident_id}</p><h2 class="mono" style="font-size:20px">${escapeHtml(i.batch_id)}</h2><p>${escapeHtml(i.product_name)} ${sevBadge(i.severity)}</p></div></div>
      <div class="table-wrap"><table><thead><tr><th>Time</th><th>Type</th><th>Severity</th><th>Why</th></tr></thead><tbody>${d.events.map(e => `<tr><td class="mono">${formatDateTime(e.detected_at)}</td><td>${escapeHtml(e.event_type)}</td><td>${sevBadge(e.severity)}</td><td>${escapeHtml(e.reason)}</td></tr>`).join('')}</tbody></table></div>
      <h3 style="margin-top:18px">Report</h3><pre style="white-space:pre-wrap;font-size:13px">${escapeHtml(d.summary)}</pre>
      <button id="print-incident" type="button" class="primary">Print or save as PDF</button>`;
    document.querySelector('#print-incident').onclick = () => {
      let area = document.querySelector('#print-area'); if (!area) { area = document.createElement('div'); area.id = 'print-area'; document.body.appendChild(area); }
      area.innerHTML = `<h1>FrostGuard incident ${i.incident_id}</h1><p>Simulated data</p><pre style="white-space:pre-wrap">${escapeHtml(d.summary)}</pre>`; window.print();
    };
    document.querySelector('#detail').showModal();
  } catch (e) { showError(e); }
}

async function renderExpiring(generation) {
  const d = await api(`expiring?days=${expiringDays}`);
  if (generation !== renderGeneration) return;
  content.innerHTML = `
    <div class="table-card">
      <div class="table-card-head"><h2>Expiring within <select id="exp-days">${[30, 60, 90, 180, 365].map(n => `<option ${n === expiringDays ? 'selected' : ''}>${n}</option>`).join('')}</select> days of ${d.reference_date}</h2>
        <span class="actions">${csvLink('expiring', 'Export CSV', '?days=' + expiringDays)} ${csvLink('batches', 'Export all batches')}</span></div>
      ${d.items.length ? `<div class="overflow-x-auto"><table><thead><tr><th>Batch</th><th>Product</th><th>Expires</th><th>Days left</th><th>Tier</th></tr></thead><tbody>${d.items.map(r => `<tr><td><button class="link" data-batch="${escapeHtml(r.batch_id)}">${escapeHtml(r.batch_id)}</button></td><td>${escapeHtml(r.product_name)}</td><td class="mono">${String(r.expiry_date).slice(0, 10)}</td><td class="mono">${r.days_left}</td><td>${badge(r.risk_tier)}</td></tr>`).join('')}</tbody></table></div>` : '<div class="empty">Nothing expires in this window.</div>'}
      <p class="hint" style="padding:12px">${escapeHtml(d.note)}</p>
    </div>
    <div class="card" style="margin-top:18px"><h2>Upload sensor readings (CSV)</h2>
      <p>Columns: batch_id, device_id, recorded_at (with time zone), temperature_c, humidity_pct, light_lux, shock_g, optional duration_minutes. Up to 500 rows. Check first, then import.</p>
      ${['admin', 'warehouse_officer'].includes(userRole) && !activeDataset.read_only ? `<input type="file" id="csv-file" accept=".csv,text/csv"> <button id="csv-check" type="button">Check file</button> <button id="csv-import" type="button" class="primary" disabled>Import</button><div id="csv-result" style="margin-top:10px"></div>` : '<p>Your role or the selected dataset does not allow uploads.</p>'}
    </div>`;
  document.querySelector('#exp-days').onchange = e => { expiringDays = Number(e.target.value); render(); };
  const file = document.querySelector('#csv-file'); if (!file) return;
  const run = async dry => {
    const f = file.files[0]; if (!f) return showError(new Error('Choose a CSV file first'));
    const r = await post('upload/readings', {csv: await f.text(), dry_run: dry});
    document.querySelector('#csv-result').innerHTML = `<p><strong>${r.accepted}</strong> of ${r.rows} rows ${dry ? 'are valid' : 'imported'}${r.rejected ? `, <strong>${r.rejected}</strong> rejected` : ''}.</p>${r.errors.length ? `<ul>${r.errors.map(e => `<li>line ${e.line}: ${escapeHtml(e.error)}</li>`).join('')}</ul>` : ''}`;
    document.querySelector('#csv-import').disabled = !(dry && r.accepted > 0);
  };
  document.querySelector('#csv-check').onclick = () => run(true).catch(showError);
  document.querySelector('#csv-import').onclick = () => run(false).catch(showError);
}

async function renderUsers(generation) {
  const admin = userRole === 'admin', d = admin ? await api('users') : {items: [], roles: []};
  if (generation !== renderGeneration) return;
  content.innerHTML = `
    ${admin ? `<div class="table-card"><div class="table-card-head"><h2>Accounts</h2><span class="tag-pill mono">${d.items.length}</span></div>
      <div class="overflow-x-auto"><table><thead><tr><th>User</th><th>Email</th><th>Role</th><th></th></tr></thead><tbody>${d.items.map(u => `<tr><td class="mono">${escapeHtml(u.username)}</td><td>${escapeHtml(u.email)}</td>
        <td><select data-role-for="${escapeHtml(u.username)}">${d.roles.map(r => `<option ${r === u.role ? 'selected' : ''}>${r}</option>`).join('')}</select></td>
        <td class="actions"><button data-reset="${escapeHtml(u.username)}">Reset password</button></td></tr>`).join('')}</tbody></table></div>
      <div id="reset-result" style="padding:12px"></div></div>` : '<div class="card"><p>Only admins can manage accounts.</p></div>'}
    <div class="card" style="margin-top:18px;max-width:420px"><h2>Change my password</h2>
      <form id="pw-form"><label>Current password<input type="password" name="current_password" required autocomplete="current-password"></label>
      <label>New password (5 or more characters)<input type="password" name="new_password" required minlength="5" autocomplete="new-password"></label><button class="primary" type="submit">Change password</button></form></div>`;
  content.querySelectorAll('[data-role-for]').forEach(s => s.onchange = async () => { try { await post(`users/${encodeURIComponent(s.dataset.roleFor)}/role`, {role: s.value}); document.querySelector('#message').textContent = `Role of ${s.dataset.roleFor} set to ${s.value}.`; } catch (e) { showError(e); render(); } });
  content.querySelectorAll('[data-reset]').forEach(b => b.onclick = async () => { try { const r = await post(`users/${encodeURIComponent(b.dataset.reset)}/reset-password`); document.querySelector('#reset-result').innerHTML = `Temporary password for <strong>${escapeHtml(r.username)}</strong>: <code class="mono">${escapeHtml(r.temporary_password)}</code> (${escapeHtml(r.note)})`; } catch (e) { showError(e); } });
  document.querySelector('#pw-form').onsubmit = async e => { e.preventDefault(); try { await post('password', Object.fromEntries(new FormData(e.target))); e.target.reset(); document.querySelector('#message').textContent = 'Password changed.'; } catch (err) { showError(err); } };
}

// ---- overview: live scores ----
async function renderLiveScores(generation) {
  try {
    const s = await api('live-scores'); if (generation !== renderGeneration) return;
    const sev = Object.fromEntries(s.open_events_by_severity.map(r => [r.severity, r.count]));
    const el = document.createElement('div');
    el.innerHTML = `<div class="section-title-row"><h2>Early-warning scores</h2><span class="tag-pill mono">simulated trips</span></div>
      <div class="stats">
        <article class="card kpi-error"><div class="kpi-head"><label>Critical events</label></div><div class="number">${number(sev.critical || 0)}</div><div class="hint">${number(sev.high || 0)} high · ${number(sev.medium || 0)} medium</div></article>
        <article class="card kpi-warn"><div class="kpi-head"><label>Incidents to acknowledge</label></div><div class="number">${number(s.incidents.unacknowledged)}</div><div class="hint">${number(s.incidents.escalated)} escalated</div></article>
        <article class="card"><div class="kpi-head"><label>High-value batches at risk</label></div><div class="number">${number(s.high_value_batches_unacknowledged)}</div><div class="hint">with an open incident</div></article>
        <article class="card"><div class="kpi-head"><label>Forecast warnings</label></div><div class="number">${number(s.forecast_alerts)}</div><div class="hint">breach expected within 120 min</div></article>
      </div><p class="hint"><button type="button" class="link-btn" data-go-view="alerts" style="margin:0;padding:0">Open alerts →</button></p>`;
    content.prepend(el);
  } catch (e) { /* the overview still works without the early-warning tables */ }
}

// ---- batch detail extras ----
function drawSeries(id, values, label) {
  const canvas = document.querySelector('#' + id); if (!canvas || !values.length) return;
  const ctx = canvas.getContext('2d'), lo = Math.min(...values), hi = Math.max(...values), span = (hi - lo) || 1;
  ctx.clearRect(0, 0, 1000, 160); ctx.font = '16px Arial'; ctx.fillStyle = '#224A73'; ctx.strokeStyle = '#256EC7'; ctx.lineWidth = 2; ctx.beginPath();
  values.forEach((v, i) => { const x = 65 + i / Math.max(1, values.length - 1) * 915, y = 15 + (hi - v) / span * 100; i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }); ctx.stroke();
  ctx.fillText(hi.toFixed(2), 5, 20); ctx.fillText(lo.toFixed(2), 5, 118); ctx.fillText(label, 65, 150);
}
function riskGraph(g) {
  const W = 640, H = 340, cx = W / 2, cy = H / 2, others = g.nodes.filter(n => !n.root), pos = {};
  g.nodes.filter(n => n.root).forEach(n => pos[n.batch_id] = [cx, cy]);
  others.forEach((n, i) => { const a = 2 * Math.PI * i / Math.max(1, others.length); pos[n.batch_id] = [cx + Math.cos(a) * 250, cy + Math.sin(a) * 135]; });
  const fill = n => n.incidents ? '#C0392B' : ({intact: '#2E8B57', monitor: '#E0A100', assess: '#E67E22', compromised: '#C0392B'}[n.risk_tier] || '#7A8CA3');
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Risk spread graph" style="width:100%;max-width:${W}px">
    ${g.edges.map(e => pos[e.source] && pos[e.target] ? `<line x1="${pos[e.source][0]}" y1="${pos[e.source][1]}" x2="${pos[e.target][0]}" y2="${pos[e.target][1]}" stroke="#4A6B8A" stroke-width="2" ${e.type === 'shared_vehicle' ? 'stroke-dasharray="6 5"' : ''}/>` : '').join('')}
    ${g.nodes.map(n => `<g data-graph-batch="${escapeHtml(n.batch_id)}" style="cursor:pointer"><circle cx="${pos[n.batch_id][0]}" cy="${pos[n.batch_id][1]}" r="${n.root ? 15 : 10}" fill="${fill(n)}" stroke="#13355B" stroke-width="${n.root ? 3 : 1}"><title>${escapeHtml(n.batch_id)} · ${escapeHtml(n.product_name)} · ${escapeHtml(n.risk_tier)} · ${n.incidents} incident(s)</title></circle>
      <text x="${pos[n.batch_id][0]}" y="${pos[n.batch_id][1] + (n.root ? 30 : 24)}" font-size="9" text-anchor="middle" fill="#224A73">${escapeHtml(n.batch_id.slice(-9))}</text></g>`).join('')}</svg>
    <p class="hint">Solid line: recorded batch split. Dashed: carried by the same vehicle at the same time. Red: batch with an incident or compromised tier. ${escapeHtml(g.note)}</p>`;
}
async function enrichBatch(id, data, generation) {
  const box = document.querySelector('#detail-content'); if (!box) return;
  const extra = document.createElement('div');
  const safe = p => api(p).catch(() => null);
  const [threats, summary, graph, ersl, lineage, near, label] = await Promise.all([safe(`batches/${encodeURIComponent(id)}/threats`), safe(`batches/${encodeURIComponent(id)}/sensor-summary`), safe(`batches/${encodeURIComponent(id)}/graph`), safe(`batches/${encodeURIComponent(id)}/ersl`), safe(`batches/${encodeURIComponent(id)}/lineage`), safe(`batches/${encodeURIComponent(id)}/nearest-facility`), safe(`batches/${encodeURIComponent(id)}/barcode`)]);
  if (generation !== datasetGeneration) return;
  const r = data.readings;
  extra.innerHTML = `
    ${threats ? `<div class="section-title-row"><h2>Early-warning scores</h2>${threats.high_value ? `<span class="badge critical">high value · ${escapeHtml(threats.high_value_reason)}</span>` : ''}</div>
      ${threats.events.length ? `<div class="table-wrap"><table><thead><tr><th>Time</th><th>Type</th><th>Severity</th><th>Why</th></tr></thead><tbody>${threats.events.map(e => `<tr><td class="mono">${formatDateTime(e.detected_at)}</td><td>${escapeHtml(e.event_type)}</td><td>${badge(e.severity)}</td><td>${escapeHtml(e.reason)}</td></tr>`).join('')}</tbody></table></div>` : '<p>No threat events for this batch.</p>'}` : ''}
    <div class="section-title-row"><h2>Humidity, light and shock</h2></div>
    ${r.length ? ['humidity_pct', 'light_lux', 'shock_g'].map(k => `<canvas id="series-${k}" width="1000" height="160" role="img" aria-label="${k} history"></canvas>`).join('') : '<p>No telemetry.</p>'}
    ${summary ? `<div class="section-title-row"><h2>Sensor summary (MongoDB aggregation)</h2></div><div class="summary-list">${[['Readings', summary.n], ['Temperature min / avg / max', `${summary.temp_min} / ${summary.temp_avg} / ${summary.temp_max} °C`], ['Average humidity', summary.hum_avg + ' %'], ['Peak light', summary.light_max + ' lux'], ['Peak shock', summary.shock_max + ' g'], ['Readings in excursion', summary.excursions]].map(([k, v]) => `<div><label>${k}</label><strong class="mono">${escapeHtml(v)}</strong></div>`).join('')}</div>` : ''}
    ${ersl && ersl.result ? `<div class="section-title-row"><h2>Shelf life by stored procedure</h2></div><div class="summary-list"><div><label>sp_evaluate_ersl at ${ersl.reference_date}, penalty ${ersl.penalty_per_unit} d/unit</label><strong class="mono">${Number(ersl.result.ersl_days).toFixed(1)} days left of ${ersl.result.original_remaining_days}</strong></div><div><label>sp_lineage descendants</label><strong class="mono">${lineage ? lineage.items.length - 1 : '—'}</strong></div></div><p class="hint">${escapeHtml(ersl.note)}</p>` : ''}
    ${graph && graph.nodes.length > 1 ? `<div class="section-title-row"><h2>Risk-spread graph</h2></div>${riskGraph(graph)}` : ''}
    ${near ? `<div class="section-title-row"><h2>If this batch must be moved</h2></div>
      <p class="hint">Nearest facility that can take ${Number(near.quantity).toLocaleString()} doses (${escapeHtml(near.needs)} product): backup power, matching temperature type, free space. Measured from ${escapeHtml(near.from.source)}; straight-line distance.</p>
      ${near.nearest_any && !near.nearest_any.suitable ? `<p class="hint">Nearest facility overall, ${escapeHtml(near.nearest_any.name)} (${near.nearest_any.distance_km} km), is not suitable: ${escapeHtml(near.nearest_any.why_not)}.</p>` : ''}
      <div class="table-wrap"><table><thead><tr><th>Facility</th><th>Type</th><th>Distance</th><th>Zone</th><th>Free doses</th></tr></thead><tbody>${near.recommended.map(f => `<tr><td>${escapeHtml(f.name)}</td><td>${escapeHtml(f.type)}</td><td class="mono">${f.distance_km} km</td><td>${escapeHtml(f.zone.zone_label)}</td><td class="mono">${Number(f.zone.free_vials).toLocaleString()}</td></tr>`).join('') || '<tr><td colspan="5">No facility can take this batch.</td></tr>'}</tbody></table></div>` : ''}
    ${label ? `<p class="hint">Label code for scanning at loading and delivery: <span class="mono">${escapeHtml(label.code)}</span> (${escapeHtml(label.protected_by)})</p>` : ''}`;
  box.appendChild(extra);
  ['humidity_pct', 'light_lux', 'shock_g'].forEach(k => drawSeries('series-' + k, r.map(x => Number(x[k])).filter(Number.isFinite), k.replace('_', ' ')));
  extra.querySelectorAll('[data-graph-batch]').forEach(g => g.onclick = () => openBatch(g.dataset.graphBatch));
}
