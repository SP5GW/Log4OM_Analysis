# LOG4OM_SCHEMA — physical database

No DDL should be run on the original database i.e. data analysis application should primarily use DQL (SELECT statements). It should not execute DDL or data-modification commands against the original Log4OM database.

## Objects and relationships

| Table | Columns | Foreign keys |
|---|---:|---:|
| Informations | 3 | 0 |
| Log | 97 | 0 |

No declared foreign keys, views or triggers. Four indexes; two automatically created. `Log` has a composite primary key and a unique `qsoid`. No database-enforced relationship to `Informations`.

## How to read the column inventory

| Inventory column | Meaning |
|---|---|
| Column | Exact SQLite field name. |
| Declared type | SQL type declared in the table definition. SQLite uses type affinity; declared lengths and decimal precision do not by themselves enforce storage limits. |
| NOT NULL | `1` means an explicit NOT NULL constraint; `0` means no explicit NOT NULL constraint is reported by PRAGMA table_info. Other constraints may still apply. |
| Default expression | Declared SQL expression used when an INSERT omits the column. A default is not applied merely because a query reads an existing NULL value. See the legend below. |
| PK position | One-based ordinal within the primary key; `—` means not part of the primary key (SQLite PRAGMA reports `0`). This is key order, not the column's position in the table. |

### Default expressions used in this database

| Default expression | Meaning when the column is omitted from an INSERT |
|---|---|
| `—` | No explicit DEFAULT clause. SQLite supplies NULL; if a NOT NULL constraint prohibits it, the insertion normally fails. |
| `''` | Empty text string (zero characters), distinct from SQL NULL. |
| `0` | Numeric zero. |
| `1` | Numeric one. |

The inventory displays literal defaults without the surrounding parentheses used in the original DDL. For example, `DEFAULT (0)` is shown as `0`.

**Analytical interpretation:** These defaults describe insertion behavior only. Neither zero nor an empty string is proven to mean missing, false, unknown, or a valid measurement solely by its default expression. Similarly, a default of `1` does not establish a Boolean encoding. Do not automatically replace NULLs, exclude zeros, or interpret numeric flags without documented field semantics. See `LOG4OM_SEMANTICS.md`.

### Primary key positions in Log

| PK position | Column |
|---:|---|
| 1 | `band` |
| 2 | `callsign` |
| 3 | `mode` |
| 4 | `qsodate` |

The four columns form one composite primary key. The combination must be unique, not each component individually. All four columns are explicitly NOT NULL. `qsoid` is separately constrained to be unique and NOT NULL; it is not part of the primary key.

## Column inventory

### Informations

| Column | Declared type | NOT NULL | Default expression | PK position |
|---|---|---|---|---:|
| `ProgramName` | VARCHAR (50) | 1 | — | — |
| `ProgramVersion` | VARCHAR (50) | 0 | — | — |
| `DBVersion` | INT (20) | 1 | `1` | — |

### Log

