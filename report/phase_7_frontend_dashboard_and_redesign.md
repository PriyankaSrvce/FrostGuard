# Phase 7: Frontend Dashboard, Top-Nav Redesign & Cyan/Aqua Theme (`TASK-012`, `TASK-016` + Redesign)

**Status:** `[COMPLETE]`  
**Primary Files:** `frontend/index.html`, `frontend/style.css`, `frontend/app.js`, `frontend/vercel.json`, `tasks/task_012_dashboard/README.md`, `tasks/task_016_dashboard_filters/README.md`

---

## 1. Why Phase 7 Was Done (and Redesigned)

The initial prototype (`TASK-012` / `TASK-016`) used a fixed left sidebar (`<aside>`) with a green-on-white theme and immediately opened a blocking `<dialog id="login">` modal on load. While functional locally, it had three usability and deployment limitations:
1. **Navigation Placement:** A **top navigation bar** was requested so the main content spans full width cleanly and adapts naturally from public landing pages into the authenticated workspace.
2. **Public Landing & Login Experience:** Users needed a proper **Home** page, **About** section, and dedicated **Login** page before entering the operational dashboard, rather than a popup dialog over an empty shell.
3. **Visual Theme & Vercel Deployment:** The color palette was updated from green → navy blue → cyan → **cyan + aqua blend**, and the frontend was decoupled from Flask so it can be hosted as a static site on **Vercel** (`frontend/vercel.json`) communicating with **Render** via `API_BASE` and `credentials: 'include'`.

---

## 2. How Phase 7 Was Implemented

### 2.1 Top Navigation Bar & Page Shell (`frontend/index.html`)
Replaced `<aside>` with a sticky `<header class="topbar">`:
- **Public Nav (`#public-nav`, visible when signed out):**
  - `Home` (`data-public-view="home"`)
  - `About` (`data-public-view="about"`)
  - `Sign in` (`data-public-view="login"`, styled with `.nav-cta`)
- **Workspace Nav (`#app-nav`, visible after login):**
  - 8 views: `Overview`, `Batch inventory`, `Location history`, `Sensor feed`, `Live assessments`, `Sensor events`, `Quarantine`, `Audit trail`, plus `Sign out` (`#logout`).
- **API Base Resolution (`frontend/index.html` + `frontend/app.js`):**
  ```js
  const _metaApiBase = document.querySelector('meta[name="frostguard-api-base"]')?.content || '';
  const _localFallback = ['3000', '5173'].includes(window.location.port)
    ? `${window.location.protocol}//${window.location.hostname}:5050`
    : '';
  const API_BASE = (window.FROSTGUARD_API_BASE || _metaApiBase || _localFallback).replace(/\/+$/, '');
  ```
  - Every `fetch()` includes `credentials: 'include'`, `X-CSRF-Token`, and `X-FrostGuard-Dataset`.

### 2.2 Public Views & Login Flow (`frontend/app.js`)
- **`renderHome()`:** Hero banner introducing FrostGuard's pharmaceutical cold-chain monitoring, CTAs to **Sign in to workspace** and **About FrostGuard**, plus 3 capability cards (*Hybrid SQL–NoSQL core*, *Multi-factor scoring*, *Lineage & quarantine*).
- **`renderAbout()`:** Explains CPIS, MKT, ERSL, BRPE propagation, and the Vercel + Render + MySQL + MongoDB architecture.
- **`renderLogin()`:** Centered `.login-card` with `#login-form` (`username`, `password`, `#login-error`), submitting to `POST /api/login`. On success, `startSession(user)` switches `#public-nav` → `#app-nav`, loads dataset choices, and opens `overview`.

