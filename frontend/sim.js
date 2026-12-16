/* FrostGuard live simulation screen (Phase 6: plan items A1-A7 and G8).
   Live mode drives a simulated trip on the backend (/api/sim, backend/simulation.py). Recording mode plays a saved file with no backend
   at all (frontend/demo.html, the offline backup). Everything shown here is SIMULATED; nothing is written to the database. */
(function () {
  const E = v => String(v ?? '—').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const COLOR = {green: '#1E8E3E', amber: '#E8A100', red: '#C62828'};
  const LEVEL_TEXT = {green: 'Safe', amber: 'Warning', red: 'Breach'};
  const TYPE = {manufacturer: {shape: 'square', color: '#5B3FC4', label: 'Manufacturer'}, warehouse: {shape: 'diamond', color: '#1D5BA8', label: 'Cold store'},
                hub: {shape: 'triangle', color: '#0F7C7C', label: 'Distribution hub'}, clinic: {shape: 'circle', color: '#B5487A', label: 'Hospital / clinic'}};
  const RULE_TEXT = {temperature_out_of_range: 'Temperature out of range', breach_forecast: 'Breach forecast (model)', route_deviation: 'Route deviation', long_stop: 'Unplanned long stop',
                     door_light_persistent: 'Light in a sealed container', impact: 'Impact above product limit', signal_silence: 'Signal silence', frozen_sensor: 'Frozen sensor',
                     speed_jump: 'Impossible position jump', replayed_readings: 'Replayed readings'};
const TRUCK = '<g transform="translate(-10,-7)" fill="#fff"><rect x="0" y="2" width="13" height="9" rx="1"/><path d="M13 5h4l3 3v3h-7z"/><circle cx="4" cy="12.5" r="2"/><circle cx="15" cy="12.5" r="2"/></g>';   // drawn, not a font icon, so it works offline
  const SPEEDS = [1, 2, 4, 10, 30];                     // samples per second; one sample is 10 simulated minutes
  const S = {mode: 'setup', opts: null, meta: null, facilities: [], ticks: [], frames: [], alerts: [], state: null, timer: null, busy: false, speed: 4, playing: false,
             replayAt: 0, zoom: 'route', root: null, standalone: false, scan: null, form: null, scenarioTriggers: [], error: ''};
  window.FrostSim = S;

  const callApi = (path, body) => window.api ? window.api(path, body === undefined ? {} : {method: 'POST', body: JSON.stringify(body)}) : Promise.reject(new Error('No backend in recording mode'));
  const fmtClock = iso => { if (!iso) return '—'; const d = new Date(iso); return d.toLocaleString('en-GB', {day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false}).replace(',', ''); };
  const hhmm = iso => iso ? String(iso).slice(11, 16) : '';
  const setHTML = (el, html) => { if (el && el.__html !== html) { el.innerHTML = html; el.__html = html; } };
  const q = sel => S.root ? S.root.querySelector(sel) : null;
  const viewIsSim = () => S.standalone || (typeof view === 'undefined') || view === 'simulation';
  const download = (name, data) => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 1)], {type: 'application/json'})); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); };

  // ------------------------------------------------------------------ entry points
  window.renderSim = async function (generation) {
    S.root = document.querySelector('#content'); S.standalone = false;
    document.querySelector('#title').textContent = 'Live simulation';
    document.querySelector('#subtitle').textContent = 'Load a refrigerated vehicle, drive it on a simulated 2024 clock, trigger faults and attacks, and watch the early warning react. Simulated data; nothing is saved.';
    document.querySelector('#section').textContent = 'SIMULATION';
    if (S.mode === 'setup') await renderSetup(generation); else mountRun();
  };
  window.playRecording = function (root, recording) {             // offline backup (frontend/demo.html)
    S.root = root; S.standalone = true; stop(); loadRecording(recording); mountRun(); startReplay();
  };

  // ------------------------------------------------------------------ setup (A1 choice of places, A2 loading)
  async function renderSetup(generation) {
    if (!S.opts) S.opts = await callApi('sim/options');
    if (typeof renderGeneration !== 'undefined' && generation !== renderGeneration) return;
    const o = S.opts, f = S.form || (S.form = {origin: '2', destination: '', vehicle: '', seed: 1, start: o.start.slice(0, 16), items: {}});
    const facOpt = (sel, withCount) => o.facilities.map(x => `<option value="${E(x.location_id)}" ${String(sel) === String(x.location_id) ? 'selected' : ''}>${E(x.name)} · ${E((TYPE[x.location_type] || {}).label || x.location_type)}${withCount ? ` · ${x.batches} batches` : ''}</option>`).join('');
    S.root.innerHTML = `
      <div class="card sim-setup">
        <div class="section-title-row"><h2>Saved demo scenarios</h2><span class="tag-pill">replayable</span></div>
        <div class="sim-scenarios">${o.scenarios.map(s => `<button data-sim="scenario" data-name="${E(s.name)}" title="${E(s.description)}"><strong>${E(s.title)}</strong><small>${E(s.description)}</small></button>`).join('') || '<p class="hint">No saved scenarios.</p>'}</div>
        <p class="hint">Or set up a trip yourself:</p>
        <div class="sim-form">
          <label>From<select id="sim-origin">${facOpt(f.origin, true)}</select></label>
          <label>To<select id="sim-dest"><option value="">Choose destination</option>${facOpt(f.destination, false)}</select></label>
          <label>Vehicle<select id="sim-vehicle"><option value="">Choose vehicle</option>${o.vehicles.map(v => `<option value="${E(v.vehicle_id)}" ${String(f.vehicle) === String(v.vehicle_id) ? 'selected' : ''}>${E(v.registration)} · ${E(v.vehicle_type)} · ${E(v.refrigeration_type)} · ${E(v.insulation_rating)} insulation · ${Number(v.max_load_vials).toLocaleString()} doses · ${E(v.assigned_driver)}</option>`).join('')}</select></label>
          <label>Departure (simulated)<input id="sim-start" type="datetime-local" value="${E(f.start)}"></label>
          <label>Seed<input id="sim-seed" type="number" min="0" value="${E(f.seed)}"></label>
        </div>
        <div id="sim-batch-table"><p class="hint">Loading batches…</p></div>
        <div id="sim-load-check" class="sim-load-check"></div>
        <div class="sim-actions"><button data-sim="check">Check load</button><button class="primary" data-sim="start">Load vehicle and start</button></div>
        <p class="hint">${E(o.note)} Learned models ${o.models ? 'loaded' : 'not loaded (rules only; run scripts/train_models.py)'}.</p>
      </div>`;
    bindRoot();
    ['#sim-origin', '#sim-dest', '#sim-vehicle', '#sim-start', '#sim-seed'].forEach(id => q(id).onchange = () => { readForm(); if (id === '#sim-origin') { f.items = {}; loadBatches(); } });
    loadBatches();
  }
  function readForm() {
    const f = S.form; f.origin = q('#sim-origin').value; f.destination = q('#sim-dest').value; f.vehicle = q('#sim-vehicle').value; f.start = q('#sim-start').value; f.seed = Number(q('#sim-seed').value || 0);
    S.root.querySelectorAll('[data-batch]').forEach(row => {
      const id = row.dataset.batch, on = row.querySelector('input[type=checkbox]').checked, doses = Number(row.querySelector('input[type=number]').value);
      if (on) f.items[id] = doses; else delete f.items[id];
    });
  }
  async function loadBatches() {
    const box = q('#sim-batch-table'); if (!box) return;
    try {
      const r = await callApi(`sim/batches?origin=${encodeURIComponent(S.form.origin)}`); S.batchRows = r.items;
      box.innerHTML = r.items.length ? `<div class="table-wrap sim-batch-wrap"><table><thead><tr><th></th><th>Batch</th><th>Product</th><th>Range</th><th>In stock</th><th>Doses to load</th></tr></thead><tbody>
        ${r.items.map(b => `<tr data-batch="${E(b.batch_id)}"><td><input type="checkbox" ${S.form.items[b.batch_id] ? 'checked' : ''} aria-label="Load ${E(b.batch_id)}"></td><td class="mono">${E(b.batch_id)} ${b.high_value ? '<span class="badge critical">high value</span>' : ''}</td>
          <td>${E(b.product)}</td><td class="mono">${b.temp_min_celsius} to ${b.temp_max_celsius} °C</td><td class="mono">${Number(b.quantity_current).toLocaleString()}</td>
          <td><input type="number" min="1" max="${b.quantity_current}" value="${S.form.items[b.batch_id] || Math.min(3000, Math.floor(b.quantity_current))}" style="width:110px"></td></tr>`).join('')}</tbody></table></div>`
        : '<p class="hint">No batches are stored at this facility.</p>';
      box.querySelectorAll('input').forEach(i => i.onchange = readForm);
    } catch (e) { box.innerHTML = `<p class="hint">${E(e.message)}</p>`; }
  }
  const itemsList = () => Object.entries(S.form.items).map(([batch_id, doses]) => ({batch_id, doses}));
  async function checkLoad() {
    readForm(); const box = q('#sim-load-check');
    if (!S.form.vehicle) { box.innerHTML = '<p class="sim-err">Choose a vehicle.</p>'; return null; }
    const r = await callApi('sim/check-load', {vehicle_id: S.form.vehicle, origin: S.form.origin, items: itemsList()});
    const veh = S.opts.vehicles.find(v => String(v.vehicle_id) === String(S.form.vehicle));
    const pct = veh ? Math.min(100, r.total_doses / veh.max_load_vials * 100) : 0;
    box.innerHTML = `<div class="sim-capacity"><label>Vehicle load ${Number(r.total_doses).toLocaleString()} of ${veh ? Number(veh.max_load_vials).toLocaleString() : '—'} doses</label><div class="bar"><i style="width:${pct}%;${pct >= 100 ? 'background:#C62828' : ''}"></i></div></div>
      ${r.errors.map(x => `<p class="sim-err">${E(x)}</p>`).join('')}${r.warnings.map(x => `<p class="sim-warn">${E(x)}</p>`).join('')}
      ${r.ok ? `<p class="sim-ok">Load is valid. Compartment set to ${r.set_range[0]} to ${r.set_range[1]} °C.</p>` : ''}`;
    return r;
  }
  async function start() {
    readForm();
    if (!S.form.destination) { q('#sim-load-check').innerHTML = '<p class="sim-err">Choose a destination.</p>'; return; }
    const chk = await checkLoad(); if (!chk || !chk.ok) return;
    await create([]);
  }
  async function create(triggers) {   // uses S.form; also used by Reset, which has no setup form on screen
    const items = itemsList();
    const codes = items.map(i => (S.batchRows.find(b => b.batch_id === i.batch_id) || {}).code).filter(Boolean);   // labels scanned at loading (G2)
    const r = await callApi('sim/sessions', {origin: S.form.origin, destination: S.form.destination, vehicle_id: S.form.vehicle, items, seed: S.form.seed,
                                             start: S.form.start.length === 16 ? S.form.start + ':00' : S.form.start, triggers, scan_codes: codes});
    beginSession(r);
  }
  function beginSession(r) {
    stop(); S.meta = r.meta; S.facilities = r.facilities; S.state = r.state; S.scan = r.scan; S.ticks = []; S.frames = []; S.alerts = []; S.mode = 'loading'; S.replayAt = 0; S.error = '';
    mountRun(); runLoadingAnimation();
  }
  async function runScenario(name) {
    const sc = await callApi(`sim/scenarios/${encodeURIComponent(name)}`);
    S.form = {origin: sc.origin, destination: sc.destination, vehicle: sc.vehicle_id, seed: sc.seed, start: sc.start.slice(0, 16), items: Object.fromEntries(sc.items.map(i => [i.batch_id, i.doses]))};
    S.batchRows = (await callApi(`sim/batches?origin=${encodeURIComponent(sc.origin)}`)).items;
    const r = await callApi('sim/sessions', {origin: sc.origin, destination: sc.destination, vehicle_id: sc.vehicle_id, items: sc.items, seed: sc.seed, start: sc.start, triggers: sc.triggers || [],
                                             scan_codes: sc.items.map(i => (S.batchRows.find(b => b.batch_id === i.batch_id) || {}).code).filter(Boolean)});
    beginSession(r);
  }

  // ------------------------------------------------------------------ run view
  function mountRun() {
    S.root.innerHTML = `
      <div class="card sim-top">
        <div class="sim-clock"><label>Simulated clock</label><strong id="sim-clock" class="mono">—</strong></div>
        <div id="sim-level" class="sim-level"></div>
        <div class="sim-progress"><label id="sim-progress-label">Route</label><div class="bar"><i id="sim-progress-bar"></i></div></div>
        <div class="sim-controls">
          <button data-sim="play" id="sim-play" class="primary">Play</button>
          <label class="sim-speed">Speed<select id="sim-speed">${SPEEDS.map(s => `<option value="${s}" ${s === S.speed ? 'selected' : ''}>${s}× (${s * 10} min/s)</option>`).join('')}</select></label>
          ${S.standalone ? '' : '<button data-sim="reset" title="Same vehicle, batches and seed, no triggers">Reset</button>'}
          <button data-sim="replay" title="Play this run again from the start">Replay</button>
          ${S.standalone ? '' : '<button data-sim="save-scenario" title="Setup, seed and triggers: replays exactly">Save scenario</button>'}
          <button data-sim="save-recording" title="Every frame: plays without the backend">Save recording</button>
          ${S.standalone ? '' : '<button data-sim="new">New setup</button>'}
        </div>
      </div>
      <div id="sim-banner" class="sim-banner" hidden></div>
      <div class="sim-grid">
        <div class="sim-main">
          <div class="card sim-map-card">
            <div class="section-title-row"><h2>Route map</h2><div><button data-sim="zoom" class="sim-small">${S.zoom === 'route' ? 'Show all facilities' : 'Zoom to route'}</button></div></div>
            <svg id="sim-map" viewBox="0 0 1000 600" role="img" aria-label="Map of facilities and the vehicle route"></svg>
            <div class="sim-legend">${Object.values(TYPE).map(t => `<span>${markerSvg(t, 7, 9, 9)}${t.label}</span>`).join('')}
              <span><i class="sim-line" style="background:${COLOR.green}"></i>Safe</span><span><i class="sim-line" style="background:${COLOR.amber}"></i>Warning</span><span><i class="sim-line" style="background:${COLOR.red}"></i>Breach</span>
              <span><i class="sim-line dashed"></i>Planned route</span><span><i class="sim-ghost"></i>True position (simulation only)</span></div>
            <p class="hint">Schematic map drawn from facility coordinates (no map tiles, works offline). Road distance is about 1.3× the straight line.</p>
          </div>
          <div class="card"><div id="sim-sensors" class="sim-sensors"></div><canvas id="sim-temp" width="1000" height="200" role="img" aria-label="Temperature during the trip"></canvas>
            <p class="hint">Solid line: temperature the server received, coloured by status. Purple dots: readings from a device that is not this vehicle's registered logger (kept, not used). Grey dashes: true temperature inside the box (simulation only). Shaded: active fault or attack.</p></div>
        </div>
        <aside class="sim-side">
          <div class="card" id="sim-threat"></div>
          <div class="card" id="sim-batches"></div>
          <div class="card" id="sim-triggers"></div>
          <div class="card" id="sim-facility" hidden></div>
          <div class="card" id="sim-alerts"></div>
        </aside>
      </div>`;
    bindRoot();
    q('#sim-speed').onchange = e => { S.speed = Number(e.target.value); };
    draw();
  }
  function bindRoot() {
    if (S.root.__simBound) return; S.root.__simBound = true;
    S.root.addEventListener('click', async e => {
      const b = e.target.closest('[data-sim]'); if (!b || !S.root.contains(b)) return;
      const act = b.dataset.sim;
      try {
        if (act === 'check') await checkLoad();
        else if (act === 'start') await start();
        else if (act === 'scenario') await runScenario(b.dataset.name);
        else if (act === 'play') togglePlay();
        else if (act === 'trigger') await trigger(b.dataset.kind);
        else if (act === 'reset') { stop(); await create([]); }
        else if (act === 'replay') startReplay();
        else if (act === 'save-scenario') download(`frostguard-scenario-${S.meta.id.slice(0, 8)}.json`, await callApi(`sim/sessions/${S.meta.id}/scenario`));
        else if (act === 'save-recording') download(`frostguard-recording-${S.meta.id.slice(0, 8)}.json`, recording());
        else if (act === 'new') { stop(); S.mode = 'setup'; await renderSetup(typeof renderGeneration !== 'undefined' ? renderGeneration : 0); }
        else if (act === 'zoom') { S.zoom = S.zoom === 'route' ? 'all' : 'route'; b.textContent = S.zoom === 'route' ? 'Show all facilities' : 'Zoom to route'; draw(); }
      } catch (err) { S.error = err.message; const m = document.querySelector('#message'); if (m) m.textContent = err.message; draw(); }
    });
  }
  function runLoadingAnimation() {
    const banner = q('#sim-banner'); const items = S.meta.items; let i = 0;
    const veh = S.meta.vehicle; const total = items.reduce((a, x) => a + Number(x.doses), 0);
    const paint = () => {
      const loaded = items.slice(0, i).reduce((a, x) => a + Number(x.doses), 0);
      banner.hidden = false;
      banner.innerHTML = `<h2>Loading ${E(veh.registration)} (${E(veh.vehicle_type)}, ${E(veh.refrigeration_type)} cooling, ${E(veh.insulation_rating)} insulation, driver ${E(veh.assigned_driver)})</h2>
        <div class="sim-cargo">${items.map((x, j) => `<div class="sim-crate ${j < i ? 'in' : ''}"><strong>${E(x.product)}</strong><span class="mono">${E(x.batch_id)}</span><span class="mono">${Number(x.doses).toLocaleString()} doses ${x.high_value ? '· high value' : ''}</span><small class="mono">${j < i ? '✓ scanned ' + E(x.code) : 'waiting for scan'}</small></div>`).join('')}</div>
        <div class="sim-capacity"><label>${Number(loaded).toLocaleString()} of ${Number(veh.max_load_vials).toLocaleString()} doses loaded · compartment ${S.meta.set_range[0]} to ${S.meta.set_range[1]} °C · ${S.meta.profile} early-warning profile</label><div class="bar"><i style="width:${Math.min(100, loaded / veh.max_load_vials * 100)}%"></i></div></div>
        ${i >= items.length ? `<p class="${S.scan && !S.scan.ok ? 'sim-err' : 'sim-ok'}">Label check: ${E(S.scan ? S.scan.message : 'not scanned')} Departing ${fmtClock(S.meta.start)} for ${E(S.meta.destination.name)} (${S.meta.road_km} km by road).</p>` : ''}`;
    };
    const next = () => {
      if (S.mode !== 'loading') return;
      paint();
      if (i < items.length) { i++; setTimeout(next, 550); return; }
      setTimeout(() => { if (S.mode !== 'loading') return; banner.hidden = true; S.mode = 'live'; S.playing = true; draw(); schedule(); }, 1400);
    };
    next();
  }

  // ------------------------------------------------------------------ playback (A7)
  function stop() { S.playing = false; if (S.timer) { clearTimeout(S.timer); S.timer = null; } }
  function togglePlay() {
    if (S.mode === 'loading') return;
    if (S.state && S.state.done && S.mode === 'live') return;
    if (S.mode === 'replay' && S.replayAt >= S.ticks.length) { startReplay(); return; }
    S.playing = !S.playing; draw(); if (S.playing) schedule();
  }
  const interval = () => S.speed > 10 ? 333 : 1000 / S.speed;
  const stepsPerTick = () => S.speed > 10 ? 10 : 1;
  function schedule() { if (S.timer) clearTimeout(S.timer); S.timer = setTimeout(tick, interval()); }
  async function tick() {
    S.timer = null;
    if (!S.playing) return;
    if (!viewIsSim()) { stop(); return; }
    if (S.mode === 'replay') {
      let n = stepsPerTick();
      while (n-- > 0 && S.replayAt < S.ticks.length) apply(S.ticks[S.replayAt++], false);
      if (S.replayAt >= S.ticks.length) S.playing = false;
      draw(); if (S.playing) schedule(); return;
    }
    if (S.busy) { schedule(); return; }
    S.busy = true;
    try {
      const p = await callApi(`sim/sessions/${S.meta.id}/advance`, {steps: stepsPerTick()});
      apply(p, true);
      if (p.state.done) S.playing = false;
    } catch (err) { S.playing = false; S.error = err.message; }
    S.busy = false; draw(); if (S.playing) schedule();
  }
  function apply(p, record) {
    if (record) S.ticks.push(p);
    p.frames.forEach(f => S.frames.push({...f}));
    (p.late || []).forEach(l => { const f = S.frames[l.step]; if (f) Object.assign(f, {temp: l.temp, lat: l.lat, lng: l.lng, level: l.level, late: true, buffered: false}); });
    p.alerts.forEach(a => S.alerts.push(a)); S.state = p.state;
  }
  function startReplay() {
    if (!S.ticks.length) return;
    stop(); S.mode = 'replay'; S.replayAt = 0; S.frames = []; S.alerts = []; S.state = S.ticks[0].state; S.playing = true; mountRun(); schedule();
  }
  function recording() {
    return {format: 'frostguard-sim-recording/1', note: 'SIMULATED trip recorded from the FrostGuard live simulation. Plays without a backend (frontend/demo.html).',
            recorded: new Date().toISOString(), meta: S.meta, facilities: S.facilities, scan: S.scan, trigger_labels: (S.opts && S.opts.triggers) || [], ticks: S.ticks};
  }
  function loadRecording(rec) {
    S.meta = rec.meta; S.facilities = rec.facilities; S.scan = rec.scan; S.ticks = rec.ticks; S.opts = S.opts || {triggers: rec.trigger_labels || []}; S.frames = []; S.alerts = []; S.state = rec.ticks.length ? rec.ticks[0].state : null;
  }
  async function trigger(kind) {
    if (S.mode !== 'live' || !S.meta) return;
    const r = await callApi(`sim/sessions/${S.meta.id}/trigger`, {kind});
    S.meta.triggers = [...(S.meta.triggers || []), r.trigger]; draw();
  }

  // ------------------------------------------------------------------ drawing
  function draw() {
    if (!S.root || !q('#sim-map')) return;
    const st = S.state || {}; const last = S.frames[S.frames.length - 1];
    q('#sim-clock').textContent = fmtClock(last ? last.ts : (st.clock || S.meta.start));
    const lv = st.level || 'green';
    setHTML(q('#sim-level'), `<span class="sim-pill" style="background:${COLOR[lv]}">${LEVEL_TEXT[lv]}</span><span class="hint">${S.mode === 'replay' ? 'Replay' : S.mode === 'loading' ? 'Loading' : st.done ? 'Arrived' : S.playing ? 'Running' : 'Paused'}</span>`);
    q('#sim-progress-bar').style.width = `${(st.progress || 0) * 100}%`; q('#sim-progress-bar').style.background = COLOR[lv];
    q('#sim-progress-label').textContent = `${E(S.meta.origin.name)} → ${E(S.meta.destination.name)} · ${st.km_left ?? S.meta.road_km} km left${st.eta_hours != null && !st.done ? ` · about ${st.eta_hours} h` : ''}`;
    const play = q('#sim-play'); if (play) { play.textContent = S.playing ? 'Pause' : (S.mode === 'replay' && S.replayAt >= S.ticks.length ? 'Replay again' : 'Play'); play.disabled = S.mode === 'loading' || (S.mode === 'live' && st.done); }
    drawMap(); drawSensors(last); drawChart(); drawSide();
    if (st.done && S.mode === 'live' && !S.playing) { const b = q('#sim-banner'); b.hidden = false; setHTML(b, `<h2>Trip ended at ${fmtClock(last && last.ts)}</h2><p>${S.alerts.length ? `${S.alerts.length} alert(s); final status ${LEVEL_TEXT[lv].toLowerCase()}.` : 'No alerts: the batches arrived within their limits.'} Use Replay to play it again, Save recording for an offline copy, or Reset for the same trip without faults.</p>`); }
  }

  function projector(points) {
    let la = points.map(p => p[0]), ln = points.map(p => p[1]);
    let minLa = Math.min(...la), maxLa = Math.max(...la), minLn = Math.min(...ln), maxLn = Math.max(...ln);
    const padLa = Math.max(0.4, (maxLa - minLa) * 0.15), padLn = Math.max(0.4, (maxLn - minLn) * 0.15);
    minLa -= padLa; maxLa += padLa; minLn -= padLn; maxLn += padLn;
    const c = Math.cos((minLa + maxLa) / 2 * Math.PI / 180);
    const sx = 1000 / ((maxLn - minLn) * c), sy = 600 / (maxLa - minLa), s = Math.min(sx, sy);
    const ox = (1000 - (maxLn - minLn) * c * s) / 2, oy = (600 - (maxLa - minLa) * s) / 2;
    return {p: (lat, lng) => [ox + (lng - minLn) * c * s, oy + (maxLa - lat) * s], minLa, maxLa, minLn, maxLn, kmPx: s / 111.2};
  }
  function markerSvg(t, r, x, y) {
    if (t.shape === 'square') return `<svg width="18" height="18" style="vertical-align:middle"><rect x="${x - r}" y="${y - r}" width="${2 * r}" height="${2 * r}" fill="${t.color}"/></svg>`;
    if (t.shape === 'diamond') return `<svg width="18" height="18" style="vertical-align:middle"><polygon points="${x},${y - r} ${x + r},${y} ${x},${y + r} ${x - r},${y}" fill="${t.color}"/></svg>`;
    if (t.shape === 'triangle') return `<svg width="18" height="18" style="vertical-align:middle"><polygon points="${x},${y - r} ${x + r},${y + r} ${x - r},${y + r}" fill="${t.color}"/></svg>`;
    return `<svg width="18" height="18" style="vertical-align:middle"><circle cx="${x}" cy="${y}" r="${r}" fill="${t.color}"/></svg>`;
  }
  function shape(t, x, y, r, extra = '') {
    if (t.shape === 'square') return `<rect x="${x - r}" y="${y - r}" width="${2 * r}" height="${2 * r}" fill="${t.color}" ${extra}/>`;
    if (t.shape === 'diamond') return `<polygon points="${x},${y - r * 1.3} ${x + r * 1.3},${y} ${x},${y + r * 1.3} ${x - r * 1.3},${y}" fill="${t.color}" ${extra}/>`;
    if (t.shape === 'triangle') return `<polygon points="${x},${y - r * 1.3} ${x + r * 1.2},${y + r} ${x - r * 1.2},${y + r}" fill="${t.color}" ${extra}/>`;
    return `<circle cx="${x}" cy="${y}" r="${r}" fill="${t.color}" ${extra}/>`;
  }
  function drawMap() {
    const svg = q('#sim-map'); if (!svg) return;
    const o = S.meta.origin, d = S.meta.destination;
    const obs = S.frames.filter(f => f.lat != null);
    const rec = S.state && S.state.recommendation && S.state.recommendation.recommended[0];
    const recFac = rec && S.facilities.find(x => String(x.location_id) === String(rec.location_id));
    let pts = [[o.gps_lat, o.gps_lng], [d.gps_lat, d.gps_lng]];
    if (S.zoom === 'all') pts = pts.concat(S.facilities.map(x => [x.gps_lat, x.gps_lng]));
    obs.forEach(f => pts.push([f.lat, f.lng])); if (recFac) pts.push([recFac.gps_lat, recFac.gps_lng]);
    const P = projector(pts); const p = P.p;
    const step = (P.maxLa - P.minLa) > 8 ? 2 : (P.maxLa - P.minLa) > 3 ? 1 : 0.5;
    let g = '<rect x="0" y="0" width="1000" height="600" fill="#F4F8FF"/>';
    for (let la = Math.ceil(P.minLa / step) * step; la <= P.maxLa; la += step) { const y = p(la, P.minLn)[1]; g += `<line x1="0" x2="1000" y1="${y}" y2="${y}" stroke="#DCE6F7"/><text x="6" y="${y - 4}" font-size="15" fill="#8AA0BF">${la.toFixed(1)}°N</text>`; }
    for (let ln = Math.ceil(P.minLn / step) * step; ln <= P.maxLn; ln += step) { const x = p(P.minLa, ln)[0]; g += `<line y1="0" y2="600" x1="${x}" x2="${x}" stroke="#DCE6F7"/><text x="${x + 4}" y="594" font-size="15" fill="#8AA0BF">${ln.toFixed(1)}°E</text>`; }
    const [ox, oy] = p(o.gps_lat, o.gps_lng), [dx, dy] = p(d.gps_lat, d.gps_lng);
    g += `<line x1="${ox}" y1="${oy}" x2="${dx}" y2="${dy}" stroke="#7D93B5" stroke-width="2.5" stroke-dasharray="8 7"/>`;
    S.facilities.forEach(x => {
      const [fx, fy] = p(x.gps_lat, x.gps_lng); if (fx < -20 || fx > 1020 || fy < -20 || fy > 620) return;
      const t = TYPE[x.location_type] || TYPE.warehouse; const key = String(x.location_id) === String(o.location_id) || String(x.location_id) === String(d.location_id);
      g += `<g>${shape(t, fx, fy, key ? 11 : 7, `stroke="#fff" stroke-width="1.5" opacity="${key ? 1 : 0.75}"`)}<title>${E(x.name)} · ${E(t.label)}</title></g>`;
    });
    // travelled path, one segment per pair of received fixes, coloured by status at the time (A4)
    let path = '';
    for (let i = 1; i < S.frames.length; i++) {
      const a = S.frames[i - 1], b = S.frames[i];
      if (a.lat == null || b.lat == null) continue;
      const [x1, y1] = p(a.lat, a.lng), [x2, y2] = p(b.lat, b.lng);
      path += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="${COLOR[b.level] || COLOR.green}" stroke-width="7" stroke-linecap="round"/>`;
    }
    g += path;
    g += `<text x="${ox + 14}" y="${oy - 14}" font-size="21" font-weight="700" fill="#102F54" paint-order="stroke" stroke="#F4F8FF" stroke-width="5">${E(o.name)}</text><text x="${dx + 14}" y="${dy - 14}" font-size="21" font-weight="700" fill="#102F54" paint-order="stroke" stroke="#F4F8FF" stroke-width="5">${E(d.name)}</text>`;
    const last = S.frames[S.frames.length - 1];
    if (recFac && last) {
      const from = obs.length ? obs[obs.length - 1] : {lat: o.gps_lat, lng: o.gps_lng};
      const [ax, ay] = p(from.lat, from.lng), [rx, ry] = p(recFac.gps_lat, recFac.gps_lng);
      g += `<line x1="${ax}" y1="${ay}" x2="${rx}" y2="${ry}" stroke="#1E8E3E" stroke-width="2.5" stroke-dasharray="4 5"/><circle cx="${rx}" cy="${ry}" r="18" fill="none" stroke="#1E8E3E" stroke-width="4"/><text x="${rx + 22}" y="${ry + 7}" font-size="19" font-weight="700" fill="#1E8E3E" paint-order="stroke" stroke="#F4F8FF" stroke-width="5">Nearest suitable: ${E(recFac.name)}</text>`;
    }
    if (last) {
      const known = obs.length ? obs[obs.length - 1] : {lat: o.gps_lat, lng: o.gps_lng};
      const [vx, vy] = p(known.lat, known.lng); const lv = (S.state && S.state.level) || 'green';
      if (last.truth) {
        const [tx, ty] = p(last.truth.lat, last.truth.lng);
        if (last.lat == null || Math.hypot(tx - vx, ty - vy) > 12) g += `<circle cx="${tx}" cy="${ty}" r="14" fill="none" stroke="#555" stroke-width="3" stroke-dasharray="4 4"><title>True position (simulation only: the system cannot see this)</title></circle>`;
      }
      const lost = last.lat == null;
      g += `<g transform="translate(${vx},${vy})"><circle r="24" fill="${COLOR[lv]}" stroke="#fff" stroke-width="4" opacity="${lost ? 0.45 : 1}"/><g transform="scale(1.5)">${TRUCK}</g>${lost ? '<text y="-32" text-anchor="middle" font-size="18" font-weight="700" fill="#C62828" paint-order="stroke" stroke="#fff" stroke-width="4">no signal</text>' : ''}</g>`;
    } else {
      g += `<g transform="translate(${ox},${oy})"><circle r="24" fill="${COLOR.green}" stroke="#fff" stroke-width="4"/><g transform="scale(1.5)">${TRUCK}</g></g>`;
    }
    svg.innerHTML = g;
  }

  function drawSensors(f) {
    const st = S.state || {}; const lim = S.meta.set_range;
    const val = (v, u, dgt = 1) => v == null ? '<em>no reading</em>' : `${Number(v).toFixed(dgt)} ${u}`;
    const sig = !f ? '—' : f.buffered ? `power cut: logger buffering (${st.buffered_readings || 0} readings waiting)` : (f.temp == null && f.lat == null) ? 'no signal' : 'live';
    const tempBad = f && f.temp != null && (f.temp < lim[0] || f.temp > lim[1]);
    setHTML(q('#sim-sensors'), [
      ['Temperature', `<span style="color:${tempBad ? COLOR.red : 'inherit'}">${val(f && f.temp, '°C')}</span>`, `allowed ${lim[0]} to ${lim[1]} °C`],
      ['Humidity', val(f && f.humidity, '%', 0), ''], ['Light', val(f && f.light, 'lux', 0), ''], ['Shock', val(f && f.shock, 'g', 2), ''],
      ['Vehicle', f ? (f.moving ? 'moving' : 'stopped') : '—', ''], ['Data link', E(sig), ''],
      ['Device', f && f.device ? `<span style="color:${f.trusted === false ? COLOR.red : 'inherit'}">${E(f.device)}</span>` : '—',
        f && f.device ? (f.trusted === false ? '<b style="color:#C62828">not this vehicle\'s registered logger: readings not used</b>' : 'registered logger of this vehicle') : (S.meta.device ? `expected ${E(S.meta.device)}` : '')],
      ['Breach forecast', f && f.forecast != null ? `${Math.round(f.forecast * 100)} %` : (st.model_loaded === false ? 'model not loaded' : '—'), 'chance of leaving the range within 2 h'],
      ['Inside the box (truth)', f && f.truth ? `${f.truth.temp.toFixed(1)} °C` : '—', f && f.truth ? `cooling ${f.truth.cooling_on ? 'on' : '<b style="color:#C62828">off</b>'}, door ${f.truth.door_open ? '<b style="color:#C62828">open</b>' : 'closed'}; simulation only` : 'simulation only'],
    ].map(([k, v, h]) => `<div><label>${k}</label><strong class="mono">${v}</strong>${h ? `<small>${h}</small>` : ''}</div>`).join(''));
  }

  function drawChart() {
    const cv = q('#sim-temp'); if (!cv) return; const ctx = cv.getContext('2d'); const W = cv.width, H = cv.height, L = 46, R = 10, T = 12, B = 24;
    ctx.clearRect(0, 0, W, H);
    const lim = S.meta.set_range; const fr = S.frames;
    const expected = Math.max(fr.length, Math.ceil(S.meta.road_km / Math.max(5, S.meta.speed_kmh) * 6 * 1.1));
    const vals = fr.flatMap(f => [f.temp, f.truth && f.truth.temp]).filter(v => v != null);
    let lo = Math.min(lim[0] - 2, ...vals), hi = Math.max(lim[1] + 2, ...vals);
    const X = i => L + i / Math.max(1, expected - 1) * (W - L - R), Y = v => T + (hi - v) / (hi - lo) * (H - T - B);
    ctx.fillStyle = '#E6F4EA'; ctx.fillRect(L, Y(lim[1]), W - L - R, Y(lim[0]) - Y(lim[1]));
    fr.forEach((f, i) => { if (f.active && f.active.length) { ctx.fillStyle = 'rgba(232,161,0,0.13)'; ctx.fillRect(X(i) - 0.5, T, Math.max(1, X(i + 1) - X(i)) + 1, H - T - B); } });
    ctx.strokeStyle = '#B8C7DD'; ctx.fillStyle = '#5A7090'; ctx.font = '12px sans-serif'; ctx.lineWidth = 1;
    for (let v = Math.ceil(lo / 2) * 2; v <= hi; v += (hi - lo) > 20 ? 5 : 2) { ctx.beginPath(); ctx.moveTo(L, Y(v)); ctx.lineTo(W - R, Y(v)); ctx.stroke(); ctx.fillText(`${v}°`, 6, Y(v) + 4); }
    ctx.setLineDash([4, 4]); ctx.strokeStyle = '#8A8A8A'; ctx.beginPath(); let started = false;
    fr.forEach((f, i) => { if (!f.truth) return; const x = X(i), y = Y(f.truth.temp); if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y); }); ctx.stroke(); ctx.setLineDash([]);
    ctx.lineWidth = 3;
    for (let i = 1; i < fr.length; i++) {
      const a = fr[i - 1], b = fr[i]; if (a.temp == null || b.temp == null) continue;
      const untrusted = b.trusted === false;                     // B13b: readings from an unknown device, shown as evidence but not used
      ctx.strokeStyle = untrusted ? '#7B1FA2' : (COLOR[b.level] || COLOR.green); ctx.setLineDash(untrusted ? [2, 3] : []);
      ctx.beginPath(); ctx.moveTo(X(i - 1), Y(a.temp)); ctx.lineTo(X(i), Y(b.temp)); ctx.stroke();
    }
    ctx.setLineDash([]);
    ctx.lineWidth = 1; ctx.fillStyle = '#5A7090';
    S.alerts.forEach(a => { const x = X(a.step); ctx.strokeStyle = a.severity === 'critical' ? COLOR.red : COLOR.amber; ctx.beginPath(); ctx.moveTo(x, T); ctx.lineTo(x, H - B); ctx.stroke(); });
    ctx.fillText(`${fmtClock(S.meta.start)}`, L, H - 6); ctx.fillText('10-minute samples', W - 130, H - 6);
  }

  function drawSide() {
    const st = S.state || {}; const lv = st.level || 'green';
    setHTML(q('#sim-threat'), `<div class="section-title-row"><h2>Threat status</h2><span class="sim-pill" style="background:${COLOR[lv]}">${LEVEL_TEXT[lv]}</span></div>
      <div class="summary-list"><div><label>Attack-sign score (rules, not temperature)</label><strong class="mono">${st.threat_score != null ? Number(st.threat_score).toFixed(2) : '—'} · ${E(st.threat_level)}</strong></div>
      <div><label>Early-warning profile</label><strong>${E(st.profile || S.meta.profile)}${(st.profile || S.meta.profile) === 'strict' ? ' (high-value load)' : ''}</strong></div>
      <div><label>Alerts</label><strong class="mono">${S.alerts.length}</strong></div>
      ${st.threat_type ? `<div><label>Likely cause (model, advisory)</label><strong>${E(String(st.threat_type.type).replace(/_/g, ' '))} · ${Math.round(st.threat_type.confidence * 100)} %</strong></div>` : ''}</div>
      ${S.error ? `<p class="sim-err">${E(S.error)}</p>` : ''}
      ${st.incident_summary ? `<details><summary>Incident report</summary><pre class="sim-report">${E(st.incident_summary)}</pre></details>` : ''}`);
    setHTML(q('#sim-batches'), `<h2>Batches on board</h2>${(st.batches || []).map(b => `<div class="sim-batch">
        <div class="sim-batch-head"><strong>${E(b.product)}</strong>${b.high_value ? '<span class="badge critical">high value</span>' : ''}</div>
        <div class="mono sim-small-text">${E(b.batch_id)} · ${Number(b.doses).toLocaleString()} doses · ${b.range[0]} to ${b.range[1]} °C</div>
        <div class="sim-score"><label>Integrity ${Number(b.integrity).toFixed(3)}</label><div class="bar"><i style="width:${b.integrity * 100}%;background:${b.tier === 'intact' ? COLOR.green : b.tier === 'monitor' ? COLOR.amber : COLOR.red}"></i></div><span class="badge ${E(b.tier)}">${E(b.tier)}</span></div>
        <div class="sim-small-text">Shelf life ${b.ersl_days} days · readings outside product limits: ${b.thermal_readings} temperature, ${b.excursion_readings} in total</div>
        <div class="sim-small-text">Affected: <strong>${b.affected ? 'yes' : 'no'}</strong> · Quarantine: <span class="badge ${b.quarantine === 'recommended' ? 'critical' : b.quarantine === 'not needed' ? 'nominal' : 'amber'}">${E(b.quarantine)}</span></div></div>`).join('')}
      <p class="hint">Shelf life uses the project rule of 3 days per reading outside any product limit (an open question, experiment E8).</p>`);
    const act = new Set(st.active || []); const live = S.mode === 'live' && !st.done && !S.standalone;
    const trig = (S.opts && S.opts.triggers) || TRIGGER_FALLBACK;
    const group = g => trig.filter(t => t.group === g).map(t => `<button data-sim="trigger" data-kind="${t.kind}" class="sim-trig ${act.has(t.kind) ? 'on' : ''}" ${live && !act.has(t.kind) ? '' : 'disabled'}>${E(t.label)}</button>`).join('');
    const sched = (S.meta.triggers || []).map(t => `<li>${E((trig.find(x => x.kind === t.kind) || {}).label || t.kind)} from ${fmtClock(stepTime(t.start))} for ${t.duration_steps * 10} min</li>`).join('');
    setHTML(q('#sim-triggers'), `<h2>Make something go wrong</h2><label class="sim-group">Faults</label><div class="sim-trig-row">${group('fault')}</div>
      <label class="sim-group">Attacks on the shipment</label><div class="sim-trig-row">${group('attack')}</div>
      ${sched ? `<ul class="sim-sched">${sched}</ul>` : '<p class="hint">Each trigger starts at the next sample and lasts a time drawn from the same range as the generator scenarios.</p>'}`);
    const r = st.recommendation; const box = q('#sim-facility'); box.hidden = !r;
    if (r) setHTML(box, `<h2>Move the load to</h2>${r.recommended.length ? r.recommended.map((x, i) => `<div class="sim-fac ${i ? '' : 'best'}"><strong>${E(x.name)}</strong><span>${x.distance_km} km (straight line) · ${E(x.type)} · zone ${E(x.zone.zone_label)} · ${Number(x.zone.free_vials).toLocaleString()} free</span></div>`).join('') : '<p class="sim-err">No facility can take this load.</p>'}
      ${r.skipped_nearer.length ? `<p class="hint">Skipped nearer: ${r.skipped_nearer.map(x => `${E(x.name)} (${x.distance_km} km: ${E(x.why_not)})`).join('; ')}</p>` : ''}
      <p class="hint">Needs backup power, a ${E(r.needs)} zone and space for ${Number(r.doses).toLocaleString()} doses (experiment E10).</p>`);
    setHTML(q('#sim-alerts'), `<h2>Alerts</h2>${S.alerts.length ? [...S.alerts].reverse().map(a => `<div class="sim-alert ${a.severity}"><div><span class="badge ${a.severity === 'critical' ? 'critical' : 'amber'}">${E(a.severity)}</span> <strong>${E(RULE_TEXT[a.rule] || a.rule)}</strong> <span class="mono sim-small-text">${hhmm(a.at)}${a.late ? ' · found in synced data' : ''}</span></div><p>${E(a.reason)}</p><small>${E(a.action)}</small></div>`).join('') : '<p class="hint">No alerts yet.</p>'}`);
  }
  const stepTime = s => { const d = new Date(S.meta.start); d.setMinutes(d.getMinutes() + s * 10); return d.toISOString(); };
  const TRIGGER_FALLBACK = [];
})();