| Column | Declared type | NOT NULL | Default expression | PK position |
|---|---|---|---|---:|
| `qsoid` | VARCHAR (17) | 1 | — | — |
| `callsign` | VARCHAR (50) | 1 | — | 2 |
| `band` | VARCHAR (10) | 1 | — | 1 |
| `mode` | VARCHAR (30) | 1 | — | 3 |
| `qsodate` | DATETIME | 1 | — | 4 |
| `address` | NVARCHAR (500) | 0 | `''` | — |
| `arrlsect` | VARCHAR (50) | 0 | `''` | — |
| `age` | DECIMAL (18, 3) | 0 | — | — |
| `aindex` | DECIMAL (18, 3) | 0 | — | — |
| `antaz` | DECIMAL (18, 3) | 0 | — | — |
| `antel` | DECIMAL (18, 3) | 0 | — | — |
| `antpath` | VARCHAR (50) | 0 | `''` | — |
| `antenna` | VARCHAR (100) | 0 | — | — |
| `arrlcheck` | VARCHAR (50) | 0 | `''` | — |
| `bandrx` | VARCHAR (10) | 0 | `''` | — |
| `callsignurl` | VARCHAR (300) | 0 | `''` | — |
| `class` | VARCHAR (50) | 0 | `''` | — |
| `cnty` | VARCHAR (200) | 0 | `''` | — |
| `comment` | VARCHAR (500) | 0 | `''` | — |
| `cont` | VARCHAR (2) | 0 | `''` | — |
| `contactassociations` | VARCHAR (500) | 0 | — | — |
| `contactedop` | VARCHAR (50) | 0 | `''` | — |
| `contactreferences` | VARCHAR (3000) | 0 | — | — |
| `contestid` | VARCHAR (50) | 0 | `''` | — |
| `country` | VARCHAR (100) | 0 | `''` | — |
| `cqzone` | INTEGER | 0 | — | — |
| `distance` | DECIMAL (18, 3) | 0 | — | — |
| `dxcc` | INTEGER | 1 | `0` | — |
| `eqcall` | VARCHAR (50) | 0 | — | — |
| `email` | VARCHAR (100) | 0 | `''` | — |
| `forceinit` | INTEGER | 0 | — | — |
| `freq` | DECIMAL (18, 3) | 1 | `0` | — |
| `freqrx` | DECIMAL (18, 3) | 1 | `0` | — |
| `gridsquare` | VARCHAR (10) | 0 | `''` | — |
| `ituzone` | INTEGER | 0 | — | — |
| `kindex` | DECIMAL (18, 3) | 0 | — | — |
| `lat` | DECIMAL (18, 10) | 0 | — | — |
| `lon` | DECIMAL (18, 10) | 0 | — | — |
| `maxbursts` | DECIMAL (18, 3) | 0 | — | — |
| `msshower` | VARCHAR (50) | 0 | `''` | — |
| `myassociations` | VARCHAR (500) | 0 | — | — |
| `mydxcc` | INTEGER | 0 | — | — |
| `mylat` | DECIMAL (18, 10) | 0 | — | — |
| `mylon` | DECIMAL (18, 10) | 0 | — | — |
| `mycity` | VARCHAR (100) | 0 | `''` | — |
| `mycnty` | VARCHAR (200) | 0 | `''` | — |
| `mycountry` | VARCHAR (100) | 0 | `''` | — |
| `mycqzone` | INTEGER | 0 | — | — |
| `mygridsquare` | VARCHAR (10) | 0 | `''` | — |
| `myituzone` | INTEGER | 0 | — | — |
| `myname` | VARCHAR (300) | 0 | `''` | — |
| `mypostalcode` | VARCHAR (50) | 0 | `''` | — |
| `myreferences` | VARCHAR (3000) | 0 | — | — |
| `myrig` | VARCHAR (300) | 0 | `''` | — |
| `mysig` | VARCHAR (300) | 0 | `''` | — |
| `mysiginfo` | VARCHAR (300) | 0 | `''` | — |
| `mystate` | VARCHAR (200) | 0 | `''` | — |
| `mystreet` | VARCHAR (200) | 0 | `''` | — |
| `name` | VARCHAR (300) | 0 | `''` | — |
| `notes` | VARCHAR (2000) | 0 | `''` | — |
| `nrbursts` | DECIMAL (18, 3) | 0 | — | — |
| `nrpings` | DECIMAL (18, 3) | 0 | — | — |
| `operator` | VARCHAR (50) | 0 | `''` | — |
| `ownercallsign` | VARCHAR (50) | 0 | `''` | — |
| `pfx` | VARCHAR (50) | 0 | `''` | — |
| `precedence` | VARCHAR (50) | 0 | `''` | — |
| `programid` | VARCHAR (50) | 0 | `''` | — |
| `programversion` | VARCHAR (50) | 0 | `''` | — |
| `propmode` | VARCHAR (50) | 0 | `''` | — |
| `qslmsg` | VARCHAR (300) | 0 | `''` | — |
| `qslvia` | VARCHAR (300) | 0 | `''` | — |
| `qsocomplete` | VARCHAR (50) | 0 | `''` | — |
| `qsoconfirmations` | VARCHAR (3000) | 0 | — | — |
| `qsoenddate` | DATETIME | 0 | `''` | — |
| `qsorandom` | INTEGER | 1 | `1` | — |
| `qth` | VARCHAR (300) | 0 | `''` | — |
| `rstrcvd` | VARCHAR (10) | 0 | `''` | — |
| `rstsent` | VARCHAR (10) | 0 | `''` | — |
| `rxpwr` | DECIMAL (18, 3) | 0 | — | — |
| `satelliteqso` | INTEGER | 0 | — | — |
| `satmode` | VARCHAR (50) | 0 | `''` | — |
| `satname` | VARCHAR (300) | 0 | `''` | — |
| `sfi` | DECIMAL (18, 3) | 0 | — | — |
| `sig` | VARCHAR (300) | 0 | `''` | — |
| `siginfo` | VARCHAR (300) | 0 | `''` | — |
| `stationcallsign` | VARCHAR (50) | 1 | — | — |
| `srx` | DECIMAL (18, 3) | 0 | — | — |
| `srxstring` | VARCHAR (50) | 0 | `''` | — |
| `state` | VARCHAR (200) | 0 | `''` | — |
| `stx` | DECIMAL (18, 3) | 0 | — | — |
| `stxstring` | VARCHAR (50) | 0 | `''` | — |
| `swl` | INTEGER | 0 | `0` | — |
| `txpwr` | DECIMAL (18, 3) | 0 | — | — |
| `MUFDay` | DECIMAL (18, 3) | 0 | `0` | — |
| `Reliability` | DECIMAL (18, 3) | 0 | `0` | — |
| `Sunspots` | INTEGER | 0 | `0` | — |
| `SignalToNoiseRatio` | DECIMAL (18, 3) | 0 | `0` | — |