### 2.3 Authenticated Workspace Views
1. **`overview`:** 4 KPI cards (`Total batches`, `Intact batches`, `Need attention`, `Average CPIS`), `Integrity distribution` bar chart, `Network snapshot` (`MySQL` + `MongoDB`), and `Batches requiring assessment` table.
2. **`batches` (`TASK-016`):** Dropdown filters (`Product`, `Snapshot facility`, `Batch`, `Integrity tier`), 7 sort fields, `Ascending`/`Descending`, 25-row pagination, and a `Browse location history` shortcut that carries selected filters over.
3. **`history` (`TASK-016`):** UTC `Date` and hourly `Time window` (`00:00–01:00 UTC` .. `23:00–24:00 UTC`) dropdowns, `Evidence` type (`Sensor observations` / `Shipment intervals`), and 25-row pagination.
4. **`readings`:** Latest 100 MongoDB readings + collapsible `Submit a sensor reading` form (hidden on read-only `expanded_10x` dataset) using `crypto.randomUUID()` `Idempotency-Key`.
5. **`live-assessments`:** Latest 100 `live_assessments` rows (`cpis_value`, `risk_tier`, `ersl_days`, `mkt_celsius`).
6. **`events`:** Latest 200 `Sensor_Breach_Event` rows.
7. **`quarantine`:** Quarantine orders with optimistic-locked action buttons (`acknowledged`, `released`, `discarded`) when writable.
8. **`audit`:** Latest 200 immutable `audit_log` rows.
9. **Batch Detail Modal (`openBatch(id)` + `drawChart(readings)`):** Displays CPIS, remaining shelf life, 5-factor stress profile bars, an HTML5 `<canvas>` temperature line chart with cyan-to-aqua gradient, sensor integrity flags, and risk propagation table.

### 2.4 Cyan + Aqua Visual Theme (`frontend/style.css`)
- **CSS Custom Properties:** `--cyan: #0891b2; --aqua: #0d9488; --line: #99f6e4;`
- **Gradients:**
  - `.primary`, `.nav-cta`, `.stats .card`: `linear-gradient(135deg, #0e7490 0%, #0d9488 100%)`
  - `.hero`: `linear-gradient(135deg, #ecfeff 0%, #e6fffb 60%, #ccfbf1 100%)`
  - `.card`: `linear-gradient(180deg, #e0f9fc 0%, #e6fffb 100%)`
  - `.bar i`: `linear-gradient(90deg, #06b6d4 0%, #2dd4bf 100%)`
  - `<canvas>` chart line: `createLinearGradient` from `#0891b2` to `#14b8a6`.
- **Semantic Badges Preserved:** `intact` (green), `monitor` (amber), `assess` (orange), `compromised` (red).

### 2.5 Vercel Static Hosting Config (`frontend/vercel.json`)
```json
{
  "rewrites": [
    { "source": "/assets/(.*)", "destination": "/$1" }
  ]
}
```

---

## 3. What Was Produced

| File | Role |
|---|---|
| `frontend/index.html` | Top-nav shell, public/workspace navs, batch detail `<dialog>`, `frostguard-api-base` meta tag |
| `frontend/style.css` | Sticky topbar, responsive grids, Home/About/Login styling, cyan + aqua theme |
| `frontend/app.js` | SPA router (`home`/`about`/`login`/8 workspace views), API client, `<canvas>` chart |
| `frontend/vercel.json` | `/assets/*` rewrite for Vercel deployment |
| `docs/implementation/dashboard_filters.md` | Filter, sort, and UTC location-history specification |

---

## 4. Reproducible Frontend Verification & Local Preview

### 4.1 Syntax & Asset Verification
```sh
node --check frontend/app.js
```

### 4.2 Run Local Frontend Preview Alongside FastAPI
```sh
# Terminal 1: FastAPI backend (:5050)
CORS_ORIGINS="http://127.0.0.1:3000,http://localhost:3000" \
SESSION_COOKIE_SAMESITE=lax SESSION_COOKIE_SECURE=false \
sh scripts/run.sh

# Terminal 2: Static frontend (:3000) mirroring Vercel /assets/* rewrite
/opt/anaconda3/envs/frostguard/bin/python -c "
import http.server, os
os.chdir('frontend')
class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if path.startswith('/assets/'):
            path = '/' + path[len('/assets/'):]
        return super().translate_path(path)
http.server.ThreadingHTTPServer(('127.0.0.1', 3000), H).serve_forever()
"
```
Then open `http://127.0.0.1:3000` and sign in with `admin` / `12345` (or `frostguard` / password from `work/local_access.txt`).

