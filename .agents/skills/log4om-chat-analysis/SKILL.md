---
name: log4om-chat-analysis
description: Create one-off Log4OM charts and tables in chat from deterministic analytics. Use for focused questions about QSO activity, LoTW or QRZ confirmations, or DXCC statistics, including the monthly confirmation comparison. Use the standard report workflow for full reports and the DXCC gap report skill for operating and confirmation follow-up plans.
---

# Log4OM chat analysis

Use the project-root `tools.py` functions in [TOOLS.md](../../../TOOLS.md). Present the requested chart or table in chat. Keep the standard performance report and its files intact. If the user asks for a downloadable chart or table, create a separate artifact.

## Set the analysis scope

- Use the requested Log4OM database or the sole database in `data`. Ask which logbook to use if several match.
- Use an explicit UTC cutoff. Prefer the user-specified cutoff or reuse the saved report's cutoff for the same database. Ask for a cutoff if neither is available. Honor any date, band, mode, or service the user names. Use the project DXCC reference when available, especially for continental or eligibility-based results.
- For comparisons across bands, modes, or date ranges, call the tool for each cohort that needs its own denominator. Use the same cutoff and reference and check that snapshot and reference checksums agree across the calls. If the inputs changed, rerun against a consistent source before presenting the comparison.

## Select an existing calculation

| Request | Tool |
|---|---|
| QSO activity by year, month, band, or mode, or cumulative QSOs | `get_qso_activity` with the matching breakdown |
| Overall station KPIs | `get_station_overview` |
| Cohort-wide confirmation counts and rates | `get_confirmation_summary` |
| DXCC counts, continental coverage, or DXCC progress | `get_dxcc_analysis` with the matching breakdown |
| Quality flags or interpretation limits | `get_data_quality` |

For **monthly confirmation comparison**, default to 40 m and 20 m unless the user specifies other bands. Call `get_qso_activity(..., breakdown="monthly")` separately for each band using the same cutoff and date filters. Show the tool's LoTW and QRZ rates by UTC month and band, with a matching table of total QSOs and confirmed counts for each service. Preserve the engine's complete-month window and show undefined rates as N/A.

## Present the result

- Choose a chart suited to the requested comparison, such as a line chart for trends or grouped bars for categories. Keep LoTW and QRZ separate. Include a compact table of underlying values or counts for each chart.
- Reuse tool values and apply presentation filters or ordering as requested. For a metric the tools do not support, explain what is missing and identify the closest available result.
- Label the units and effective reporting period. Give a brief finding and the relevant scope, quality or availability limitations, and provenance required by [Agents.md](../../../Agents.md). Follow [ANALYTICS_RULES.md](../../../ANALYTICS_RULES.md) when interpreting confirmations and DXCC coverage.
