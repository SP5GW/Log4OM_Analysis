---
name: dxcc-gap-report
description: Produce a Log4OM operating and confirmation follow-up report for DXCC gaps by band and continent. Use when asked for a DXCC gap report, entities to work, or priorities for closing DXCC gaps.
---

# DXCC gap report

Use the project-root `tools.py` functions documented in [TOOLS.md](../../../TOOLS.md). Present the report in chat by default. If an export is requested, create a separate artifact and keep the standard performance report intact.

## Set the scope

- Use the requested Log4OM database. If the project has one logbook in `data`, use it by default. If several could match, ask which to use.
- Use an explicit UTC cutoff. Prefer the user-specified cutoff or reuse the cutoff from the saved report for the same database. Ask for a cutoff if neither is available. Default to the full log through that cutoff and all continents. Honor any requested date, band, continent, or service.
- For the default report, include an All bands overview followed by the ten Challenge bands in the order defined in [REQUIREMENTS.md](../../../REQUIREMENTS.md). All bands covers the full selected log cohort. If the user names specific bands, show those bands. Use the root `DXCC_ENTITIES.csv` when available.

## Retrieve the gaps

Use the same database, cutoff, date filters, and reference for every call. Leave the engine band filter unset for the all-band overview and filter the returned per-band rows for the report display. When reporting only named bands, the engine band filter can restrict the cohort to those bands. Apply the requested continent to the returned rows. Compare the snapshot and reference checksums across calls before presenting them together.

| Section | Call `get_dxcc_analysis` with | Report rows |
|---|---|---|
| Unworked DXCC | `breakdown="unworked"` | Select `All bands` or the individual band rows. Show continent, DXCC code, and entity name. These are active reference entities with no QSO in that scope. |
| All-band pending confirmations | `breakdown="pending_lotw"` and/or `breakdown="pending_qrz"` | Show worked entities with no recorded positive status for the applicable service. Include entity, DXCC code, continent, callsigns, QSO count, and latest QSO UTC date. |
| Band-specific pending confirmations | `breakdown="pending_band_entities"` | Use each service's list for the selected bands, with the same contact fields. An entity may have recorded confirmation on another band. |

Use `get_data_quality` for relevant limitations. Report the scope, calculation version, snapshot checksum, and reference provenance. If the reference is unavailable, show the confirmation backlog with provisional continent assignments and report the unworked list as unavailable. If inputs changed between calls, rerun against a consistent source before presenting a combined result.

## Present the follow-up plan

- Start with a short summary of the gaps in the requested scope. Keep unworked targets, LoTW follow-up, and QRZ follow-up separate.
- Group unworked targets by band and continent. Within each confirmation list, put the latest dated contacts first and undated contacts last.
- For a date-filtered request, label gaps as **within the selected date range**. For confirmation follow-up, describe the status as current recorded logbook status. See [ANALYTICS_RULES.md](../../../ANALYTICS_RULES.md) for interpretation.
- Recommend bands and regions to prioritize using the returned gaps. Base operating-time or contact-difficulty advice on separate evidence when available. Keep delivery to the report and its suggested actions.