---

## 5. Completeness & Gap Tags

| Item | Tag | Notes |
|---|---|---|
| Top-nav + Home/About/Login + Cyan/Aqua UI | `[COMPLETE]` | Implemented, syntax-checked (`JS OK`), and previewed |
| 8 Workspace Views + Batch Detail Modal | `[COMPLETE]` | All views wired to FastAPI `/api/*` endpoints |
| `task_012_dashboard` & `task_016_dashboard_filters` | `[COMPLETE]` | `task_012` updated for Top-Nav + Home/About/Login + Cyan/Aqua + Vercel; code lives in `frontend/` |
| Live Vercel Deployment | `[PENDING]` | `frontend/vercel.json` and `frostguard-api-base` meta tag are ready; awaiting Vercel project creation and Render backend URL |

---

## 6. Viva / Review Talking Points (Phase 7)

- **Q: Why use `renderGeneration` and `datasetGeneration` counters in `frontend/app.js`?**  
  **A:** When a user switches datasets or clicks rapidly between tabs, older `fetch()` promises could resolve out of order and overwrite newer UI state. Comparing `generation === renderGeneration` and `submittedGeneration === datasetGeneration` discards stale responses cleanly.
- **Q: How does the frontend prevent duplicate sensor submissions on double-click or network retry?**  
  **A:** It generates a UUID `Idempotency-Key` per unique form payload (`pendingIngestion`) and disables the submit button while in flight; retrying the same payload reuses the same key.

---

## 7. Detailed Frontend State & UI Lifecycle (`frontend/app.js`)

### 7.1 State Variables & Concurrency Guards
- `authenticated` (`boolean`): Controls whether `#public-nav` (`Home`, `About`, `Sign in`) or `#app-nav` + `#page-header` + `#dataset-region` are displayed.
- `view` (`string`):
  - Public values: `'home'`, `'about'`, `'login'`
  - Workspace values: `'overview'`, `'batches'`, `'history'`, `'readings'`, `'live-assessments'`, `'events'`, `'quarantine'`, `'audit'`
- `csrf` (`string`): Populated from `GET /api/session` or `POST /api/login` and attached as `X-CSRF-Token` on every `api()` call.
- `activeDataset` (`{id, label, read_only}`): Sent via `X-FrostGuard-Dataset` on every request so stale tabs cannot act on the wrong dataset.
- `renderGeneration` & `datasetGeneration`: Monotonic counters preventing out-of-order `fetch()` responses from rendering stale data after a user switches views or datasets.
- `pendingIngestion`: Caches `{payload, key: crypto.randomUUID()}` so retrying a failed sensor submission reuses the same `Idempotency-Key`, while editing any field generates a fresh key.

### 7.2 Explorer Filter & Pagination Contract (`renderExplorer`)
Both **Batch inventory** (`batches`) and **Location history** (`history`) share `renderExplorer(explorer, generation)`:
- **Cascading Dropdowns:** Selecting a `product_id` or `facility_id` dynamically filters the `batch_id` dropdown and clears an incompatible `batch_id`.
- **UTC Time Windowing (`history`):** Choosing an `hour` (`00:00–01:00 UTC` through `23:00–24:00 UTC`) without a `date` automatically selects `options.last_date`; clearing `date` resets `hour`.
- **Auto-Refresh:** A 30-second `setInterval` refreshes `overview`, `readings`, and `events` only when `authenticated === true`, the tab is visible (`!document.hidden`), and no `<details open>` form or `<dialog open>` modal is currently open.

---

## 8. Vercel Deployment Guide (`frontend/` → Vercel)

