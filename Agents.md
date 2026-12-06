# Deterministic Log4OM analytics — project instructions

For standard station analytics, NEVER invent SQL or compute KPIs using an LLM. Execute `generate_report.py` and reuse its JSON. Use the report generator's newest-QSO cutoff by default and pass an explicit UTC cutoff when requested. Direct calls to `analytics.analyze(...)` require an explicit UTC cutoff. Treat the LLM as an explanatory interface only.

Use `REQUIREMENTS.md` and `ANALYTICS_RULES.md` as the operational specification. LoTW and QRZ are independent. `CT=LOTW/QRZCOM` and `R=Yes` are the fixed operational confirmation convention. `RD` alone does not confirm. Do not equate any result to official ARRL DXCC credit or QRZ award credit. Without a verified DXCC entity reference, continental results are explicitly provisional and coverage is unavailable. Historical receipt-date analytics remain unavailable without verification.

Report the database snapshot checksum, calculation version, cutoff, filters, quality exceptions and unsupported metrics. If scripts/database are missing, disclose the inability to calculate instead of substituting examples.

Run: `python generate_report.py --database path/to/logbook.SQLite --reference DXCC_ENTITIES.csv --output output`

Use the project-root `DXCC_ENTITIES.csv` for canonical continent assignments and any total eligible DXCC denominator. Count active reference entities only for current coverage, and record the reference filename and SHA-256. GRAPH-016 uses the active totals by continent separately for LoTW and QRZ. GRAPH-018 uses the reference for continent assignments and accumulates each entity independently by its first qualifying QSO month for each service, using current recorded confirmation status.

For a focused analysis, call the matching read-only function in `tools.py` with an explicit UTC cutoff. See `TOOLS.md` for operations and arguments. Use the existing report generator for a complete report. Reuse the deterministic calculation behind each tool.

Present ad hoc charts and tables in chat by default. Keep the standard report and its artifacts intact unless the user explicitly asks for a report change.

For one-off Log4OM charts and tables in chat, follow `.agents/skills/log4om-chat-analysis/SKILL.md`.

When the user requests the Standard DXCC gap analysis report, use `generate_report.py` and provide `dxcc_gap_report.html`. The standard report command generates both HTML reports. For DXCC gap questions in chat, follow `.agents/skills/dxcc-gap-report/SKILL.md`.

For preparing or refreshing a local analysis copy of a Log4OM logbook, follow `.agents/skills/prepare-log4om-snapshot/SKILL.md`. Use the exact saved snapshot path when the request also includes analysis.

Treat “monthly confirmation comparison” as a request for a chart of monthly LoTW and QRZ confirmation rates for 40 m and 20 m, with a matching table of monthly total QSOs and confirmed counts for each service and band. Use `get_qso_activity(..., breakdown="monthly")` separately for each band with the same cutoff and date filters. Use any bands the user specifies in place of the defaults.

Keep changes simple and readable. Prefer descriptive names, focused functions, and concise documentation. Keep SQL in the database access layer, calculations in the engine, and formatting in the reporting layer. Preserve existing behavior during refactoring. Record suspected defects separately and get explicit approval before changing their behavior.

## Standard performance analysis

When the user requests a standard analysis, standard report or performance report:

1. Identify the SQLite database specified by the user in `data` folder.
2. Execute `generate_report.py` using that database and the project DXCC entity reference when present.
3. Apply the default calculation rules and filters defined in `REQUIREMENTS.md`.
4. Generate all required statistics, tables and graphs.
5. Present the overview statistics and provide access to the generated artifacts in `output` folder
6. Report any data-quality issues or unavailable metrics.

Always use the existing deterministic analytics engine. Do not generate alternative SQL queries or independently recalculate predefined statistics.

Never modify the source database. Do not change the analytics implementation unless explicitly requested by the user.
