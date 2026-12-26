# Log4OM Analysis — Analytics Requirements

Version: 1.0 (proposed baseline)

## 1. Purpose and scope

Provide a reproducible station performance report containing QSO activity, independent LoTW and QRZ confirmation statistics, DXCC progress by band and continent, and actionable pending-confirmation tables. The same deterministic analytics shall run in ChatGPT's Python environment, a local CLI, or as tools invoked by an OpenAI/Ollama agent. The LLM interprets results; it does not calculate predefined metrics or regenerate their SQL.

References: `docs/LOG4OM_SCHEMA.md`, `docs/LOG4OM_SEMANTICS.md`, `ANALYTICS_RULES.md`, `ARCHITECTURE.md` (or its concise revision). No snapshot-specific counts shall be embedded in this specification or the reporting code.

## 2. General requirements

| ID | Requirement |
|---|---|
| GEN-001 | Open the supplied SQLite database read-only; never modify its data or schema. |
| GEN-002 | Use fixed, version-controlled SQL and Python functions for every predefined metric. |
| GEN-003 | Support all-time, inclusive start/exclusive end UTC QSO date range, band and mode filters. Default to all QSOs. |
| GEN-004 | Calculate LoTW (`LOTW`) and QRZ (`QRZCOM`) independently. No union, combined rate, combined DXCC count or other cross-service aggregate shall be reported. Side-by-side comparison is allowed. |
| GEN-005 | Use current stored status for QSO cohorts, not confirmation-arrival dates, unless a metric explicitly concerns arrival dates. |
| GEN-006 | All counts shall be dynamically calculated; no prior report values may be reused. |
| GEN-007 | Produce structured results independently of chart rendering and any LLM provider. |
| GEN-008 | Record source database filename, SHA-256 of the analyzed consistent snapshot, report cutoff, filters, calculation version and reference-list version (if used). |
| GEN-009 | Report missing data, invalid JSON, inconsistent entity metadata, and unsupported calculations; never estimate absent statistics. |
| GEN-010 | Keep database-derived worked/confirmed entity counts separate from official award credits. |

### Windows installation and first run

| ID | Requirement |
|---|---|
| INSTALL-001 | Provide a ZIP containing the Windows launcher, report code, DXCC reference, and project skills under `.agents/skills/`. Exclude personal logbooks, snapshots, generated reports, and local environments. |
| INSTALL-002 | The double-click launcher shall locate Python 3.10 or later or display installation instructions. It shall install dependencies into a project-local virtual environment and reuse the setup when requirements are unchanged. |
| INSTALL-003 | Resolve the active Log4OM 2 SQLite logbook through the existing profile discovery when no saved selection is available. If discovery fails, let the user select an SQLite file. Support an explicit database path and remember the verified source for later launches. |
| INSTALL-004 | On each launch, use the existing read-only snapshot workflow and start the interactive report server with the bundled DXCC reference. Open the performance report in the default browser once the local server is ready. Both report views shall support global date filtering and refresh the selected source. Keep the server running with the launcher window and keep failure details visible. Static exports remain available through the standard report command. |
| INSTALL-005 | Windows desktop Setup shall offer an optional desktop shortcut and optional MCP startup with the desktop app. On a new installation, the desktop shortcut shall default to on and MCP startup to off. Both choices shall be editable by rerunning Setup. Automatic MCP shall use the startup snapshot, stop with the desktop session, and allow the report to open if MCP fails to start. |
| INSTALL-006 | Both desktop report views shall provide **Exit app**. Exiting shall close the dedicated report window and stop the report server and any MCP process started by that desktop session. |
| INSTALL-007 | Windows Setup shall let the user choose a local installation folder and use the Log4OM icon for the desktop shortcut. Offer uninstall in Setup for a registered installation and register a per-user Windows uninstall entry. After confirmation, show an animated progress window with the current uninstall stage. Uninstall shall remove installed app files and owned shortcuts and preserve the source logbook, saved snapshots, reports, and local settings. |
| INSTALL-008 | The installed desktop launcher shall show an animated startup window with the current launch stage until the initial report opens or startup ends. Repeated shortcut launches for the same installation shall reuse one running desktop session. |

## 3. Calculation rules

### 3.1 QSO and confirmation definitions