1. Set the Vercel project **Root Directory** to `frontend`.
2. In `frontend/index.html`, set the Render backend URL in the meta tag:
   ```html
   <meta name="frostguard-api-base" content="https://frostguard-api.onrender.com">
   ```
3. `frontend/vercel.json` automatically rewrites `/assets/style.css` → `/style.css` and `/assets/app.js` → `/app.js`:
   ```json
   {
     "rewrites": [
       { "source": "/assets/(.*)", "destination": "/$1" }
     ]
   }
   ```
4. On Render, add the Vercel deployment URL (`https://your-project.vercel.app`) to `CORS_ORIGINS`.

---

## 9. Cyan + Aqua Color Palette Reference (`frontend/style.css`)

| UI Element | Color / Gradient | Hex / CSS Value |
|---|---|---|
| Primary Brand / Links | Cyan-700 | `#0891b2` (`--cyan`) |
| Aqua Accent | Teal/Aqua-600 | `#0d9488` (`--aqua`) |
| Borders & Dividers | Soft Aqua | `#99f6e4` (`--line`) |
| Top Navbar & Dataset Bar | Cyan-to-Aqua Tint | `linear-gradient(90deg, #ecfeff 0%, #e6fffb 100%)` |
| Hero Banner | Soft Cyan → Mint Aqua | `linear-gradient(135deg, #ecfeff 0%, #e6fffb 60%, #ccfbf1 100%)` |
| Primary Buttons & KPI Cards | Deep Cyan → Aqua | `linear-gradient(135deg, #0e7490 0%, #0d9488 100%)` |
| Stress / Distribution Bars | Bright Cyan → Aqua | `linear-gradient(90deg, #06b6d4 0%, #2dd4bf 100%)` |
| Focus Outline | Bright Aqua | `#2dd4bf` |
| Table Hover Row | Whisper Aqua | `#f0fffd` |

---

## 7. Detailed Walkthrough of `frontend/app.js` State & Security Controls

### 7.1 XSS Prevention (`escapeHtml`)
All dynamic strings rendered into `innerHTML` (batch IDs, product names, facility names, audit details, quarantine reasons) pass through:
```js
const escapeHtml = value => String(value ?? '—').replace(
  /[&<>"']/g,
  char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char])
);
```

### 7.2 Idempotent Sensor Ingestion Form (`readings` view)
When `activeDataset.read_only` is `false`, the `Sensor feed` view renders a collapsible `<details>` form (`#ingest-form`):
- Captures `batch_id`, `device_id`, `recorded_at` (converted to ISO-8601 UTC via `new Date(...).toISOString()`), `duration_minutes`, `temperature_c`, `humidity_pct`, `light_lux`, and `shock_g`.
- Generates a stable `crypto.randomUUID()` `Idempotency-Key` per unique payload (`pendingIngestion`). If a network retry is needed for the same payload, it reuses the same key; if the user edits a field, a new key is generated.

### 7.3 Auto-Refresh Polling & Modal Guard
Every 30 seconds (`setInterval(..., 30000)`), if the user is signed in (`authenticated === true`), the browser tab is visible (`!document.hidden`), no `<details open>` ingestion form is mid-edit, no `#detail` modal is open, and the active view is one of `'overview'`, `'readings'`, or `'events'`, `render()` refreshes automatically.

### 7.4 Explorer Filter & Sort Contract (`TASK-016`)
- **Batch inventory (`batches`):**
  - Filters: `product_id`, `facility_id` (cascades to filter the `batch_id` dropdown), `batch_id`, `tier`.
  - Sort fields: `batch_id`, `product`, `facility`, `cpis`, `shelf_life`, `expiry`, `tier`.
  - Pagination: 25 rows per page (`Previous` / `Next` controls).
  - Shortcut: **Browse location history** button carries over `product_id`, `batch_id`, and `facility_id` into the `history` view.
