# Log4OM Analysis

Generate deterministic performance reports from a Log4OM SQLite logbook. Reports include QSO activity, separate LoTW and QRZ confirmation figures, and DXCC breakdowns. The same read-only analytics engine serves Python tools for agents.

## How it works

**Your Log4OM database stays untouched.** The package opens the source in SQLite read-only and query-only mode, then uses SQLite's backup API to capture a consistent snapshot. The engine reads that copy. Saved snapshots and report files go into the project's `data/` and `output/` folders.

**The same inputs give the same statistics.** Fixed SQL queries and Python functions apply the same filters, confirmation rules, and rounding every time. With the same snapshot, UTC cutoff, filters, DXCC reference, and calculation version, the full report and the agent tools return the same numbers. Codex selects the tools and explains their results. The engine does the calculations. [Architecture overview](ARCHITECTURE.md)

**Codex is optional.** You can generate the complete report with Python, including the HTML report, charts, and downloadable tables. [Run reports with Python](#run-reports-with-python)

## Quick start on Windows

1. Download `Log4OM-Analysis-Windows.zip` from the project's GitHub Releases and extract it to a writable folder.
2. Double-click **Start Log4OM Analysis.cmd**. If prompted, install Python 3.10 or later, then double-click the launcher again. The first dependency installation normally needs internet access. [Python for Windows](https://www.python.org/downloads/windows/)
3. If the launcher cannot locate the active Log4OM 2 SQLite logbook, choose the logbook or an SQLite export in the file picker.

The launcher creates a private `.venv` and reuses it on later runs. Each run creates a verified snapshot in `data/`, generates both HTML reports in `output/`, and opens the performance report. Double-click the launcher again to refresh the reports, or open either HTML file in `output/` to view the saved results.

To select a specific logbook from PowerShell, run `& '.\Start Log4OM Analysis.cmd' --database 'C:\path\to\logbook.SQLite'`. If a run fails, the launcher keeps its window open so you can read the error.

### Build the Windows release ZIP

Run `python build_windows_release.py` from the source folder. The resulting `dist/Log4OM-Analysis-Windows.zip` includes the launcher, DXCC reference, and project skills. The builder includes only the files on its release list, so local logbooks, snapshots, reports, and virtual environments stay on your machine.

## Run reports with Python

To view an existing report, open `output/performance_report.html` in a browser. Keep the `charts/` and `tables/` folders alongside it.

To generate reports, install Python 3.10+, open PowerShell in the copied package folder, and install the dependencies. [Python downloads](https://www.python.org/downloads/)

```powershell
python -m pip install -r requirements.txt
```

The [snapshot](#refresh-the-analysis-snapshot) and [full report](#generate-the-standard-full-report) workflows run locally without an AI model.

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

## What to ask the agent

| Workflow | Example request | What you get |
|---|---|---|
| [Refresh the analysis snapshot](#refresh-the-analysis-snapshot) | “Refresh my Log4OM analysis snapshot.” | A verified, timestamped copy of the active Log4OM SQLite logbook in `data/`, with its path and SHA-256. |
| [Standard full report](#generate-the-standard-full-report) | “Generate the standard Log4OM performance report.” | The full HTML report, JSON, CSV tables, and PNG charts in `output`. |
| [Standard DXCC gap analysis report](#standard-dxcc-gap-analysis-report) | “Generate the standard DXCC gap analysis report.” | The HTML gap report in `output`, generated alongside the standard full report. It shows entities to work and separate LoTW and QRZ follow-ups. |
| [Ad hoc analysis](#ad-hoc-charts-and-tables) | “Show the monthly confirmation comparison for 40 m and 20 m.” | A chart and its underlying QSO counts in chat. The full report stays unchanged. |

Add a database name or cutoff when you want a specific input. Add dates, bands, or modes to narrow the analysis. To refresh the full report, ask for it explicitly.

## Refresh the analysis snapshot

Ask **“Refresh my Log4OM analysis snapshot.”** The [snapshot skill](.agents/skills/prepare-log4om-snapshot/SKILL.md) checks the standard Windows installation folders and uses the active Log4OM 2 profile's SQLite path. It creates a verified, timestamped copy in `data/` and returns its path and SHA-256. Existing snapshots and reports remain available.

```powershell
python prepare_snapshot.py
python prepare_snapshot.py --database "C:\path\to\logbook.SQLite"
```

Use the second command for a known logbook or an SQLite export. A portable installation can use `--config <path-to-config.json>`. If you need to locate your active SQLite file, check the lower-right status area in Log4OM. [Log4OM 2 user manual](https://www.log4om.com/l4ong/usermanual/Log4OMNG_ENU_ADV.pdf#page=126)

To refresh the report too, ask **“Generate the standard report using the new snapshot.”**

In the interactive report, click **Refresh analysis snapshot** directly below **Analysis date range**. The report recalculates from the new snapshot using the applied dates and cutoff, and **Source** shows the new filename. The button in a standalone HTML export opens the local report service for this action.

## Generate the standard full report

Ask **“Generate the standard Log4OM performance report using the new snapshot.”** To generate it directly, run the following from the project folder with your snapshot path.

```powershell
python generate_report.py --database data/logbook.SQLite --output output
```

Open `output/performance_report.html` to view the result. Add `--serve` to the command and open the address it prints to use the global date controls and snapshot refresh button.

The cutoff defaults to the first whole UTC second after the latest valid QSO and advances when you refresh the interactive snapshot. For a fixed historical report, pass an explicit cutoff such as `--cutoff 2026-12-06T00:00:00Z`. The report keeps that cutoff on refresh.

The local report service keeps temporary session files in `.log4om-cache/reports/` and removes its session folder when it shuts down normally.

Run `python generate_report.py --help` for filters and reference options. Run `python -m unittest discover -s tests -v` to verify the installation.

## Standard DXCC gap analysis report

The same report command generates `output/dxcc_gap_report.html` alongside `output/performance_report.html`. Open it directly or follow **Open the standard DXCC gap analysis report** from the full report. **Unworked DXCC entities** defaults to **80 m** and **Europe**. The LoTW and QRZ pending lists each have their own Band and Continent selectors and start at **All bands** and **All continents**. The gap overview follows the continent selected under Unworked DXCC. With `--serve`, you can apply dates or refresh the shared snapshot from either page.

## Ask an agent in chat

Ad hoc charts and tables appear in chat by default. The agent uses deterministic analytics and keeps the standard report and its files intact unless you explicitly ask to change them.

### Ad hoc charts and tables

Use the [Log4OM chat analysis skill](.agents/skills/log4om-chat-analysis/SKILL.md) with requests like “Show my QSO counts by mode this year” or “Plot continental DXCC coverage.” Charts come with a compact table of the underlying values. You can specify dates, bands, modes, or a confirmation service.

> Show the monthly confirmation comparison.

This request gives you a chart of monthly LoTW and QRZ confirmation rates for **40 m and 20 m** and a table with total QSOs and confirmed counts for each month, band, and service. You can specify different bands or dates in the same prompt. Include the dates from the report if you want to match a range selected in your browser.

### DXCC gap questions in chat

The [DXCC gap report skill](.agents/skills/dxcc-gap-report/SKILL.md) lists active entities you still need to work and worked entities to follow up on for LoTW or QRZ. Ask in your own words. For example:

- “DXCC gaps for Europe on 160 and 80 m” shows unworked entities and both confirmation backlogs for those bands.
- “What do I still need to work in Africa on 40 m?” focuses on unworked entities.
- “What’s still pending on LoTW on 20 m?” focuses on LoTW follow-up.
- “DXCC gap report” gives an all-band overview and a breakdown for the ten Challenge bands across all continents.

Add a date range, band, continent, or service to narrow the results. The skill uses your full log through the saved report’s cutoff by default when that report is available for the same database. Results appear in chat, and the standard performance report stays intact.

## Call an analytical tool

An agent can invoke a single predefined operation through `tools.py`.

```python
from tools import get_qso_activity

result = get_qso_activity(
    "data/logbook.SQLite",
    cutoff="2026-12-06T00:00:00Z",
    breakdown="monthly",
    bands=["40m"],
)
monthly_rows = result["data"]
```

The result includes the calculated rows and input provenance. See [TOOLS.md](TOOLS.md) for available operations, [ARCHITECTURE.md](ARCHITECTURE.md) for component responsibilities, and [ANALYTICS_RULES.md](ANALYTICS_RULES.md) for interpretation.