A QSO is one `Log` row, identified by `qsoid`. Count each row once. A service-specific confirmation exists if at least one valid JSON object in `qsoconfirmations` has `CT` equal to the selected service identifier and `R = 'Yes'`. Duplicate objects must not increase counts. `RD` presence does not establish confirmation. Ignore other services. Treat invalid/non-array JSON and missing service entries as no observed positive confirmation, flag them separately as unknown quality, and label pending counts as absence of recorded positive status (not proof that confirmation is impossible). The denominator for confirmation rates is all QSOs in the selected cohort, including those with unknown status; disclose unknown counts. A zero denominator produces N/A, not 0%.

### 3.2 DXCC definitions

For the previously agreed raw database analytics, use distinct positive `dxcc` codes; exclude nonpositive or missing codes and report exclusions. For band-entity statistics deduplicate `(normalized band, dxcc)`. A worked entity or pair is confirmed for a service if any matching QSO has that service's positive status. Pending is the worked set minus the confirmed set for that service. Keep entities flagged NON-DXCC, deleted or otherwise ineligible visible as data-quality exceptions; raw positive-code counts are not official current DXCC totals. A verified entity reference list is required to produce eligibility-filtered counts or official continental coverage. Do not equate QRZ confirmation with ARRL credit.

For Challenge-band proxy statistics include only 160m, 80m, 40m, 30m, 20m, 17m, 15m, 12m, 10m and 6m; label the result as database-derived band-entity pairs, not an official Challenge score. All-band breakdowns also include other stored bands. Normalize band labels case-insensitively and trim whitespace; retain and flag unknown labels. Display modes as stored, without merging SSB/USB/LSB or other mode categories. Missing bands/modes appear in an Unknown bucket.

### 3.3 Continents

Show Europe (EU), Africa (AF), Asia (AS), North America (NA), South America (SA), Oceania (OC), Antarctica (AN), and Unknown where needed. Count distinct DXCC codes by continent. Preferred source: versioned, verified `DXCC_ENTITIES.csv` (`dxcc,entity_name,continent,active`) with one canonical assignment per entity; for QRZ-equivalent results verify QRZ-specific classification and eligibility, including any differing assignments. Without it, use stored `Log.cont` for explicitly labeled provisional continent-entity counts; report multi-continent conflicts and warn that summed counts can exceed the global distinct total. Never invent continent assignments or denominators. Continental coverage uses all eligible entities in the verified reference list, not just worked entities.

Standard CLI reports shall load the project-root `DXCC_ENTITIES.csv` when present. An explicit `--reference` path overrides this default. Use the reference for canonical continent assignments and any eligible DXCC denominator, globally or by continent. Current coverage shall count active entities only. Record the reference filename and SHA-256 and accept source-comment lines before the CSV header. Display LoTW and QRZ independently against the active reference denominator. Label QRZ coverage as reference-based until QRZ-specific eligibility and classification are verified.

### 3.4 Time and display conventions

