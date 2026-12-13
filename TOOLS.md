# Analytical tools for agents

An agent that can run local Python can import these functions directly from `tools.py`. Each call runs one predefined analytical operation against a read-only snapshot. For clients that connect over MCP, the optional `mcp_server.py` exposes the same functions and takes the database and DXCC reference at startup. Use the existing CLI for a complete report.

## Shared parameters

| Parameter | Type | Meaning |
|---|---|---|
| `database` | `str` | Path to the Log4OM SQLite file. |
| `cutoff` | `str` | Required keyword argument. Offset-aware ISO timestamp and exclusive report cutoff. |
| `start`, `end` | `str \| None` | Optional offset-aware ISO timestamps. Start is inclusive. End is exclusive and capped at cutoff. |
| `bands`, `modes` | `list[str] \| None` | Optional lists using the report engine's band and mode filters. |
| `reference` | `str \| None` | Optional path to the verified DXCC reference CSV. Pass the project reference explicitly to match CLI runs that use it by default. |

Omit optional parameters to use the engine defaults. Invalid arguments raise `ValueError`. A missing input file raises `FileNotFoundError`.

Each tool returns a dictionary with `section_id`, `data`, `metadata`, and `unavailable`. Metadata includes the source and snapshot checksum, calculation version, cutoff, filters, and reference provenance. `unavailable` is empty for an available section. When a reference-dependent section is unavailable, `data` is an empty list and `unavailable` contains the section ID and reason.

## Tools and results

| Function | Result in `data` |
|---|---|
| `get_station_overview` | Overview KPI dictionary, matching `kpis` in the full report (TABLE-004). |
| `get_confirmation_summary` | Two service rows with totals, confirmed, pending, rate, and unknown status (TABLE-007). |
| `get_qso_activity` | Rows for the required `breakdown` below. |
| `get_dxcc_analysis` | The report section for the required `breakdown` below. |
| `get_data_quality` | A dictionary containing the full report's quality `counts` and `details`. |

### QSO breakdowns

| `breakdown` | Result |
|---|---|
| `annual`, `monthly` | QSO activity and service confirmations by year or month (TABLE-005 and TABLE-006). |
| `cumulative` | Running QSO counts by month (CUMULATIVE-QSOS). |
| `band`, `mode` | QSO and confirmation breakdown by band or mode (TABLE-008 and TABLE-010). |

### DXCC breakdowns

| `breakdown` | Result |
|---|---|
| `band`, `continent` | Worked and service confirmation counts by band or continent (TABLE-009 and TABLE-011). |
| `coverage` | Service confirmation coverage against active reference entities by continent (TABLE-012). |
| `pending_lotw`, `pending_qrz`, `pending_matrix` | Pending entities for one service or status side by side (TABLE-001 through TABLE-003). |
| `pending_band_entities` | Dictionary with separate `lotw` and `qrz` lists of pending band-entity pairs (TABLE-013). |
| `unworked` | Unworked active reference entities by band scope and continent (TABLE-015). |
| `cumulative_worked` | Running worked DXCC counts by QSO month (CUMULATIVE-DXCC). |
| `confirmed_by_continent_band` | Service-confirmed DXCC counts by continent and band (CONTINENT-BAND). |
| `cumulative_confirmed_by_continent` | Running confirmed counts by continent, band scope, and QSO month (CUMULATIVE-CONFIRMED-CONTINENT). |

## Examples

```python
from tools import get_confirmation_summary, get_dxcc_analysis

scope = {
    "database": "data/logbook.SQLite",
    "cutoff": "2026-12-06T00:00:00Z",
    "reference": "DXCC_ENTITIES.csv",
}
confirmation_rows = get_confirmation_summary(**scope)["data"]
coverage = get_dxcc_analysis(**scope, breakdown="coverage", bands=["40m"])
coverage_rows = coverage["data"]
```

Use the [calculation rules](ANALYTICS_RULES.md) when explaining results. Stored confirmations and coverage are database-derived measures.