## Original DDL

```sql
CREATE TABLE Informations (ProgramName VARCHAR (50) NOT NULL, ProgramVersion VARCHAR (50), DBVersion INT (20) NOT NULL DEFAULT (1));
CREATE TABLE Log (qsoid VARCHAR (17) NOT NULL UNIQUE, callsign VARCHAR (50) NOT NULL COLLATE NOCASE, band VARCHAR (10) NOT NULL COLLATE NOCASE, mode VARCHAR (30) NOT NULL COLLATE NOCASE, qsodate DATETIME NOT NULL, address NVARCHAR (500) DEFAULT ('') COLLATE NOCASE, arrlsect VARCHAR (50) DEFAULT ('') COLLATE NOCASE, age DECIMAL (18, 3), aindex DECIMAL (18, 3), antaz DECIMAL (18, 3), antel DECIMAL (18, 3), antpath VARCHAR (50) DEFAULT ('') COLLATE NOCASE, antenna VARCHAR (100) COLLATE NOCASE, arrlcheck VARCHAR (50) DEFAULT ('') COLLATE NOCASE, bandrx VARCHAR (10) DEFAULT ('') COLLATE NOCASE, callsignurl VARCHAR (300) DEFAULT ('') COLLATE NOCASE, class VARCHAR (50) DEFAULT ('') COLLATE NOCASE, cnty VARCHAR (200) DEFAULT ('') COLLATE NOCASE, comment VARCHAR (500) DEFAULT ('') COLLATE NOCASE, cont VARCHAR (2) DEFAULT ('') COLLATE NOCASE, contactassociations VARCHAR (500) COLLATE NOCASE, contactedop VARCHAR (50) DEFAULT ('') COLLATE NOCASE, contactreferences VARCHAR (3000) COLLATE NOCASE, contestid VARCHAR (50) DEFAULT ('') COLLATE NOCASE, country VARCHAR (100) DEFAULT ('') COLLATE NOCASE, cqzone INTEGER, distance DECIMAL (18, 3), dxcc INTEGER NOT NULL DEFAULT (0), eqcall VARCHAR (50) COLLATE NOCASE, email VARCHAR (100) DEFAULT ('') COLLATE NOCASE, forceinit INTEGER, freq DECIMAL (18, 3) DEFAULT (0) NOT NULL, freqrx DECIMAL (18, 3) DEFAULT (0) NOT NULL, gridsquare VARCHAR (10) DEFAULT ('') COLLATE NOCASE, ituzone INTEGER, kindex DECIMAL (18, 3), lat DECIMAL (18, 10), lon DECIMAL (18, 10), maxbursts DECIMAL (18, 3), msshower VARCHAR (50) DEFAULT ('') COLLATE NOCASE, myassociations VARCHAR (500) COLLATE NOCASE, mydxcc INTEGER, mylat DECIMAL (18, 10), mylon DECIMAL (18, 10), mycity VARCHAR (100) DEFAULT ('') COLLATE NOCASE, mycnty VARCHAR (200) DEFAULT ('') COLLATE NOCASE, mycountry VARCHAR (100) DEFAULT ('') COLLATE NOCASE, mycqzone INTEGER, mygridsquare VARCHAR (10) DEFAULT ('') COLLATE NOCASE, myituzone INTEGER, myname VARCHAR (300) DEFAULT ('') COLLATE NOCASE, mypostalcode VARCHAR (50) DEFAULT ('') COLLATE NOCASE, myreferences VARCHAR (3000) COLLATE NOCASE, myrig VARCHAR (300) DEFAULT ('') COLLATE NOCASE, mysig VARCHAR (300) DEFAULT ('') COLLATE NOCASE, mysiginfo VARCHAR (300) DEFAULT ('') COLLATE NOCASE, mystate VARCHAR (200) DEFAULT ('') COLLATE NOCASE, mystreet VARCHAR (200) DEFAULT ('') COLLATE NOCASE, name VARCHAR (300) DEFAULT ('') COLLATE NOCASE, notes VARCHAR (2000) DEFAULT ('') COLLATE NOCASE, nrbursts DECIMAL (18, 3), nrpings DECIMAL (18, 3), operator VARCHAR (50) DEFAULT ('') COLLATE NOCASE, ownercallsign VARCHAR (50) DEFAULT ('') COLLATE NOCASE, pfx VARCHAR (50) DEFAULT ('') COLLATE NOCASE, precedence VARCHAR (50) DEFAULT ('') COLLATE NOCASE, programid VARCHAR (50) DEFAULT ('') COLLATE NOCASE, programversion VARCHAR (50) DEFAULT ('') COLLATE NOCASE, propmode VARCHAR (50) DEFAULT ('') COLLATE NOCASE, qslmsg VARCHAR (300) DEFAULT ('') COLLATE NOCASE, qslvia VARCHAR (300) DEFAULT ('') COLLATE NOCASE, qsocomplete VARCHAR (50) DEFAULT ('') COLLATE NOCASE, qsoconfirmations VARCHAR (3000) COLLATE NOCASE, qsoenddate DATETIME DEFAULT (''), qsorandom INTEGER DEFAULT (1) NOT NULL, qth VARCHAR (300) DEFAULT ('') COLLATE NOCASE, rstrcvd VARCHAR (10) DEFAULT (''), rstsent VARCHAR (10) DEFAULT (''), rxpwr DECIMAL (18, 3), satelliteqso INTEGER, satmode VARCHAR (50) DEFAULT ('') COLLATE NOCASE, satname VARCHAR (300) DEFAULT ('') COLLATE NOCASE, sfi DECIMAL (18, 3), sig VARCHAR (300) DEFAULT ('') COLLATE NOCASE, siginfo VARCHAR (300) DEFAULT ('') COLLATE NOCASE, stationcallsign VARCHAR (50) NOT NULL COLLATE NOCASE, srx DECIMAL (18, 3), srxstring VARCHAR (50) DEFAULT ('') COLLATE NOCASE, state VARCHAR (200) DEFAULT ('') COLLATE NOCASE, stx DECIMAL (18, 3), stxstring VARCHAR (50) DEFAULT ('') COLLATE NOCASE, swl INTEGER DEFAULT (0), txpwr DECIMAL (18, 3), MUFDay DECIMAL (18, 3) DEFAULT (0), Reliability DECIMAL (18, 3) DEFAULT (0), Sunspots INTEGER DEFAULT (0), SignalToNoiseRatio DECIMAL (18, 3) DEFAULT (0), PRIMARY KEY (band, callsign, mode, qsodate));
CREATE UNIQUE INDEX IDX_LOG_KEYS ON Log (QsoDate ASC, Callsign ASC, Band ASC, Mode ASC);
CREATE UNIQUE INDEX IDX_LOG_QSOID ON Log (QsoId);
```

