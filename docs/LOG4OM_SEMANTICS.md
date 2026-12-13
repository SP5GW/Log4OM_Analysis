# LOG4OM_SEMANTICS — documented concepts and lookup index

## Evidence policy

Sources: ADIF 3.1.6 [A]; official Log4OM documentation [L1–L4]. See sources/SOURCES.md. ADIF defines interchange fields, not SQLite internals. The table below lists corresponding ADIF fields.

## Documented concepts

- [A, III.C.1.b] FREQ and FREQ_RX use MHz in ADIF; TX_PWR and RX_PWR use watts (RX_PWR describes the other station’s transmitter). DISTANCE uses km along the specified path.
- [A, III.C.1.b] DXCC identifies the contacted entity; zero denotes a station known to be outside an entity. COUNTRY is its name. MY_DXCC and MY_COUNTRY describe the logging station.
- [A, III.C.1.b] QSO_DATE and QSO_DATE_OFF identify start and end dates; TIME_ON and TIME_OFF are UTC.
- [A, III.C.1.b] STATION_CALLSIGN is the on-air logging callsign; OPERATOR identifies the logging operator.
- [A, III.C.1.b] MY_CNTY, MY_CQ_ZONE, MY_ITU_ZONE and MY_STATE concern the logging station, not the contacted station.
- [A, III.B.15–16] Incoming confirmation and outgoing submission are distinct. CREDIT_GRANTED and CREDIT_SUBMITTED distinguish awarded and requested credit.
- [L2] Log4OM supports configurable awards based on QSO fields, callsigns or references. [L3] It supports multiple confirmation services and propagation predictions.

These descriptions apply to documented concepts. SQLite-specific representations and evidence levels are provided below.

## Complete SQLite column lookup index

| SQLite column | ADIF field |
|---|---|
| `qsoid` | — |
| `callsign` | — |
| `band` | `BAND` |
| `mode` | `MODE` |
| `qsodate` | `QSO_DATE` |
| `address` | `ADDRESS` |
| `arrlsect` | `ARRL_SECT` |
| `age` | `AGE` |
| `aindex` | `A_INDEX` |
| `antaz` | `ANT_AZ` |
| `antel` | `ANT_EL` |
| `antpath` | `ANT_PATH` |
| `antenna` | — |
| `arrlcheck` | — |
| `bandrx` | `BAND_RX` |
| `callsignurl` | — |
| `class` | `CLASS` |
| `cnty` | `CNTY` |
| `comment` | `COMMENT` |
| `cont` | `CONT` |
| `contactassociations` | — |
| `contactedop` | `CONTACTED_OP` |
| `contactreferences` | — |
| `contestid` | `CONTEST_ID` |
| `country` | `COUNTRY` |
| `cqzone` | — |
| `distance` | `DISTANCE` |
| `dxcc` | `DXCC` |
| `eqcall` | `EQ_CALL` |
| `email` | `EMAIL` |
| `forceinit` | `FORCE_INIT` |
| `freq` | `FREQ` |
| `freqrx` | `FREQ_RX` |
| `gridsquare` | `GRIDSQUARE` |
| `ituzone` | — |
| `kindex` | `K_INDEX` |
| `lat` | `LAT` |
| `lon` | `LON` |
| `maxbursts` | `MAX_BURSTS` |
| `msshower` | `MS_SHOWER` |
| `myassociations` | — |
| `mydxcc` | `MY_DXCC` |
| `mylat` | `MY_LAT` |
| `mylon` | `MY_LON` |
| `mycity` | `MY_CITY` |
| `mycnty` | `MY_CNTY` |
| `mycountry` | `MY_COUNTRY` |
| `mycqzone` | `MY_CQ_ZONE` |
| `mygridsquare` | `MY_GRIDSQUARE` |
| `myituzone` | `MY_ITU_ZONE` |
| `myname` | `MY_NAME` |
| `mypostalcode` | `MY_POSTAL_CODE` |
| `myreferences` | — |
| `myrig` | `MY_RIG` |
| `mysig` | `MY_SIG` |
| `mysiginfo` | `MY_SIG_INFO` |
| `mystate` | `MY_STATE` |
| `mystreet` | `MY_STREET` |
| `name` | `NAME` |
| `notes` | `NOTES` |
| `nrbursts` | `NR_BURSTS` |
| `nrpings` | `NR_PINGS` |
| `operator` | `OPERATOR` |
| `ownercallsign` | `OWNER_CALLSIGN` |
| `pfx` | `PFX` |
| `precedence` | `PRECEDENCE` |
| `programid` | `PROGRAMID` |
| `programversion` | `PROGRAMVERSION` |
| `propmode` | `PROP_MODE` |
| `qslmsg` | `QSLMSG` |
| `qslvia` | `QSL_VIA` |
| `qsocomplete` | `QSO_COMPLETE` |
| `qsoconfirmations` | — |
| `qsoenddate` | — |
| `qsorandom` | `QSO_RANDOM` |
| `qth` | `QTH` |
| `rstrcvd` | `RST_RCVD` |
| `rstsent` | `RST_SENT` |
| `rxpwr` | `RX_PWR` |
| `satelliteqso` | — |
| `satmode` | `SAT_MODE` |
| `satname` | `SAT_NAME` |
| `sfi` | `SFI` |
| `sig` | `SIG` |
| `siginfo` | `SIG_INFO` |
| `stationcallsign` | `STATION_CALLSIGN` |
| `srx` | `SRX` |
| `srxstring` | `SRX_STRING` |
| `state` | `STATE` |
| `stx` | `STX` |
| `stxstring` | `STX_STRING` |
| `swl` | `SWL` |
| `txpwr` | `TX_PWR` |
| `MUFDay` | — |
| `Reliability` | — |
| `Sunspots` | — |
| `SignalToNoiseRatio` | — |

