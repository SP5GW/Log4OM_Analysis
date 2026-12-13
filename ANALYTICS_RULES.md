# Analytics rules — implemented baseline 1.0

The authoritative metric specification is `REQUIREMENTS.md`. Engine version `1.5.2`.

The report and the analytical tools share these calculation rules through `log4om_analysis/analytics.py`. See `ARCHITECTURE.md` and `TOOLS.md` for invocation details.

- Source: a consistent SQLite snapshot created through SQLite backup from a read-only connection; all source reads are SELECT-only. The backup hash is recorded.
- QSO counts: each Log row exactly once. Cutoff and date range are UTC, inclusive start/exclusive end. Missing or invalid dates reconcile in the all-time cohort but not date-filtered cohorts.
- Confirmation: independent LOTW and QRZCOM service CT values, with `R='Yes'` for positive confirmation; duplicate objects do not multiply counts. Missing/invalid confirmation JSON is unknown quality and contributes no positive status. Percentages use all QSOs as denominator.
- Worked entity: distinct `dxcc > 0`. Band pairs: distinct normalized band and positive code; ten named Challenge bands only for Challenge proxy.
- Continental classification without a verified reference: stored `cont` is provisional; a conflicting entity may occur in multiple continental rows. Do not sum continental totals to assert global distinct totals.
- Pending: worked minus confirmed service-specific entity/pair sets. One distinct entry per entity or pair. A pending result means no recorded positive status, not proof confirmation will never arrive.
- These numbers are database-derived proxies; do not claim official awards or confirm QRZ == LoTW.
- Unsupported coverage and history metrics are labeled unavailable; no estimated denominators or arrival dates.
- GRAPH-010 uses the first dated QSO per worked entity and independently the first dated QSO with current recorded LoTW or QRZ confirmation for each service. Accumulate by UTC QSO month within the selected cohort.
- GRAPH-017 divides distinct active entities with recorded LoTW confirmation on each band by the active reference total for that continent. Unknown and zero-denominator cells are unavailable.
- GRAPH-018 accumulates distinct DXCC codes by the earliest dated QSO with a current positive status for each service within the chosen band or across all bands. It uses UTC QSO months and the same continent assignments as the continental entity table.
- GRAPH-010 and GRAPH-018 interpolate only between observed monthly counts. GRAPH-010 marks the first LoTW month at or above each Mixed DXCC threshold as a logbook benchmark.
- TABLE-015 subtracts the distinct DXCC codes worked in each band scope from the active entity reference. Use the reference continent and entity name for the remaining codes. Confirmation status does not affect the worked set.
- TABLE-006 and GRAPH-002 show the last 12 complete UTC calendar months up to the effective exclusive end of the analysis, capped at the report cutoff. Each month counts only QSOs in the selected cohort.
- Chart colors are defined in `log4om_analysis/dashboard.py`.