- **Location history (`history`):**
  - Filters: `product_id`, `facility_id` (matches observation location or either shipment endpoint), `batch_id`, `date` (UTC), `hour` (`00:00–01:00 UTC` through `23:00–24:00 UTC`), and `kind` (`observation` or `shipment`).
  - Auto-selects `options.last_date` if an `hour` is chosen while `date` is empty, and clears `hour` when `date` is reset to all dates.

---

## 8. Color Theme Evolution Log

1. **Original (`TASK-012`):** White canvas + green panels (`#146b49` / `#176647` / `#f0f8f3`).
2. **Navy Blue Iteration:** Switched to navy blue (`#16325b` / `#eff4fa` / `#e6eef8`).
3. **Cyan Iteration:** Switched to cyan (`#0e7490` / `#0891b2` / `#ecfeff`).
4. **Final Cyan + Aqua Blend (Current):**
   - Primary & KPI gradient: `#0e7490` → `#0d9488`
   - Progress bar gradient: `#06b6d4` → `#2dd4bf`
   - Soft surfaces: `#ecfeff` → `#e6fffb` → `#ccfbf1`
   - Borders: `#99f6e4` (`--line`)
   - Temperature `<canvas>` chart stroke: linear gradient `#0891b2` → `#14b8a6`

---

## 9. Vercel Production Deployment Checklist

1. **Root Directory on Vercel:** Set to `frontend` (or keep `frontend/vercel.json` at the deployed root so `/assets/(.*)` rewrites to `/$1`).
2. **Set Backend URL:** Update `<meta name="frostguard-api-base" content="https://<your-render-service>.onrender.com">` in `frontend/index.html`.
3. **Configure Render CORS:** Set `CORS_ORIGINS=https://<your-vercel-app>.vercel.app` on Render so `SessionMiddleware` sets `SameSite=None; Secure` and `CORSMiddleware` allows `credentials: 'include'`.

---

## 10. Detailed UI Component & DOM Reference (`frontend/index.html` & `frontend/app.js`)

| Element ID / Selector | Purpose | Behavior |
|---|---|---|
| `#brand-link` | Top-left `❄ FrostGuard` logo | Navigates to `overview` when signed in, or `home` when signed out |
| `#public-nav` | Public top navigation bar | Switches between `home`, `about`, and `login` |
| `#app-nav` | Authenticated workspace top navigation | Switches between the 8 workspace views + `#logout` |
| `#page-header` | Dynamic workspace header | Displays `OPERATIONS / <VIEW>`, active dataset label, `#title`, `#subtitle`, and `#refresh` |
| `#dataset-region` | Dataset provenance & switcher | Dropdown `#dataset-select` switching `original` ↔ `expanded_10x` with read-only banner |
| `#message` | Live status / error banner (`role="status"`) | Displays ingestion confirmations or API error messages |
| `#content` | Main view container (`aria-live="polite"`) | Renders public pages or workspace tables/cards |
| `#detail` | Batch Detail `<dialog>` modal | Shows CPIS, ERSL, 5-factor stress bars, `<canvas id="temperature">`, sensor flags, and BRPE table |

---

## 11. Reproducible Frontend Smoke-Test Script (Node / Browser-Free)

You can verify that all HTML IDs referenced by `frontend/app.js` exist in `frontend/index.html` and that `frontend/vercel.json` is valid JSON using this quick check:

```python
"""Verify frontend HTML/JS ID consistency and vercel.json validity."""
import json
import re
from pathlib import Path

html = Path('frontend/index.html').read_text()
js = Path('frontend/app.js').read_text()
vercel = json.loads(Path('frontend/vercel.json').read_text())

assert 'rewrites' in vercel and vercel['rewrites'][0]['source'] == '/assets/(.*)'

required_ids = [
    'brand-link', 'public-nav', 'app-nav', 'logout', 'page-header',
    'section', 'sidebar-dataset', 'title', 'subtitle', 'refresh',
    'dataset-region', 'dataset-select', 'dataset-description',
    'message', 'content', 'detail', 'close-detail', 'detail-content',
]
for el_id in required_ids:
    assert f'id="{el_id}"' in html, f'Missing id="{el_id}" in frontend/index.html'

# Verify all 8 workspace view keys exist in app.js
for view_name in ['overview', 'batches', 'history', 'readings', 'live-assessments', 'events', 'quarantine', 'audit']:
    assert view_name in js, f'Missing view "{view_name}" in frontend/app.js'

print("All frontend DOM IDs, workspace views, and vercel.json checks passed.")
```