The `Informations` table stores application and database version metadata. Its physical structure is described in `LOG4OM_SCHEMA.md`. This table is not required for QSO analysis.

### Frequency and timestamps

| Field | Representation |
|---|---|
| `freq`, `freqrx` | kHz; divide by 1000.0 for MHz |
| `qsodate` | UTC start timestamp, `YYYY-MM-DD HH:MM:SSZ` |
| `qsoenddate` | UTC end timestamp, same format |

The `freq` field represents transmit frequency and `freqrx` represents receive frequency. Examples of the conversion (illustrative, not QSO records):

| SQLite frequency (kHz) | Frequency (MHz) |
|---:|---:|
| 1840 | 1.840 |
| 3573 | 3.573 |
| 7074 | 7.074 |
| 10136 | 10.136 |
| 14074 | 14.074 |
| 144450 | 144.450 |

```sql
SELECT freq / 1000.0 AS frequency_mhz
FROM Log;
```

Both QSO timestamp columns consistently used the stated format in the inspected database. The `Z` suffix indicates UTC. Confirmation timestamps must be parsed separately because their representation can differ.

Use timezone-aware parsing. Validate actual values before conversion. A zero frequency is not a usable RF frequency; whether it denotes missing data is not documented. Do not silently substitute transmit frequency for receive frequency.

### QSL confirmation JSON (`qsoconfirmations`)

Physical structure: see LOG4OM_SCHEMA.md. The following internal key mappings are strongly supported inferences, not explicitly documented JSON definitions. Log4OM documents separate sent/received statuses and dates [Q1, Q2]; ADIF [A] documents equivalent concepts.

| Key | Interpretation | Observed values / format |
|---|---|---|
| `CT` | Service identifier | `LOTW`, `QRZCOM`, `QSL`, `EQSL`, `CLUBLOG`, `HAMQTH`, `HRDLOG` |
| `S` | Sent status | `Yes`, `No`, `Requested` |
| `R` | Received status | `Yes`, `No` |
| `SV` | Sending method | `Electronic`, `Bureau` |
| `RV` | Receiving method | `Electronic`, `Bureau` |
| `SD` | Date sent | Optional timestamp; fractional seconds may occur |
| `RD` | Date received | Optional timestamp; fractional seconds may occur |

Confirmation timestamps may lack an explicit timezone. The confirmation status is determined by the `R` field, not by the presence of the `RD` timestamp.

### Award references (`contactreferences`)

Log4OM documents configurable award definitions [L2]. The internal JSON mappings below are inferred from the stored structures and comparisons with QSO columns; they are not vendor-defined JSON mappings.

Illustrative award-reference object (not a specific QSO):

```json
{
    "AC": "DXCC",
    "R": "269",
    "G": "EU",
    "SUB": [],
    "GRA": []
}
```

| Key | Interpretation | Observed representation |
|---|---|---|
| `AC` | Award identifier | String, e.g. DXCC, WAC, WPX |
| `R` | Award reference | String, e.g. DXCC entity code, continent, prefix |
| `G` | Reference grouping | Optional string |
| `SG` | Subgroup | Optional string |
| `S` | Reference status | Optional string, e.g. VALIDATED, CONFIRMED |
| `SUB` | Submitted award identifiers | Array |
| `GRA` | Granted award identifiers | Array of strings, e.g. DXCC-CHAL, DXCC-20, WAS, or empty array |

### Numeric flags and missing values

| Field | Observation | Remaining question |
|---|---|---|
| `qsorandom` | Integer 1 observed; default 1 | Likely true — random QSO. ADIF QSO_RANDOM is Boolean; verify SQLite true/false mapping |
| `swl` | Integer 0 observed; default 0 | Likely false — not an SWL report. ADIF SWL is Boolean; verify SQLite true/false mapping |
| `satelliteqso` | Integer 0 observed | Likely false — not a satellite QSO. Verify flag encoding |
| `forceinit` | Integer 0 observed | Meaning and encoding unresolved |

### Propagation parameters

Log4OM documents its VOACAP predictions using location, power, band, hour and space weather [P1].

| Field | Interpretation | Unit / limitation |
|---|---|---|
| `MUFDay` |  Maximum usable frequency | MHz; |
| `Reliability` | Reliability | Percentage; |
| `Sunspots` | Sunspot number | Integer |
| `SignalToNoiseRatio` | SNR | dB; |

## Additional sources used

- [F1] Log4OM forum, Change Freq Column Format: https://forum.log4om.com/viewtopic.php?t=6201 — indexed excerpt states that frequencies are stored in kHz; direct access requires login.
- [Q1] Log4OM 2.5 release notes: https://www.log4om.com/2020/04/21/log4om-2-2-5-0-0-released/ — confirmation sent and received dates.
- [Q2] Log4OM 2.20 release notes: https://www.log4om.com/2022/02/14/release-note-version-2-20-0-0/ — sent and received statuses.
- [P1] Log4OM VOACAP integration: https://www.log4om.com/voacap-integration/ — predicted propagation, circuit reliability, SNR.
- [A] ADIF 3.1.6: https://www.adif.org/316/ADIF_316.htm — standard field semantics.
- [L2] Log4OM Award centered: https://www.log4om.com/award-centered/ — award definitions and references.