## Index details

- `IDX_LOG_KEYS`: unique=1, origin=c, columns=qsodate, callsign, band, mode
- `IDX_LOG_QSOID`: unique=1, origin=c, columns=qsoid
- `sqlite_autoindex_Log_2`: unique=1, origin=pk, columns=band, callsign, mode, qsodate
- `sqlite_autoindex_Log_1`: unique=1, origin=u, columns=qsoid

## QSL confirmation storage (`Log.qsoconfirmations`)

### Physical and logical structure

The `qsoconfirmations` column is declared `VARCHAR (3000) COLLATE NOCASE`, nullable, with no explicit default. It contains JSON text, not a separate relational table. Each JSON array belongs to the QSO identified by the enclosing row's `qsoid`. Each array element is an object associated with a service code (`CT`). SQLite does not enforce the internal JSON schema or service-code uniqueness through the table DDL.

The inspected database contained arrays with one object per observed service code. The number of objects, completeness of service coverage and JSON validity must be checked against the current database; these properties are not enforced by the DDL.

### Example object

The following illustrative object uses observed keys and value formats, with synthetic dates. It is one element of an array, not the entire column value. It does not describe an actual QSO.

```json
{
  "CT": "QRZCOM",
  "S": "Yes",
  "R": "Yes",
  "SV": "Electronic",
  "RV": "Electronic",
  "SD": "2000-01-01T00:00:00Z",
  "RD": "2000-01-02T00:00:00Z"
}
```

### JSON keys and observed values

