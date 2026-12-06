# Architecture refactor verification

The [baseline manifest](baseline_manifest.json) records the CLI parameters, effective filters, snapshot SHA-256, source-file SHA-256, reference version and checksum, and artifact hashes. Both reports used engine calculation version `1.5.0`, Python 3.12, Matplotlib 3.10.1, and NumPy 2.2.3.

| Check | Result |
|---|---|
| Regression tests before refactoring | 11 passed |
| Regression and tool tests after refactoring | 15 passed |
| [Baseline report](baseline/performance_report.html) and [refactored report](refactored/performance_report.html) | All 153 files byte-identical (one JSON, one HTML, 20 CSVs, 131 PNGs including selector variants) |
| Original SQLite file | SHA-256 unchanged |
| CLI | Full report reproduced with the same options. Interactive mode passed a single-day filter and an on-demand GRAPH-018 request. |
| Analytical tools | All tool sections matched the full report on test fixtures. Overview, monthly activity, and unworked DXCC also matched the production-log baseline. Tools imported with third-party package loading disabled. |

## Pre-existing findings

- TABLE-005 marks 2023 as a full year even though the baseline log begins on September 9, 2023. The current first-year flag depends on an explicit start filter.
- The HTML description of CONTINENT-BAND mentions worked counts. The existing table contains continent, band, and the two service-confirmed counts.

Both behaviors are preserved pending approval.
