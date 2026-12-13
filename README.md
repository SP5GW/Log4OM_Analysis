# Log4OM Analysis

Generate deterministic performance reports from a Log4OM SQLite logbook. Reports include QSO activity, separate LoTW and QRZ confirmation figures, and DXCC breakdowns. The same read-only analytics engine serves Python tools for agents.

## How it works

**Your Log4OM database stays untouched.** The package opens the source in SQLite read-only and query-only mode, then uses SQLite's backup API to capture a consistent snapshot. The engine reads that copy. Saved snapshots and report files go into the project's `data/` and `output/` folders.

**The same inputs give the same statistics.** Fixed SQL queries and Python functions apply the same filters, confirmation rules, and rounding every time. With the same snapshot, UTC cutoff, filters, DXCC reference, and calculation version, the full report and the agent tools return the same numbers. Codex selects the tools and explains their results. The engine does the calculations. [Architecture overview](ARCHITECTURE.md)

**Codex is optional.** The Windows launcher opens the interactive reports directly in your browser. [Quick start on Windows](#quick-start-on-windows)

## Quick start on Windows

1. **Install and open.** Extract `Log4OM-Analysis-Windows.zip` to a writable folder and double-click **Start Log4OM Analysis.cmd**. If prompted, install Python 3.10 or later and double-click again. The first setup normally needs internet access. If asked, select your Log4OM SQLite logbook or export. [Python for Windows](https://www.python.org/downloads/windows/)
2. **Use the reports.** The performance report opens in your browser. Switch between **Performance report** and **DXCC gap analysis** at the top of either page. The selected dates and snapshot carry over. Apply a date range or click **Refresh analysis snapshot** from either report. Keep the launcher window open while you use the reports.
3. **Close and reopen.** Close the launcher window or press **Ctrl+C** there to stop the local server. To start again, double-click **Start Log4OM Analysis.cmd**. It reuses your setup and logbook selection, takes a fresh snapshot, and opens a new browser tab.

The launcher starts a local server for **Apply dates** and **Refresh analysis snapshot**. Saved HTML reports in `output/` open directly in your browser without the server. If an old interactive tab shows **ERR_CONNECTION_REFUSED**, double-click the launcher again and use the tab it opens. The browser address may change each time.

To select a specific logbook from PowerShell, run `& '.\Start Log4OM Analysis.cmd' --database 'C:\path\to\logbook.SQLite'`. If a run fails, the launcher keeps its window open so you can read the error.

### Build the Windows release ZIP

Run `python scripts/build_windows_release.py` from the source folder. The resulting `dist/Log4OM-Analysis-Windows.zip` includes the launcher, DXCC reference, and project skills. The builder includes only the files on its release list, so local logbooks, snapshots, reports, and virtual environments stay on your machine.

The Python implementation lives in `log4om_analysis/`. Run `generate_report.py` and `prepare_snapshot.py` from the project folder as before. The launcher stores its settings, temporary report sessions, and Matplotlib cache in `.log4om-cache/`. Open `data/` for snapshots and `output/` for saved reports.

## Run reports with Python

To view the saved reports, open `output/performance_report.html` or `output/dxcc_gap_report.html`. Keep the `charts/` and `tables/` folders alongside them. Global date filters and snapshot refresh require the running interactive report.

To generate reports, install Python 3.10+, open PowerShell in the copied package folder, and install the dependencies. [Python downloads](https://www.python.org/downloads/)

```powershell
python -m pip install -r requirements.txt
```

Run `python prepare_snapshot.py`, then use the snapshot path it prints in the command below. One run generates both HTML reports in `output/`.

```powershell
python generate_report.py --database "data/YOUR-SNAPSHOT.SQLite" --output output
```

## Explore your logbook with Codex

Complete the Python setup above. On Windows, you can install the ChatGPT desktop app, sign in, switch to **Codex**, and open the copied project folder. [Desktop setup](https://learn.chatgpt.com/docs/quickstart)

### Start Codex CLI from the project folder on Windows

1. Install Node.js if you do not already have it. [Node.js downloads](https://nodejs.org/en/download)
2. Open PowerShell in the folder containing this README and run:

   ```powershell
   npm install -g @openai/codex
   codex.cmd
   ```

3. Sign in when prompted. For later sessions, open PowerShell in the project folder and run `codex.cmd` again.

The npm command installs Codex once for use across projects. Starting it from this folder gives it the Log4OM project context. Use `codex.cmd` if `codex` does not start in PowerShell. [Codex CLI setup](https://learn.chatgpt.com/docs/codex/cli)

The bundled workflows are already in `.agents/skills/`. Open the extracted project folder in Codex to use them. If you installed with the Windows launcher, Codex can use `.venv\Scripts\python.exe` for the project commands.

Ask for a report or analysis using the examples below. Codex uses the project instructions and invokes the same Python tools.

## Optional MCP server

On Windows, double-click **Start Log4OM MCP.cmd** and select a saved SQLite snapshot. The launcher reuses or creates `.venv` and installs the optional SDK on first use. Keep the launcher window open while using the tools.

To start manually from the project folder, replace the example path below with your snapshot.

```powershell
python -m pip install -r requirements-mcp.txt
python mcp_server.py --database "data/YOUR-SNAPSHOT.SQLite"
```

In Open WebUI, add a **Streamable HTTP** tool server at `http://127.0.0.1:8766/mcp` if its backend runs on the same host and can reach that address. Keep the command running while using the tools. For example, ask “Show monthly QSO activity on 40 m through `2026-12-01T00:00:00Z`.” Tool calls require an explicit UTC cutoff. The report launcher needs no MCP setup. [Open WebUI MCP setup](https://docs.openwebui.com/features/extensibility/mcp/)

## What to ask the agent

| Workflow | Example request | What you get |
|---|---|---|
| Refresh the analysis snapshot | “Refresh my Log4OM analysis snapshot.” | A verified, timestamped copy of the active Log4OM SQLite logbook in `data/`, with its path and SHA-256. |
| Standard full report | “Generate the standard Log4OM performance report.” | The full HTML report, JSON, CSV tables, and PNG charts in `output`. |
| Standard DXCC gap analysis report | “Generate the standard DXCC gap analysis report.” | The HTML gap report in `output`, generated alongside the standard full report. It shows entities to work and separate LoTW and QRZ follow-ups. |
| Ad hoc analysis | “Show the monthly confirmation comparison for 40 m and 20 m.” | A chart and its underlying QSO counts in chat. The full report stays unchanged. |

Add a database name or cutoff when you want a specific input. Add dates, bands, or modes to narrow the analysis. To refresh the full report, ask for it explicitly.