Use UTC QSO start times. Annual cohorts are calendar years; label partial first/current years. Monthly activity defaults to the last 12 complete UTC calendar months up to the effective exclusive analysis end (the earlier of the selected end boundary and the report cutoff); include zero-activity months and count only the selected cohort. Current-period counts use dates before cutoff. Invalid QSO dates are flagged and excluded from time-based views, with an explicit reconciliation bucket. Growth compares equal elapsed periods by default; a YTD versus full prior-year comparison may also be displayed if clearly labeled. Rates display one decimal place, counts as integers; calculate using unrounded values. Fixed band order follows descending wavelength (160m to 70cm and other bands); chronological periods ascending; mode rows by QSO count descending then name; continent order as above. Pending lists sorted by continent then entity name/code. Keep LoTW green (#278B70), QRZ blue (#4385BE), total/worked neutral gray (#A4AEBB), pending amber (#D99B35). Color shall not be the sole indicator.

## 4. KPI requirements

| ID | KPI | Definition |
|---|---|---|
| KPI-001 | Total QSOs | Count selected Log rows. |
| KPI-002 | LoTW confirmed QSOs | Count rows with positive LoTW status. |
| KPI-003 | QRZ confirmed QSOs | Count rows with positive QRZ status. |
| KPI-004 | LoTW confirmation rate | KPI-002 / KPI-001 × 100. |
| KPI-005 | QRZ confirmation rate | KPI-003 / KPI-001 × 100. |
| KPI-006 | Worked DXCC codes | Distinct positive DXCC codes. |
| KPI-007 | LoTW confirmed DXCC | Distinct worked codes confirmed on LoTW. |
| KPI-008 | QRZ confirmed DXCC | Distinct worked codes confirmed on QRZ. |
| KPI-009 | Worked Challenge-band pairs | Distinct band/entity pairs on specified ten bands. |
| KPI-010 | LoTW Challenge Total | Distinct Challenge band/entity pairs with recorded LoTW confirmation. Display this figure in the performance overview and identify it as a logbook-derived total. |
| KPI-011 | QRZ confirmed band-entity pairs | Confirmed subset of KPI-009 for QRZ. |
| KPI-012 | Worked DXCC by continent | Distinct worked codes per continent. |
| KPI-013 | LoTW confirmed DXCC by continent | Confirmed subset of KPI-012 for LoTW. |
| KPI-014 | QRZ confirmed DXCC by continent | Confirmed subset of KPI-012 for QRZ. |
| KPI-015 | Pending LoTW DXCC by continent | KPI-012 minus KPI-013. |
| KPI-016 | Pending QRZ DXCC by continent | KPI-012 minus KPI-014. |
| KPI-017 | LoTW continental confirmation efficiency | KPI-013 / KPI-012 × 100. |
| KPI-018 | QRZ continental confirmation efficiency | KPI-014 / KPI-012 × 100. |
| KPI-019 | LoTW continental coverage | Eligible confirmed codes / all eligible codes on continent × 100; reference required. |
| KPI-020 | QRZ continental coverage | Same as KPI-019 for QRZ, using verified applicable eligibility. |
| KPI-021 | Unconfirmed QSOs by service | KPI-001 minus KPI-002 or KPI-003 independently. |
| KPI-022 | Pending DXCC by service | KPI-006 minus KPI-007 or KPI-008. |
| KPI-023 | DXCC confirmation efficiency | KPI-007 or KPI-008 divided by KPI-006 × 100. |
| KPI-024 | Pending Challenge-band pairs | KPI-009 minus KPI-010 or KPI-011. |
| KPI-025 | Annual QSO growth | (current comparable period / preceding comparable period − 1) × 100. |
| KPI-026 | Annual/YTD QSO count | Count QSOs in current calendar year through cutoff. |

## 5. Required tables

Each breakdown shall show independent LoTW and QRZ columns, unless explicitly service-specific. Rates use the worked count in the same row as denominator. Totals shall be calculated from underlying distinct sets, not averages of row percentages.

Every table in the standard HTML report, including supporting, empty, and unavailable tables, shall have a short descriptive title and a plain-language sentence explaining what the rows show. Show the title in the collapsible heading and the description above the rows or availability message. Keep stable table IDs visible for cross-reference with the CSV and JSON exports.

All table sections shall be collapsed when the report opens. Keep the data-quality table with the other tables and retain detailed quality and availability information in the JSON export.

Provide a Tables and CSV downloads shortcut. Link each table's CSV export directly from its section. When a date range is applied, those links shall point to exports for the same selected cohort as the displayed tables.

| ID | Table | Required columns / content |
|---|---|---|
| TABLE-001 | Pending LoTW DXCC confirmations | Entity name, DXCC code, continent, distinct worked callsigns, QSO count, latest QSO UTC date. One row per worked code with no LoTW positive status. |
| TABLE-002 | Pending QRZ DXCC confirmations | Same as TABLE-001 for QRZ. |
| TABLE-003 | Pending DXCC status matrix | One row per entity pending on at least one service; entity name/code, continent, LoTW status, QRZ status. This is a comparison list, not a combined confirmation metric. |
| TABLE-004 | Overview KPIs | Total QSOs, YTD QSOs, annual growth, worked DXCC, worked Challenge-band pairs; confirmed, unconfirmed/pending and efficiency separately for LoTW and QRZ. |
| TABLE-005 | Annual activity | Year, QSOs, growth, LoTW count/rate, QRZ count/rate; partial-period labels. |
| TABLE-006 | Monthly activity | Month, QSOs, LoTW count/rate, QRZ count/rate for the last 12 complete UTC calendar months up to the effective analysis end. For example, when the selected inclusive end date is January 1, 2025, the table covers January through December 2024. Eligible QSOs from January 1, 2025 still contribute to the overall report totals. |
| TABLE-007 | Confirmation service summary | Service, total QSOs, confirmed, pending, rate, unknown-status count. Exactly two service rows. |
| TABLE-008 | QSO performance by band | Band, QSOs, LoTW count/rate, QRZ count/rate; all bands. |
| TABLE-009 | DXCC performance by band | Band, worked codes, LoTW confirmed/pending/rate, QRZ confirmed/pending/rate; ten-band pair total separately from all-band view. |
| TABLE-010 | QSO performance by mode | Stored mode, QSOs, LoTW count/rate, QRZ count/rate. |
| TABLE-011 | DXCC performance by continent | Continent, worked, LoTW confirmed/pending/rate, QRZ confirmed/pending/rate. |
| TABLE-012 | Continental coverage | Continent, eligible total, confirmed count, missing count and coverage rate separately for each service; only with validated reference. |
| TABLE-013 | Outstanding band-entity confirmations | Service, band, entity name/code, continent, distinct worked callsigns, QSO count and latest QSO date. Separate lists for each service. |
| TABLE-014 | Data quality | Invalid timestamps, nonpositive/missing DXCC, NON-DXCC labels, conflicting continents, invalid JSON, missing service entries and missing required reference data. |
| TABLE-015 | Unworked DXCC entities | Show the continent, DXCC code and entity name for each active reference entity with no QSO in the selected report cohort and band scope. Provide Continent and Band selectors, defaulting to All continents and All bands. Show the matching entity count and offer a CSV containing all band scopes from the current report. Without the verified entity reference, mark the table unavailable. |

Pending tables shall display an empty-result message when no pending entities exist. Callsigns shall be deduplicated and sorted. Counts and latest dates refer to the selected QSO cohort; all-time by default. Do not confuse an unworked entity with a worked entity pending confirmation.

## 6. Required graphs

Every graph shall consume the same deterministic data as its corresponding tables. Charts shall include units, reporting period, legends and service labels, with accessible values or associated tables. A service selector, where offered, shall have only LoTW and QRZ, default LoTW. Comparative graphs shall display independent series, never stack LoTW and QRZ as if mutually exclusive.

Display GRAPH-005 (LoTW confirmation distribution) and GRAPH-006 (QRZ confirmation distribution) side by side in equal-width columns, with LoTW on the left. The combined row width, including the gap between charts, shall match the responsive display width of GRAPH-001.

### Chart presentation

All standard report runs shall use the shared chart renderer in `dashboard.py`. New or updated charts shall follow its visual style.

- Export PNGs at 150 DPI with a white background, DejaVu Sans typography, bold dark-navy titles, and muted blue-gray axis text.
- Use light gridlines behind the data on quantitative axes. Hide plot borders and tick marks, and use frameless legends. Add label rotation only where spacing requires it.
- Keep the service and status colors defined in section 3.4. Use readable labels alongside color, and adjust heatmap annotation text for contrast against each cell.
- Use thousands separators for large counts. Label percentage axes with percent signs and use a 0–100% scale for confirmation and coverage rates.
- Put the confirmation percentage in the center of each service donut and show exact confirmed and pending QSO counts in its legend.

| ID | Graph | Type and data |
|---|---|---|
| GRAPH-001 | Annual QSO activity | Grouped bars: total QSOs, LoTW confirmed, QRZ confirmed by year. |
| GRAPH-002 | Monthly QSO activity | Lines: total QSOs, LoTW confirmed, QRZ confirmed by month from TABLE-006. Display the UTC month span in the title. |
| GRAPH-003 | Cumulative QSOs | Line: cumulative QSO count by UTC month. |
| GRAPH-004 | Annual confirmation rates | Two lines: LoTW and QRZ rates by QSO year, 0–100%. |
| GRAPH-005 | LoTW confirmation distribution | Donut: LoTW positive status versus no positive status. |
| GRAPH-006 | QRZ confirmation distribution | Donut: QRZ positive status versus no positive status. |
| GRAPH-007 | QSO counts by band | Horizontal stacked bars: confirmed and pending for one selected service, bar length = total QSOs. |
| GRAPH-008 | Confirmation rates by band | Heatmap: band × service, percentages; fixed 0–100% scale. |
| GRAPH-009 | Worked and confirmed DXCC by band | Grouped bars: worked, LoTW confirmed, QRZ confirmed; optional selected-service confirmed/pending stacked view. |
| GRAPH-010 | DXCC Confirmation Progress | Show smooth cumulative LoTW-confirmed, QRZ-confirmed, and worked DXCC curves on a UTC QSO month axis. Preserve observed month values. Within the selected cohort, count each entity once per series. Use the first dated QSO for worked DXCC and the first dated QSO with a currently recorded confirmation for each service. Mark the first observed LoTW month that reaches each ARRL Mixed DXCC threshold. Markers are logbook benchmarks. [ARRL DXCC endorsements](https://www.arrl.org/dxcc-endorsements) |
| GRAPH-011 | QSO counts by mode | Grouped bars: total, LoTW confirmed, QRZ confirmed. |
| GRAPH-012 | Confirmation rates by mode | Grouped percentage bars: LoTW and QRZ. All modes in table; optional major-mode view with at least 50 QSOs, labeled. |
| GRAPH-013 | Outstanding band-entity confirmations | Horizontal bars: pending pair counts by band for selected service. |
| GRAPH-014 | Worked and confirmed DXCC by continent | Grouped bars: worked, LoTW confirmed, QRZ confirmed. |
| GRAPH-015 | Continental confirmation efficiency | Horizontal confirmed/pending percentage bars for selected service, with confirmed/worked count labels. |
| GRAPH-016 | Continental DXCC coverage | Percentage bars per service and continent against active entity totals from `DXCC_ENTITIES.csv`. Label each bar with its exact confirmed entity count and each continent with its eligible total. |
| GRAPH-017 | LoTW DXCC coverage by continent and band | Color each cell by the percentage of that continent’s active reference entities confirmed via LoTW on the band. Use one 0–100% scale and label cells with confirmed count and eligible total. Show N/A for Unknown or zero eligible entities. Coverage requires the verified DXCC reference. |
| GRAPH-018 | Cumulative confirmed DXCC by continent, band and QSO month | Provide Continent and Band selectors in both report formats. Changing either selector updates GRAPH-018 using both selections within the current report date range. Default to All bands. Show independent smooth LoTW and QRZ curves that preserve the observed monthly counts. Include each service's latest count in the legend. For each service, count each distinct positive DXCC code once from the earliest valid UTC QSO month with a stored positive status in the selected cohort and band scope. Use the DXCC reference for continental assignments, with provisional stored assignments where reference data is unavailable. Carry counts forward through months without additions. Use the title format `<Continent> - cumulative DXCC by QSO month (<Band or All bands>)` with a plain hyphen. |
| GRAPH-019 | Outstanding DXCC by continent | Grouped horizontal bars: pending LoTW and pending QRZ entity counts. |
| GRAPH-020 | Band confirmation efficiency matrix | Heatmap of QSO confirmation rate and entity confirmation rate by band for selected service. |

## 7. Additional analytics (subsequent iteration)

These were proposed as extensions to the overview dashboard. They shall not be silently substituted for the core metrics.

| ID | Analysis | Table / graph and calculation |
|---|---|---|
| EXT-001 | New worked DXCC per month | Bar chart and table, using first-ever QSO date per code. |
| EXT-002 | New band-entity pairs per month | Bar chart and table, using first-ever QSO date per eligible pair. |
| EXT-003 | DX efficiency | Line chart and table, new worked codes per 100 QSOs per period; first-ever status determined from full database history. |
| EXT-004 | Confirmation latency | Separate histograms and median/percentile table per service; earliest validated positive receipt date minus QSO start; report missing, ambiguous or negative delays separately. |
| EXT-005 | Age-adjusted confirmation rates | Separate service curves and table at 30, 90, 180 days; denominator only QSOs old enough for each interval, numerator positive confirmations received within interval; validated receipt dates/history required. |
| EXT-006 | Productive operating hours | UTC hour × band QSO-count heatmap and table. Counts reflect operating activity, not propagation probability without exposure data. |
| EXT-007 | Seasonal activity | Month × band QSO-count heatmap and table. |
| EXT-008 | Geographical activity | Continent × band QSO-count heatmap and table. |
| EXT-009 | DX reach | Distance by band box plot and count/median/quartile table, after validating units and missing values. |
| EXT-010 | Antenna performance | Worked/confirmed DXCC by antenna and service, QSO volume and new entities per 100 QSOs; grouped bars and table; validate antenna field semantics and distinguish correlation from causal performance. |
| EXT-011 | QRZ award progress | Separate award tables and progress charts only after obtaining verified award rules and eligibility data. |

Historical confirmation curves must distinguish current confirmed status grouped by QSO date from confirmations actually received by a historical date. If only current status exists, label cohort curves explicitly; never reconstruct historical status changes without evidence.

## 8. Presentation and execution

Use the source log's recorded station callsign in both the HTML page title and the main report heading. If the log contains multiple station callsigns, display the distinct normalized values.

Place the source snapshot filename, recorded original Log4OM database path, snapshot checksum, cutoff, calculation version, and DXCC reference filename within the Database snapshot panel. Mark the original path unavailable when the snapshot has no verified provenance. Put the DXCC reference checksum in the JSON metadata. Keep confirmation semantics and QRZ eligibility guidance in the relevant metric documentation and out of the summary.

Show global start and end date controls at the top of both HTML report formats. The default values shall be the oldest and newest valid UTC QSO dates in the source database. Applying dates shall regenerate the entire report's KPIs, tables, charts and exports through the deterministic engine. Both selected calendar days are inclusive in the interface. Convert the selected end day to the next UTC midnight for the engine's exclusive end filter, and continue to respect the explicit report cutoff. Reset shall restore the default full-cohort view. The standalone HTML date controls submit to the local report service started with `generate_report.py --serve`. Both GRAPH-018 selectors shall also work directly in the standalone HTML.

On date submission, show a recalculation status immediately and disable repeat submissions while the request is pending. Serve the updated report and exports before rendering PNGs. Each chart shall load independently, show a loading status, and offer a retry if its image fails to load. Reuse successfully rendered images for the same report range. Show an availability message when the selected cohort has insufficient data for a chart.

| ID | Requirement |
|---|---|
| REP-001 | Provide Overview, Activity, Confirmations, DXCC (including continents and pending tables), and AI Chat views in the future application. |
| REP-002 | Standard reports shall run without an LLM or network access. |
| REP-003 | Provide `generate_report.py --database <path>` with optional date, band, mode, cutoff, and output options. If no cutoff is supplied, use the first whole UTC second strictly after the newest valid QSO in the same database snapshot, before applying filters. Record the effective cutoff and label it automatic. If there are no valid QSO timestamps, require an explicit cutoff. |
| REP-004 | Output `statistics.json`, `performance_report.html`, `dxcc_gap_report.html`, CSV tables and PNG charts with stable identifiers and filenames. Both HTML pages shall show **Performance report** and **DXCC gap analysis** links at the top, identify the active view, and preserve the applied date range and snapshot when switching views. |
| REP-005 | Keep read-only snapshot access in `database.py` with fixed queries, calculation functions in `analytics.py`, the provider-neutral interface in `tools.py`, and presentation in `dashboard.py`. Keep `analyze()` as the full-report coordinator. |
| REP-006 | Expose named, typed tool functions with validated parameters and JSON-serializable results. Each operation shall invoke the same engine functions as the complete report and execute only that section and its prerequisites. Include input provenance and any applicable availability notice. |
| REP-007 | Agent instructions shall require the supplied report script for standard reports and existing analytical tools for focused requests. If inputs or tools are unavailable, disclose the limitation. |
| REP-008 | No output shall imply official DXCC credit or QRZ award equivalence unless eligibility and authoritative credit sources have been validated. |
| REP-009 | Use descriptive names, focused functions, and concise documentation. Keep one implementation for each calculation. The analytical tools shall run without provider SDKs, frameworks, network access, or rendering dependencies. |
| REP-010 | Architecture-only changes shall preserve formulas, filtering, sorting, rounding, quality rules, output schemas, CLI options, and report presentation. Record pre-existing defects separately for approval. |
| REP-011 | Present ad hoc charts and tables in chat by default. Use the existing deterministic tools and keep the standard report and its artifacts intact unless the user explicitly requests a report change. |
| REP-012 | For a request for the monthly confirmation comparison, default to 40 m and 20 m unless the user specifies other bands. Show monthly LoTW and QRZ confirmation rates separately for each band in a chart, with a matching table of UTC month, band, total QSOs, and confirmed QSO counts for both services. Use the monthly activity tool separately for each band with the same cutoff and date filters so that each rate uses that band's QSO total. |
| REP-013 | Provide a snapshot preparation workflow that detects the standard Windows Log4OM 2 installation and reads the active profile's configured SQLite source. Accept an explicit SQLite source or configuration path. If discovery cannot identify an active SQLite logbook, request an explicit source. |
| REP-014 | Copy the source with the SQLite backup API using a read-only connection. Verify SQLite integrity and the required Log4OM query before publishing a timestamped file in `data/`. Save the original source path and the snapshot SHA-256 with the copy. Preserve previous snapshots and existing reports. Return the new path and SHA-256. |
| REP-015 | Show two grey panels at the top of the report, Analysis date range and Database snapshot, with matching borders and a small gap between them. Place the Refresh analysis snapshot button and summary together in the Database snapshot panel. Run the existing snapshot workflow on request and show progress or the failure reason. On success, recalculate the report on the new snapshot using the applied date, band, and mode filters. Recompute an automatic cutoff from the new snapshot and retain an explicitly supplied cutoff. Update the source filename, checksum, and effective cutoff in the summary. The standalone report shall link to the local report service for this action. |
| REP-016 | Store temporary interactive report files under `.log4om-cache/reports/`, with a separate folder per service session. On normal shutdown, remove that session's folder and preserve files in `data/` and `output/`. Files left by an interrupted session can be removed after that session stops. |
| REP-017 | Generate the Standard DXCC gap analysis report (`dxcc_gap_report.html`) on every standard full report run and link the two HTML pages. Use the same analyzed snapshot, cutoff, date filters, and existing CSV exports. Show Unworked DXCC entities first, then the separate LoTW and QRZ pending lists, then the all-band and Challenge-band gap overview. Give each list its own Band and Continent selectors. Unworked DXCC defaults to 80 m and Europe, with All bands as a fallback if 80 m is excluded. Each pending list defaults to All bands and All continents and shows entities with no recorded confirmation on any band in the report. Selecting a band shows the entities pending on that band. The gap overview follows the Unworked DXCC continent selector. Allow date filters and snapshot refresh from the interactive gap page. |
| REP-018 | Both interactive report views shall offer a downloadable PDF with the available standard charts and four DXCC gap tables. Use the current gap selections from the DXCC gap page or default gap selections from the performance page. Include source, cutoff, filters, and reference provenance. Export the default GRAPH-018 view. Place GRAPH-005 and GRAPH-006 on the same page. Flow the gap tables down the page with a small gap and repeat column headings on continuation pages. |
| REP-019 | While preparing a PDF, show progress and replace **Save report PDF** with **Cancel PDF**. Cancellation shall discard unfinished output. Closing the desktop window or choosing **Exit app** shall stop the renderer without waiting for the export to finish. |
| REP-020 | Display the author, callsign, app version, and release date below the title of both report pages and on the PDF cover. Link to the project's GitHub repository. |
| REP-021 | Document direct local Python access through `tools.py`, optional Streamable HTTP MCP access, and the bundled Codex skills. Package the README banner with the Windows releases. |
| REP-022 | After Gap overview, show the Challenge matrix and callsign follow-up with a shared LoTW / QRZ selector. Compute both independently in the engine and save them in `statistics.json` under `challenge_gaps`. Apply report filters and cutoff, restrict the ten Challenge bands to those selected, and use only active reference codes and canonical continents. Show an availability message if the reference is missing or no Challenge bands are selected. Include the HTML template in both Windows packages. |
| REP-023 | In DXCC entity view, show entity name, code, continent, one column per Challenge band and confirmed band count. Mark each pair green C if any qualifying QSO confirms it for the service, orange P if worked without confirmation, or grey U if unworked. Filter rows and totals by continent. In Continent view, show a heatmap with C / P / U counts and confirmed percentage of all current entities in each continent per band. Include row and column totals in both views. Calculate aggregate percentages from confirmed pairs divided by possible pairs in scope. |
| REP-024 | Across all continents, list callsigns with at least two distinct pending Challenge pairs. Exclude a pair for every callsign if any contact confirms it for the selected service. Group by trimmed uppercase callsign, skip blank callsigns, align entity, continent and outstanding bands per entity, and show pair count and latest qualifying QSO in UTC. Sort by descending count then ascending callsign. Multiple candidates may share a pair. |

## 9. Acceptance criteria

| ID | Test |
|---|---|
| AT-001 | Identical database snapshot, filters, cutoff, reference data and analytics version produce identical numerical results and chart data. |
| AT-002 | All-time QSO totals reconcile with year, band and mode buckets, including unknown/invalid-date buckets. |
| AT-003 | For each service and cohort, confirmed + pending = total; confirmed never exceeds total. |
| AT-004 | Duplicate positive service objects count once; a positive QRZ status alone never increments LoTW and vice versa. Other services have no effect. |
| AT-005 | Confirmed DXCC sets are subsets of worked sets; pending tables exactly equal the set differences and reconcile with KPI totals. |
| AT-006 | Repeated QSOs with one entity on one band count once as a band-entity pair; sums of ten eligible band rows reconcile with pair totals. |
| AT-007 | Continental conflict fixture reports ambiguity; canonical reference classification produces additive counts when assignments are complete and unique. Coverage is unavailable without reference denominators. |
| AT-008 | Invalid JSON, absent keys, unknown labels, zero denominators and missing reference files produce documented outcomes without crashes or invented values. |
| AT-009 | Date filters use inclusive start/exclusive end, correct UTC boundaries and zero-month buckets; partial periods labeled. |
| AT-010 | Tables and charts agree with JSON output; all rates derive from unrounded counts; neither combined-service metrics nor misleading stacked service totals appear. |
| AT-011 | Original database checksum is unchanged after reporting on a static snapshot; attempted writes fail. |
| AT-012 | Empty logbook and no-pending cases render valid reports. |
| AT-013 | Tests run without an LLM. Each tool returns the same section as the complete report for identical inputs. Tests verify invalid arguments, deterministic results, and that single-section calls skip unrelated calculations. |
| AT-014 | Historical and extension metrics requiring unsupported semantics return an explicit unavailable status rather than guesses. |
| AT-015 | For an architecture-only change, preserve a baseline with its provenance. Compare the JSON, CSV, HTML and PNGs produced by the same CLI invocation and environment. Document approved technical metadata differences separately and verify the source database checksum is unchanged. |
| AT-016 | Snapshot preparation selects the active profile and captures committed records from a live SQLite WAL. The source and earlier snapshots remain unchanged. An invalid source produces no published snapshot. |
| AT-017 | Start the interactive service and verify its generated report files are under `.log4om-cache/reports/`. Shut it down normally and verify its session folder is removed and the saved snapshots and report exports are unchanged. |
| AT-018 | Run a report without a cutoff and verify that it includes the newest valid QSO, including a fractional-second timestamp. Refresh the snapshot and verify that the automatic cutoff advances when a newer QSO is present, while an explicit cutoff remains fixed. Reapply the same selected calendar days after refresh. |
| AT-019 | Open the gap report and verify the Unworked DXCC defaults and the All bands and All continents defaults in both pending lists. Change the band and continent in each list and verify it uses its own selection. Verify the overview follows the Unworked DXCC continent and highlights its selected band. |
| AT-020 | Switch service and aggregation. Check active entity cells against TABLE-013 and TABLE-015 for each Challenge band. Verify filtered totals, continental denominators, exclusion of deleted entities and 60 m, and handling of missing reference data. |
| AT-021 | Repeat a QSO, work a second entity on the same band, and confirm one pair via another callsign on LoTW only. Verify deduplication, independent QRZ eligibility, latest qualifying date, threshold and sort order. Verify both Windows packages contain the Challenge template. |

## 10. Integration decisions and open items

- Confirmation JSON mappings are used here as the agreed operational reporting convention from the conversation and semantics document; independent vendor verification of the full internal encoding remains incomplete.
- Independent QRZ eligibility, official award credit, historical confirmation accuracy, and antenna and distance semantics remain open. The project reference is documented in `docs/DXCC_ENTITIES.md`.
