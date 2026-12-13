![Log4OM Analysis banner](img/banner_analysis_tool.png)

## About the app

View QSO activity, LoTW and QRZ confirmations, and DXCC gaps from your Log4OM SQLite logbook. The app reads a snapshot and leaves the source logbook untouched. The optional AI workflows are **powered by Codex** and use the same deterministic calculations as the reports. An LLM agent with local Python access can call `tools.py` directly. You can also connect through MCP with a client such as Codex or Open WebUI. [Architecture](ARCHITECTURE.md)

## Quick start on Windows

**Before you install.** Copy only `dist/Log4OM-Analysis-Setup.exe` from the built repository to your PC. Setup contains the app files. If the PC has no local Log4OM SQLite logbook, also copy your own saved `.SQLite` logbook or export from the other PC.

Have Microsoft Edge and Python 3.10 or later installed. The first launch normally needs internet access to install the Python dependencies. [Python for Windows](https://www.python.org/downloads/windows/)

1. **Install.** Run **Log4OM-Analysis-Setup.exe**. Use **Browse** to choose an installation folder if needed, then click **Install**. **Add a desktop shortcut** is checked by default. **Start the MCP server with the desktop app** is optional and off by default.
2. **Open.** Double-click the desktop shortcut or choose **Log4OM Analysis** from the Start menu. Wait for the startup popup to close. If prompted, choose your SQLite logbook. Switch between **Performance report** and **DXCC gap analysis** at the top. Use **Exit app** to close the session.
3. **Uninstall.** Close Log4OM Analysis and Log4OM MCP. Run Setup again and click **Uninstall**, or use **Windows Settings → Apps → Installed apps → Log4OM Analysis → Uninstall**. Confirm and wait for the progress window to finish. Your snapshots, saved reports, and settings are kept.

Use **Save report PDF** on either report page to export the graphs and gap tables. Find `Log4OM-report.pdf` in your Windows **Downloads** folder (`%USERPROFILE%\Downloads` by default), or in the download folder configured in your browser. The gap page uses the band and continent filters you selected. Use **Cancel PDF** to stop an export. [Microsoft Edge download location](https://support.microsoft.com/en-us/edge/find-where-your-browser-is-saving-downloads)

## Portable option

Extract **Log4OM-Analysis-Windows.zip** and double-click **Start Log4OM Analysis.cmd**. Keep the launcher window open to use date filters and snapshot refresh. Saved HTML in `output/` opens directly in a browser. If an old interactive tab shows **ERR_CONNECTION_REFUSED**, reopen the launcher.

## Optional AI clients

- **Direct Python access.** Open the project folder in Codex or another AI agent that can run local Python. The agent can import the read-only analytics functions directly from `tools.py`. MCP is optional for this workflow.
- **MCP connection.** Enable automatic MCP in desktop Setup, or run **Start Log4OM MCP.cmd** and select a snapshot. Connect your client using Streamable HTTP at `http://127.0.0.1:8766/mcp`. See **Connect an AI client** on either report page for Codex, Open WebUI, and other client setup.

The project includes three Codex skills in `.agents/skills/`.

| Skill | What it does |
|---|---|
| `prepare-log4om-snapshot` | Creates or refreshes a verified local copy of the Log4OM SQLite logbook. |
| `log4om-chat-analysis` | Answers focused questions about QSO activity, confirmations, and DXCC with charts and tables in chat. |
| `dxcc-gap-report` | Identifies unworked entities and pending LoTW and QRZ confirmations by band and continent. |

## What to ask the agent

| Workflow | Example prompt |
|---|---|
| Refresh a snapshot | “Refresh my Log4OM analysis snapshot.” |
| Generate the performance report | “Generate the standard Log4OM performance report.” |
| Generate the DXCC gap report | “Generate the standard DXCC gap analysis report.” |
| Compare monthly confirmations | “Show the monthly confirmation comparison for 40 m and 20 m.” |

Add a date range, band, mode, or cutoff to narrow the analysis.

## Build Windows releases

From the source folder, run `python scripts/build_windows_installer.py` on Windows to build the installer and portable ZIP in `dist/`. To build the ZIP alone, run `python scripts/build_windows_release.py`.
