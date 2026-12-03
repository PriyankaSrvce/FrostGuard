# TASK-016 — Green dashboard and dropdown browsing

Implemented and checked on 2026-12-01 in the frostguard environment.

## Request

> also the dashboard make the panels green and background white ,,, also we need sorted tables in dashboard like we dont need to type and search we can even have drop downs and easily sort like at this time this batch at place xyz ,

## Dashboard changes

The page canvas is white. Overview metric panels use dark green with white text. Information and filter panels, table headers, navigation highlights, focus outlines, chart lines and distribution bars use coordinated green shades. Status badges retain their distinct integrity colours. Sidebar spacing accommodates Location history. Native labelled dropdowns support keyboard operation, with visible focus rings and a decorative chevron. Filters use three columns on wide screens, two below 1,100px and one below 650px. Tables keep horizontal scrolling when needed.

Batch inventory now has dropdowns for product, snapshot facility, batch, integrity tier, sort field and direction. Batch options narrow when product or snapshot facility changes. An incompatible selected batch is cleared. Filters apply immediately, return to page one, and have a Reset filters button. Sort fields cover batch, product, facility, CPIS, shelf life, expiry and tier. Inventory uses 25-row pages. The older API text-search parameter remains supported.

Location history adds product, facility/route endpoint, batch, date, hourly window, evidence type, sort and direction dropdowns. Date choices span the source's earliest to latest recorded date. An hour selected without a date uses the latest source date. Clearing the date also clears the hourly window. Inventory's Browse location history action carries the selected product, batch and facility into history. Each row opens the existing batch detail panel.

History sorting supports recorded time, batch, product, origin/observation facility and evidence type. It defaults to newest first. All filtering and sorting happen in MySQL before the 25-row page is selected. Stable identifiers break sorting ties. Total matches, page counts and disabled previous/next controls reflect the filtered results. Empty results display an explanation. Filter state survives navigation during the current page session. A reload resets it.

Frontend responses use a render-generation check so an older request cannot replace the latest selected view. Options are cached in the page session and the cache is cleared after an options-loading failure. Existing polling remains limited to overview, sensor feed and events and pauses for open forms or dialogs.

## What location and time mean

Inventory facility, CPIS and shelf-life values remain the imported reference snapshot. Location history reads the imported Master_Telemetry_Observation and Shipment tables and joins Batch, Product and Facility for labels. It covers all 10,000 telemetry observations and 1,000 shipments in the supplied dataset. Live submissions remain in the existing Sensor feed and Live assessments views because they do not provide a separately verified location field.

All history dates and hourly windows are UTC, explicitly labelled. A sensor observation supplies evidence at its timestamp and recorded facility. A shipment supplies its recorded origin, destination and travel interval. These records do not establish continuous occupancy or precise vehicle position between observations. Existing source inconsistencies are preserved. No missing location is inferred.

Time windows include their start and exclude their end. Observations must fall inside the window. Shipments match when their travel interval overlaps it. A facility filter matches an observation facility or either shipment endpoint. This can return a shipment travelling toward or away from that facility. The table labels these rows Shipment interval and displays both endpoints and start/end times.

History timestamps are returned as ISO strings ending in Z and displayed to the minute. Temperatures display two decimal places. These are presentation choices. The saved source values are unchanged.

## API changes

GET /api/dashboard-options returns all 500 batch identifiers, 16 products, 50 facilities and the date bounds. GET /api/batches adds exact batch_id, product_id and facility_id filters plus sort/direction. GET /api/location-history returns the combined source history with batch_id, product_id, facility_id, date, hour, kind, sort, direction and page parameters.

All three routes require a signed-in session. Query values are parameterized. Sort columns and directions are chosen from explicit allowlists. Invalid sort fields, directions, evidence types, dates and hourly windows return a request error. The new routes are read-only and require no schema change.

## Verification

- 17 new read-only integration checks passed in 0.60 seconds using `python -m pytest tests/test_dashboard_filters.py -q`.
- Checks cover option coverage, combined inventory filters, backward-compatible search, ascending/descending CPIS order across pages, all 11,000 history records, stable history pagination, exact observation batch/place/day/hour, shipment overlap at departure and arrival, both route endpoints, invalid input and session protection.
- Tests use a signed viewer test session without inserting users, readings, audit records or other database rows. No database load or repair ran for this task.
- Python syntax parsing and `node --check frontend/app.js` passed.
- Browser inspection confirmed green metric and information panels on white, CPIS sorting, product filtering to 27 BCG batches, product plus Bharat Biotech Genome Valley filtering to two batches, exact batch selection and the link into history.
- Selecting BATCH-BCG-202401-0057 at Bharat Biotech Genome Valley on 21 Jan 2024 during 21:00–22:00 UTC displayed one source observation at 21:00 with 5.77 degrees Celsius. Reset restored 11,000 records.
- Browser console inspection returned no captured error entries. The visible narrow layout and normal desktop layout were inspected. Dedicated mobile-device testing was not performed.
- The existing 24-test system suite passed before this change. This task ran the 17 new checks rather than repeating the ingestion tests that create audit evidence.
- The local Flask process was restarted to load the new routes. It remains available at http://127.0.0.1:5050/ while the local server and databases are running.

## Data preservation

The original workbook's SHA-256 remains `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d`. This task changed application code, tests and documentation. It performed source reads only. The previously identified import precision defects are still documented in [the raw-data audit](raw_data_integrity_audit.md), with repair pending. This UI work does not establish that every imported field is lossless.

## Complete project file inventory

| File | Change |
|---|---|
| backend/app.py | Added dropdown options, history queries, time-window validation, sorting allowlists, exact batch filters and pagination metadata |
| frontend/index.html | Added Location history navigation |
| frontend/app.js | Added dropdown builders, cached options, per-view filter state, history table, filter/reset/page handlers, inventory-to-history link, response-order protection, subtitles and green chart stroke |
| frontend/style.css | White canvas, green panels and accents, accessible dropdown styling, responsive filter grid, helper caption, result/filter headings and disabled controls |
| tests/test_dashboard_filters.py | Added 17 read-only regression checks |
| docs/implementation/dashboard_filters.md | This detailed behaviour, evidence and change record |
| docs/implementation/api.md | Updated route table and filter contract |
| docs/implementation/setup.md | Updated dashboard usage |
| docs/implementation/verification.md | Appended task verification results |
| docs/implementation/change_inventory.md | Linked this detailed inventory |
| docs/project_log/task_summaries/TASK-016_dashboard_filters.md | Added task summary |
| tasks/task_016_dashboard_filters/README.md | Added task navigation and scope |
| docs/project_log/log.txt | Appended exact request and completion evidence |
| README.md | Added dashboard guide and updated verification wording |

No new packages, external services, schema migrations, data exports or generated images were needed. Temporary edit scripts were kept outside the project. Existing unrelated working-tree changes were preserved. No Git commit or push was made.
