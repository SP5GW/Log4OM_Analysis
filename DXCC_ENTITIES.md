# DXCC entity reference

`DXCC_ENTITIES.csv` is the machine-readable reference list used by the Log4OM analytics engine to classify DXCC entities and calculate continental coverage.

## Source and version

- Source: [ARRL DXCC Entities List](https://www.arrl.org/files/file/DXCC/Current_Deleted.txt).
- Source editions: January 2026 (current entities), February 2022 (deleted entities).
- Compiled: 2026-12-06.

## Data format

| Column | Meaning |
|---|---|
| `dxcc` | Unique numeric DXCC entity identifier. |
| `entity_name` | Entity name. |
| `continent` | Canonical continent code: EU, AF, AS, NA, SA, OC or AN. |
| `active` | `true` for current entities; `false` for deleted entities. |

The CSV contains one source comment before the header. The analytics CSV reader skips comment lines beginning with `#`.

## Reference totals

| Continent | Code | Current entities |
|---|---|---:|
| Europe | EU | 68 |
| Africa | AF | 76 |
| Asia | AS | 55 |
| North America | NA | 50 |
| South America | SA | 30 |
| Oceania | OC | 59 |
| Antarctica | AN | 2 |
| **Total** | | **340** |

The file contains 402 unique entity codes: 340 current and 62 deleted.

## Classification and limitations

- Turkey (390) and Maldives (159) are assigned to Asia as canonical classifications to avoid double counting multicontinental entities. These are project-specific decisions.
- Deleted entities are retained for historical analysis but excluded from current coverage denominators.
- LoTW and QRZ coverage are calculated independently against the active reference entities. QRZ-specific eligibility and continent assignments have not been independently verified; results may differ from QRZ.com. Stored confirmation status does not establish official ARRL award credit.
- Consult ARRL's terms before redistributing its reference data beyond personal use.

## Usage

```powershell
python generate_report.py --database data/logbook.SQLite --reference DXCC_ENTITIES.csv --cutoff 2026-12-06T00:00:00Z
```

The CSV is the single source of truth for entity records. This Markdown file documents the reference and should be updated whenever the CSV is revised.