| Key | JSON type | Observed values / format | Semantic status |
|---|---|---|---|
| `CT` | string | `EQSL`, `LOTW`, `QSL`, `QRZCOM`, `HAMQTH`, `HRDLOG`, `CLUBLOG` | Service-code interpretation; vendor mapping not independently verified |
| `S` | string | `No`, `Yes`, `Requested` | Exact meaning unresolved |
| `R` | string | `No`, `Yes` | Exact meaning unresolved |
| `SV` | string | `Electronic`, `Bureau` | Exact meaning unresolved |
| `RV` | string | `Electronic`, `Bureau` | Exact meaning unresolved |
| `SD` | string | Date/time strings; multiple formats observed | Exact meaning and encoding unresolved |
| `RD` | string | Date/time strings; multiple formats observed | Exact meaning and encoding unresolved |

`SD` and `RD` are optional in the observed JSON. Do not treat their absence as an empty string, a zero date, or a particular confirmation status. The other five keys have been observed in confirmation objects, but the database DDL does not require any of these keys. Validate their presence at runtime.

### Observed service codes

`EQSL`, `LOTW`, `QSL`, `QRZCOM`, `HAMQTH`, `HRDLOG`, `CLUBLOG`.

These are observed identifiers, not a vendor-verified exhaustive enumeration. Multiple service objects can belong to the same QSO. Do not sum service counts to obtain a distinct QSO count. Raw status counts must be calculated from the current database and are not independently verified confirmation or award-credit totals.

### Read-only SQL examples

Expand the array into individual service objects, preserving the QSO identifier. Invalid or non-array JSON is treated as an empty array in this example; production analytics should report such records separately.

```sql
SELECT l.qsoid, l.callsign, l.band, l.mode, l.qsodate,
       json_extract(j.value, '$.CT') AS service_code,
       json_extract(j.value, '$.S') AS raw_s,
       json_extract(j.value, '$.R') AS raw_r,
       json_extract(j.value, '$.SV') AS raw_sv,
       json_extract(j.value, '$.RV') AS raw_rv,
       json_extract(j.value, '$.SD') AS raw_sd,
       json_extract(j.value, '$.RD') AS raw_rd
FROM Log AS l
CROSS JOIN json_each(CASE WHEN json_valid(l.qsoconfirmations)
    THEN CASE WHEN json_type(l.qsoconfirmations) = 'array'
         THEN l.qsoconfirmations ELSE '[]' END
    ELSE '[]' END) AS j
WHERE j.type = 'object';
```

Count distinct QSOs with a particular raw status and service in the current database. Invalid or non-array JSON is treated as an empty array; report such records separately:

```sql
SELECT COUNT(*) AS qso_count
FROM Log AS l
WHERE EXISTS (
    SELECT 1 FROM json_each(CASE WHEN json_valid(l.qsoconfirmations)
        THEN CASE WHEN json_type(l.qsoconfirmations) = 'array'
             THEN l.qsoconfirmations ELSE '[]' END
        ELSE '[]' END) AS j
    WHERE CASE WHEN j.type = 'object' THEN
        json_extract(j.value, '$.CT') = 'LOTW'
        AND json_extract(j.value, '$.R') = 'Yes'
        ELSE 0 END
);
```

The result depends on the current database. `EXISTS` avoids counting a QSO more than once. Do not label this an official LoTW confirmation count or DXCC award-credit count until the status semantics are validated.

### Evidence boundary

The structure, keys, types and enumerated values above are observations from the inspected SQLite database, not fixed properties of all Log4OM databases. Example dates are synthetic. Record counts and data-quality statistics must be calculated at runtime. The previously consulted Log4OM documentation and ADIF specification do not establish the internal JSON key meanings. In particular, do not assume that `S`/`R` mean sent/received, `SV`/`RV` mean sending/receiving method, or `SD`/`RD` mean sending/receiving date without additional evidence. See `LOG4OM_SEMANTICS.md` and `ANALYTICS_RULES.md`. No vendor guarantees about future JSON layouts are implied.

## Observed embedded data (structure only)

JSON validation is an observation, not documentation of the meaning of keys.
- `qsoconfirmations`: observed object keys: CT, R, RD, RV, S, SD, SV.
- `contactreferences`: observed object keys: AC, G, GRA, R, S, SG, SUB.
- `myreferences`, `contactassociations`, `myassociations`: internal JSON structures not established; inspect current values before interpreting them.

Do not assume fixed counts, NULL rates, JSON validity or key occurrence frequencies. Determine these dynamically from the database being analyzed.

See LOG4OM_SEMANTICS.md for source boundaries and ANALYTICS_RULES.md for supported operations.
