# Log4OM analytics architecture

The project uses one deterministic engine for full reports and individual agent requests. The refactor extracts the operations previously embedded in `analyze()` so a caller can request a single result without building the rest of the report.

| Component | Responsibility |
|---|---|
| `log4om_analysis/database.py`, `log4om_analysis/queries.sql` | Read the log with fixed queries. Open the source in SQLite read-only and query-only mode, back it up to a temporary snapshot, and read and hash that snapshot. |
| `log4om_analysis/analytics.py` | Validate the analysis scope, normalize and filter the snapshot into a `Cohort`, and calculate results with focused functions. `analyze()` assembles the existing full-report payload. |
| `tools.py` | Validate tool arguments, select an existing result section, and return a JSON-serializable response with provenance and relevant availability notices. |
| `mcp_server.py` | Optional loopback MCP server over Streamable HTTP. Exposes the five read-only `tools.py` functions with the database and DXCC reference set at startup. |
| `generate_report.py`, `log4om_analysis/dashboard.py` | Run the existing CLI and local report service, export the structured results, and render HTML and PNGs. |
| `Start Log4OM Analysis.cmd`, `log4om_analysis/launcher.py` | Windows installer and launcher. Prepare or reuse the local Python environment, remember the selected logbook, create a verified snapshot, and start the interactive report service. |
| `scripts/build_windows_release.py` | Package the launcher, code, reference, documentation, and project skills into a release ZIP from an explicit file list. |

## Start an analysis

```mermaid
flowchart LR
    User["Operator"] -->|Ask a question in chat| Agent["LLM agent"]
    Agent -->|Call a tool with logbook, UTC cutoff, and filters| Tools["tools.py"]
    Tools -->|Return the requested result| Agent
    Agent -->|Present a chart or table| User
    User -->|Optional MCP setup| MCPLauncher["Start Log4OM MCP.cmd"]
    MCPLauncher -->|Start with the selected snapshot| MCP["Local MCP server (mcp_server.py)"]
    Agent <-->|Streamable HTTP tool calls and results| MCP
    MCP <-->|Call read-only functions and return results| Tools
    User -->|Double-click the launcher| Launcher["Start Log4OM Analysis.cmd"]
    Launcher -->|Start generate_report.py with --serve| Server["Local web server (Python HTTPServer on 127.0.0.1)"]
    Server -->|Serve both interactive reports| Browser["Browser"]
    Browser -->|Apply dates or refresh snapshot| Server
    User -->|Run the report command directly| CLI
    CLI["generate_report.py"] -->|Write static HTML and assets| Output["output/"]
    Output -->|Open saved HTML directly| Browser
```

**LLM interaction.** Open the project in Codex and ask “Show my monthly LoTW and QRZ confirmation rates for 40 m and 20 m.” The agent calls the existing analytics tools with an explicit UTC cutoff, then uses their results to present the chart and matching counts in chat.

**Optional MCP.** Double-click `Start Log4OM MCP.cmd`, select a saved snapshot, and connect an MCP-capable client to `http://127.0.0.1:8766/mcp`. The client calls the same read-only functions in `tools.py`. The MCP server runs independently of the browser report server.

**Interactive reports.** Double-click `Start Log4OM Analysis.cmd` to prepare a snapshot and start Python’s built-in HTTP server on an available loopback port. The launcher opens the browser once the initial report is ready. **Apply dates** sends the selected UTC dates to the server so Python can recalculate the reports. **Refresh analysis snapshot** asks the server to copy the selected source logbook and rebuild both views. The interactive address works while the launcher is running.

**Static reports.** Run this from the project folder using the actual snapshot path to generate both HTML reports.

```powershell
python generate_report.py --database "data/logbook.SQLite" --reference DXCC_ENTITIES.csv --output output
```

Open `output/performance_report.html` or `output/dxcc_gap_report.html` directly in your browser. The saved charts, tables, and report navigation work without a server. To apply a new global date range or refresh the snapshot, open the interactive reports with the launcher. The export command uses the latest valid QSO to derive the cutoff by default.

## Analysis data flow

Solid arrows show how data moves through the analysis. Dotted arrows show who calls `load_cohort()`.

```mermaid
flowchart TD
    DB[("Input SQLite logbook or saved snapshot")]
    DB -->|SQLite backup| Temp[("Temporary SQLite snapshot")]
    Temp -->|Read rows and hash the copy| Read["database.read_snapshot()"]
    Read -->|QSO rows and snapshot metadata| Load["analytics.load_cohort()"]
    Load -->|Normalize and filter| Cohort["In-memory Cohort"]
    Cohort -->|Calculation input| Calc["analytics.calculate_sections()"]
    Calc -->|Requested section| ToolResult["Tool response"]
    Calc -->|All sections| Report["Full report payload"]
    Report --> Export["JSON, CSV, charts, and HTML"]

    Tools["tools.py"] -.->|Calls| Load
    Full["Full report via analyze() or analyze_latest()"] -.->|Calls| Load
```

The Windows launcher saves a reusable snapshot in `data/` and passes it to the report generator as the input SQLite file at the top of the diagram. `read_snapshot()` removes its temporary SQLite copy before returning the rows and metadata that `load_cohort()` uses to build the cohort.

For example, `get_qso_activity(..., breakdown="monthly")` loads a cohort and requests TABLE-006. The engine groups rows by QSO month and calls `monthly_activity()`. A full report calls the same function and shares the monthly grouping with the cumulative QSO table.

## Calculation functions

- **QSO activity and confirmations** use `service_counts`, `confirmation_summary`, `qso_activity_breakdown`, `annual_activity`, `monthly_activity`, and `cumulative_qso_activity`.
- **Overview and quality** use `station_overview` and `data_quality`.
- **DXCC breakdowns** use `dxcc_by_band`, `dxcc_by_continent`, `continental_coverage`, and `confirmed_dxcc_by_continent_band`.
- **Entity lists and timelines** use `pending_entities`, `pending_status_matrix`, `pending_band_entities`, `unworked_dxcc`, `cumulative_worked_dxcc`, and `cumulative_confirmed_dxcc`.

These functions accept normalized rows, date boundaries, or prepared groups as arguments and return the same dictionaries or rows used in the report. Section selection computes prerequisites on demand and shares them only within that request. Each tool call creates one consistent snapshot, so separate calls can see different data if the source changes.

See [TOOLS.md](TOOLS.md) for the public tool interface and [ANALYTICS_RULES.md](ANALYTICS_RULES.md) for calculation rules.
