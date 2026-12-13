# Log4OM analytics architecture

The project uses one deterministic engine for full reports and individual agent requests. The refactor extracts the operations previously embedded in `analyze()` so a caller can request a single result without building the rest of the report.

| Component | Responsibility |
|---|---|
| `log4om_analysis/database.py`, `log4om_analysis/queries.sql` | Read the log with fixed queries. Open the source in SQLite read-only and query-only mode, back it up to a temporary snapshot, and read and hash that snapshot. |
| `log4om_analysis/analytics.py` | Validate the analysis scope, normalize and filter the snapshot into a `Cohort`, and calculate results with focused functions. `analyze()` assembles the existing full-report payload. |
| `tools.py` | Validate tool arguments, select an existing result section, and return a JSON-serializable response with provenance and relevant availability notices. |
| `mcp_server.py` | Optional loopback MCP server over Streamable HTTP. Exposes the five read-only `tools.py` functions with the database and DXCC reference set at startup. |
| `generate_report.py`, `log4om_analysis/dashboard.py` | Serve and export reports, render HTML and PNGs, and define the author credit and GitHub link shared by the report pages and PDF cover. |
| `log4om_analysis/report_pdf.py`, `log4om_analysis/gap_tables.py` | Render standard graphs and the four filtered DXCC gap tables in a separate process. Cache the PDF by snapshot, date range, and gap selections. The browser shows progress and downloads the finished file. Cancellation or app exit discards unfinished output. |
| `Start Log4OM Analysis.cmd`, `log4om_analysis/launcher.py` | Windows installer and launcher. Prepare or reuse the local Python environment, remember the selected logbook, create a verified snapshot, and start the interactive report service. |
| `log4om_analysis/desktop.py`, `scripts/windows/` | Open the loopback reports in a dedicated Microsoft Edge window. Closing the window or choosing **Exit app** ends the report session. Setup installs per user and offers a desktop shortcut and automatic MCP startup. |
| `scripts/windows/DesktopLauncher.cs` | Show startup progress until Edge requests the initial report. A per-installation mutex prevents duplicate desktop sessions in the same Windows session. |
| `log4om_analysis/desktop_mcp.py` | On opt-in, start the existing MCP server with the desktop session’s initial snapshot. Stop the process when the desktop session ends. A startup failure displays a warning and the report still opens. |
| `scripts/build_windows_release.py` | Package the launcher, code, reference, documentation, and project skills into a release ZIP from an explicit file list. |
| `scripts/build_windows_installer.py`, `scripts/windows/` | Build the per-user Windows installer with the .NET Framework C# compiler. Setup installs to the selected folder, embeds the radio and chart icon, and registers uninstall under the current user. The uninstaller shows progress while a separate PowerShell runspace removes installed files and shortcuts. Snapshots, reports, and settings are preserved. |

## Start an analysis

```mermaid
flowchart LR
    User["Operator"] -->|Ask a question in chat| Agent["LLM agent"]
    Agent -->|Import and call with local Python| Tools["tools.py"]
    Tools -->|Return the requested result| Agent
    Agent -->|Present a chart or table| User
    User -->|Optional MCP setup| MCPLauncher["Start Log4OM MCP.cmd"]
    MCPLauncher -->|Start with the selected snapshot| MCP["Local MCP server (mcp_server.py)"]
    Agent <-->|Streamable HTTP tool calls and results| MCP
    MCP <-->|Call read-only functions and return results| Tools
    User -->|Open the installed app| Desktop["Log4OM Analysis.exe"]
    Desktop -->|Start desktop report session| Server
    Server <-->|Serve reports and handle controls| Edge["Dedicated Edge window"]
    User -->|Double-click the launcher| Launcher["Start Log4OM Analysis.cmd"]
    Launcher -->|Start generate_report.py with --serve| Server["Local web server (Python HTTPServer on 127.0.0.1)"]
    Server -->|Serve both interactive reports| Browser["Browser"]
    Browser -->|Apply dates or refresh snapshot| Server
    User -->|Run the report command directly| CLI
    CLI["generate_report.py"] -->|Write static HTML and assets| Output["output/"]
    Output -->|Open saved HTML directly| Browser
```

**Direct Python access.** Open the project in Codex or another agent that can run local Python. The agent can import `tools.py`, call it with an explicit UTC cutoff, and present the results in chat. Codex loads the bundled snapshot, chat analysis, and DXCC gap workflows from `.agents/skills/`.

**Optional MCP.** Connect an MCP-capable client to `http://127.0.0.1:8766/mcp`. Start MCP manually with `Start Log4OM MCP.cmd` and select a saved snapshot, or enable automatic startup in desktop Setup. In automatic mode the desktop launcher passes the initial snapshot to the MCP process and stops it when the desktop report session ends. Both modes expose the same read-only functions in `tools.py`.

**Interactive reports.** The installed app opens a dedicated Edge window. The portable `Start Log4OM Analysis.cmd` launcher opens the default browser. Both prepare a snapshot and start Python’s built-in HTTP server on an available loopback port. The server handles **Apply dates**, **Refresh analysis snapshot**, and **Save report PDF**. In the installed app, **Exit app** closes the desktop session.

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
- **GRAPH-010** combines the worked DXCC timeline with independent LoTW and QRZ series using the same first-confirmed-QSO rule as GRAPH-018. Its three series are supplied in `chart_data`.
- **GRAPH-017** uses `lotw_band_coverage` and the active continent totals from `continental_coverage`. The engine supplies the resulting percentages and counts in `chart_data` for the renderer.
- **GRAPH-010 and GRAPH-018** use the same presentation-only smoothing between monthly samples. GRAPH-010 places Mixed DXCC milestone markers at observed LoTW crossing months.
- **Entity lists and timelines** use `pending_entities`, `pending_status_matrix`, `pending_band_entities`, `unworked_dxcc`, `cumulative_worked_dxcc`, and `cumulative_confirmed_dxcc`.

These functions accept normalized rows, date boundaries, or prepared groups as arguments and return the same dictionaries or rows used in the report. Section selection computes prerequisites on demand and shares them only within that request. Each tool call creates one consistent snapshot, so separate calls can see different data if the source changes.

See [TOOLS.md](TOOLS.md) for the public tool interface and [ANALYTICS_RULES.md](ANALYTICS_RULES.md) for calculation rules.