---

## 12. CSS Responsive Breakpoints (`frontend/style.css`)

1. **Desktop (`> 1100px`):**
   - 4-column `.stats` KPI grid, 3-column `.feature-grid`, 3-column `.filter-grid`, 2-column `.grid` (`1.35fr 1fr`).
2. **Tablet (`<= 1100px`):**
   - `.filter-grid` collapses to 2 columns; `.stats` collapses to 2 columns; `.grid` and `.feature-grid` collapse to 1 column.
3. **Mobile (`<= 650px`):**
   - Single-column `.filter-grid`, `.sensor-form`, and `.dataset-region`; compact padding on `.topbar-inner`, `main`, `.hero`, and `dialog`; `12px` table font size with horizontal scroll inside `.table-wrap`.

---

## 13. Troubleshooting Local Frontend Preview

- **Port `3000` already in use (e.g., Grafana):**
  ```sh
  lsof -nP -iTCP:3000 -sTCP:LISTEN
  docker stop solarselect-grafana-1
  ```
- **Login fails with `Database operation failed. Please retry.`:**
  - Ensure Docker Desktop is running (`open -a Docker`) and start containers (`docker compose -p frostguard up -d --wait`).
- **CORS or Cookie rejected locally:**
  - Always start FastAPI with `CORS_ORIGINS="http://127.0.0.1:3000,http://localhost:3000" SESSION_COOKIE_SAMESITE=lax SESSION_COOKIE_SECURE=false sh scripts/run.sh` when previewing on HTTP `127.0.0.1:3000`.

---

## 10. Reproducible Frontend Smoke Test (Playwright / `curl` Asset Check)

Even without a headless browser, you can verify all static frontend assets and API integration locally:

```sh
# 1. Verify HTML, CSS, JS, and Vercel config exist and are non-empty
ls -lh frontend/index.html frontend/style.css frontend/app.js frontend/vercel.json

# 2. Verify JS syntax has zero parse errors
node --check frontend/app.js

# 3. Verify all required DOM IDs referenced by app.js exist in index.html
/opt/anaconda3/envs/frostguard/bin/python -c "
from pathlib import Path
html = Path('frontend/index.html').read_text()
for dom_id in ['public-nav', 'app-nav', 'page-header', 'dataset-region', 'dataset-select', 'content', 'detail', 'detail-content', 'message', 'refresh', 'logout']:
    assert f'id=\"{dom_id}\"' in html, f'Missing #{dom_id} in index.html'
print('All required DOM IDs verified in frontend/index.html')
"
```

---

## 11. UI Component & State Diagram

```text
Page Load
   │
   ▼
GET /api/session
   ├── 401 (Not signed in) ──▶ setAuthUI(false)
   │                             ├── Topbar: Home | About | Sign in
   │                             └── Views: renderHome() ↔ renderAbout() ↔ renderLogin()
   │                                                                           │
   └── 200 (Signed in) ◀───────────── POST /api/login (200 + csrf) ──────────┘
         │
         ▼
   setAuthUI(true) + loadDatasetChoices()
     ├── Topbar: Overview | Batch inventory | Location history | Sensor feed |
     │           Live assessments | Sensor events | Quarantine | Audit trail | Sign out
     ├── Dataset Selector: Original V3 synthetic ↔ 10× replicated demo (read-only)
     └── Batch Detail Modal (#detail): 5-factor stress bars + <canvas> temperature chart
```
