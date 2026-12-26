"""Deterministic Log4OM cohort preparation and analytical operations.

All metrics are computed from a consistent SQLite backup of a read-only source.
Statuses are operational conventions, not official award credits.
"""
from __future__ import annotations
import csv
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cache
from datetime import datetime, timezone, timedelta
from pathlib import Path

from .database import read_snapshot, stable_hash

VERSION = '1.6.0'
SERVICES = {'lotw': 'LOTW', 'qrz': 'QRZCOM'}
CHALLENGE = ['160m','80m','40m','30m','20m','17m','15m','12m','10m','6m']
BANDS = ['2190m','630m','560m','160m','80m','60m','40m','30m','20m','17m','15m','12m','10m','6m','4m','2m','1.25m','70cm','33cm','23cm','13cm','9cm','6cm','3cm','1.25cm','6mm','4mm','2.5mm','2mm','1mm']
CONTINENTS = ['EU','AF','AS','NA','SA','OC','AN','Unknown']
STAMP = '%Y-%m-%d %H:%M:%SZ'


def utc(value):
    if value is None or not str(value).strip(): return None
    try:
        val = str(value).strip()
        if val.endswith('Z'): val = val[:-1] + '+00:00'
        d = datetime.fromisoformat(val)
        if d.tzinfo is None: return None
        return d.astimezone(timezone.utc)
    except (ValueError,TypeError,OverflowError): return None


def iso(d): return d.strftime(STAMP) if d else None

def rate(n,d): return round(n * 100 / d, 1) if d else None

def bandkey(v):
    x = str(v or '').strip().lower()
    return x if x else 'Unknown'

def modekey(v): return str(v).strip() if v is not None and str(v).strip() else 'Unknown'

def contkey(v):
    c = str(v or '').strip().upper()
    return c if c in CONTINENTS else 'Unknown'

def band_sort(k): return (BANDS.index(k) if k in BANDS else len(BANDS),k)

def cont_sort(k): return (CONTINENTS.index(k) if k in CONTINENTS else len(CONTINENTS),k)

def month_inc(x): return (datetime(x.year+1,1,1,tzinfo=timezone.utc) if x.month==12 else datetime(x.year,x.month+1,1,tzinfo=timezone.utc))

def month_start(x): return datetime(x.year,x.month,1,tzinfo=timezone.utc)

def read_reference(path):
    if not path: return None,None
    p=Path(path); data={}
    with p.open(newline='',encoding='utf-8-sig') as f:
        reader=csv.DictReader(line for line in f if not line.lstrip().startswith('#'))
        required={'dxcc','entity_name','continent','active'}
        if not required.issubset(reader.fieldnames or []): raise ValueError('Reference CSV missing required columns')
        for row in reader:
            code=int(row['dxcc']); c=contkey(row['continent'])
            if code<=0 or code in data or c=='Unknown' or row['active'].strip().lower() not in ('true','false','1','0','yes','no'):
                raise ValueError('Reference must have unique positive codes, known continents and explicit active flags')
            data[code]={'name':row['entity_name'].strip(),'continent':c,'active':row['active'].strip().lower() in ('true','1','yes')}
    if not any(entity['active'] for entity in data.values()):
        raise ValueError('Reference CSV must contain at least one active entity')
    return data,stable_hash(p)


def parse_services(raw):
    flags={'lotw':False,'qrz':False}; absent={'lotw':True,'qrz':True}; invalid=False
    try:
        obj=json.loads(raw) if raw is not None else None
        if not isinstance(obj,list): raise ValueError('not array')
        for entry in obj:
            if not isinstance(entry,dict): invalid=True; continue
            for service,code in SERVICES.items():
                if entry.get('CT') == code:
                    absent[service]=False
                    if entry.get('R') == 'Yes': flags[service]=True
                    if entry.get('R') not in ('Yes','No'): invalid=True
    except (ValueError, TypeError): invalid=True
    return flags,absent,invalid


@dataclass
class Cohort:
    """Normalized rows and shared context for one analysis request."""

    rows: list[dict]
    cutoff: datetime
    start: datetime | None
    end: datetime
    reference: dict | None
    quality: Counter
    metadata: dict


def load_cohort(database, *, cutoff, start=None, end=None, bands=None, modes=None, reference=None,
                _use_latest=False) -> Cohort:
    """Validate the requested scope and prepare rows from one read-only snapshot."""
    cutoff_dt = utc(cutoff)
    if cutoff_dt is None and not _use_latest:
        raise ValueError('--cutoff must be an offset-aware datetime')
    start_dt = utc(start) if start else None
    end_dt = utc(end) if end else cutoff_dt
    if (start and start_dt is None) or (end and end_dt is None):
        raise ValueError('invalid date filter')
    if start_dt and end_dt and start_dt >= end_dt:
        raise ValueError('start must precede end')
    band_filter = {bandkey(value) for value in bands} if bands else None
    mode_filter = {str(value).strip().lower() for value in modes} if modes else None
    ref, refhash = read_reference(reference)

    filename, digest, records, raw_callsigns = read_snapshot(database)
    if _use_latest:
        newest_qso = max((stamp for row in records if (stamp := utc(row['qsodate'])) is not None),
                         default=None)
        if newest_qso is None:
            raise ValueError('No valid UTC QSO date is available. Supply an explicit --cutoff.')
        try:
            # Use a whole second strictly after the last QSO for the exclusive boundary.
            cutoff_dt = newest_qso.replace(microsecond=0) + timedelta(seconds=1)
        except OverflowError as error:
            raise ValueError('Newest QSO is outside the automatic cutoff range. Supply --cutoff.') from error
        if start_dt and end_dt is None and start_dt >= cutoff_dt:
            raise ValueError('start must precede end')
    end_dt = min(end_dt, cutoff_dt) if end_dt is not None else cutoff_dt
    station_callsigns = sorted({str(value).strip().upper() for value in raw_callsigns
                                if value is not None and str(value).strip()})
    selected = []
    quality = Counter()
    oldest = newest = None
    for item in records:
        row = dict(item)
        stamp = utc(row['qsodate'])
        if stamp is not None:
            oldest = min(oldest, stamp) if oldest is not None else stamp
            newest = max(newest, stamp) if newest is not None else stamp
        # Invalid dates included only in all-time cohorts (not filtered-by-date reports).
        if stamp is None:
            if start_dt or end:
                continue
        elif stamp >= end_dt or (start_dt and stamp < start_dt):
            continue
        band = bandkey(row['band'])
        mode = modekey(row['mode'])
        if band_filter and band not in band_filter:
            continue
        if mode_filter and mode.lower() not in mode_filter:
            continue
        flags, absent, invalid = parse_services(row['qsoconfirmations'])
        if invalid:
            quality['invalid_confirmation_json_or_object'] += 1
        for service in SERVICES:
            if absent[service]:
                quality[f'missing_{service}_service_entry'] += 1
        if stamp is None:
            quality['invalid_qso_timestamps'] += 1
        code = row['dxcc']
        if code is None or not isinstance(code, int) or code <= 0:
            quality['nonpositive_or_missing_dxcc'] += 1
            code = None
        if band == 'Unknown':
            quality['unknown_band'] += 1
        elif band not in BANDS:
            quality['unrecognized_band'] += 1
        if mode == 'Unknown':
            quality['unknown_mode'] += 1
        continent = contkey(row['cont'])
        if continent == 'Unknown':
            quality['unknown_continent_qsos'] += 1
        if 'NON-DXCC' in str(row['country'] or '').upper():
            quality['non_dxcc_country_label'] += 1
        row.update(date=stamp, band=band, mode=mode, dxcc=code, flags=flags,
                   absent=absent, continent=continent)
        selected.append(row)

    unworked_bands = sorted(band_filter or (set(BANDS) | {row['band'] for row in selected}), key=band_sort)
    metadata = {
        'analytics_version': VERSION,
        'source_database': filename,
        'station_callsigns': station_callsigns,
        'unworked_dxcc_bands': unworked_bands,
        'snapshot_sha256': digest,
        'cutoff_utc': iso(cutoff_dt),
        'qso_date_bounds': {'oldest': iso(oldest), 'newest': iso(newest)},
        'filters': {'start_utc': iso(start_dt), 'end_utc': iso(end_dt),
                    'bands': sorted(band_filter) if band_filter else None,
                    'modes': sorted(mode_filter) if mode_filter else None},
        'reference_sha256': refhash,
        'reference_filename': Path(reference).name if reference else None,
        'confirmation_semantics': 'Operational inference: service CT with R=Yes; not official award credit',
    }
    if _use_latest:
        metadata['cutoff_mode'] = 'automatic'
    return Cohort(selected, cutoff_dt, start_dt, end_dt, ref, quality, metadata)


def service_counts(rows):
    """Count QSOs and recorded confirmations for each service."""
    total = len(rows)
    counts = {service: sum(row['flags'][service] for row in rows) for service in SERVICES}
    return {'qsos': total,
            **{service + '_confirmed': count for service, count in counts.items()},
            **{service + '_rate': rate(count, total) for service, count in counts.items()}}


def qso_activity_breakdown(rows, field):
    """Summarize activity by normalized band or stored mode."""
    groups = defaultdict(list)
    for row in rows:
        groups[row[field]].append(row)
    keys = sorted(groups, key=band_sort if field == 'band' else None)
    result = [{field: value, **service_counts(groups[value])} for value in keys]
    if field == 'mode':
        result.sort(key=lambda row: (-row['qsos'], row['mode']))
    return result


def annual_activity(rows, start_dt, end_dt):
    """Return annual activity rows and their existing partial-period labels."""
    by_year = defaultdict(list)
    for row in rows:
        if row['date']:
            by_year[row['date'].year].append(row)
    year_table = []
    previous_count = None
    for year in range(min(by_year), max(by_year) + 1) if by_year else []:
        counts = service_counts(by_year[year])
        current_count = counts['qsos']
        growth = rate(current_count - previous_count, previous_count) if previous_count else None
        interval_start = datetime(year, 1, 1, tzinfo=timezone.utc)
        interval_end = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
        partial = (start_dt is not None and interval_start < start_dt < interval_end) or end_dt < interval_end
        year_table.append({'year': year, 'partial': partial,
                           'growth_vs_previous_full_year_pct': growth if not partial else None, **counts})
        previous_count = current_count
    return year_table


def group_by_qso_month(rows):
    groups = defaultdict(list)
    for row in rows:
        if row['date']:
            groups[row['date'].strftime('%Y-%m')].append(row)
    return groups


def monthly_activity(by_month, end_dt):
    """Return activity for the last 12 complete months up to the analysis end."""
    month_boundary = month_start(end_dt)
    month_keys = []
    for _ in range(12):
        month_boundary = month_start(month_boundary - timedelta(days=1))
        month_keys.append(month_boundary.strftime('%Y-%m'))
    return [{'month': month, **service_counts(by_month.get(month, []))} for month in reversed(month_keys)]


def cumulative_months(rows, end_dt):
    """Return the monthly timeline used by cumulative views."""
    first = min((row['date'] for row in rows if row['date']), default=None)
    months = []
    if first is not None:
        month = month_start(first)
        while month < end_dt:
            months.append(month.strftime('%Y-%m'))
            month = month_inc(month)
    return months


def cumulative_qso_activity(by_month, months):
    """Accumulate QSO counts on the shared monthly timeline."""
    running = 0
    result = []
    for month in months:
        running += len(by_month.get(month, []))
        result.append({'month': month, 'qsos': running})
    return result


def confirmation_summary(rows, counts):
    """Return independent service confirmations and unknown-status counts."""
    total = counts['qsos']
    result = []
    for service in SERVICES:
        confirmed_count = counts[service + '_confirmed']
        result.append({
            'service': service,
            'total_qsos': total,
            'confirmed': confirmed_count,
            'pending': total - confirmed_count,
            'rate': counts[service + '_rate'],
            'unknown_status': sum(row['absent'][service] or parse_services(row['qsoconfirmations'])[2]
                                  for row in rows),
        })
    return result


def group_dxcc(rows):
    """Group rows with a positive DXCC code by entity."""
    groups = defaultdict(list)
    for row in rows:
        if row['dxcc'] is not None:
            groups[row['dxcc']].append(row)
    return groups


def group_band_entities(rows):
    """Group rows with a positive code by normalized band and entity."""
    pairs = defaultdict(list)
    for row in rows:
        if row['dxcc'] is not None:
            pairs[row['band'], row['dxcc']].append(row)
    return pairs


def stored_entity_metadata(dx_groups):
    """Collect the stored names and continent assignments for each entity."""
    metadata = {}
    for code, rows in dx_groups.items():
        names = Counter(row['country'].strip() for row in rows if row['country'] and row['country'].strip())
        metadata[code] = {'names': names, 'continents': {row['continent'] for row in rows}}
    return metadata


def entity_meta(code, metadata, reference):
    names = metadata[code]['names']
    name = sorted(names, key=lambda label: (-names[label], label))[0] if names else f'DXCC {code}'
    continents = metadata[code]['continents']
    continent = next(iter(continents)) if len(continents) == 1 else 'Unknown'
    if reference and code in reference:
        name = reference[code]['name'] or name
        continent = reference[code]['continent']
    return name, continent


def confirmed(rows, service):
    return any(row['flags'][service] for row in rows)


def confirmed_dxcc(dx_groups):
    return {service: {code for code, rows in dx_groups.items() if confirmed(rows, service)}
            for service in SERVICES}


def station_overview(cohort, counts, dx_groups, pairs, confirmed_entities):
    """Calculate the existing overview KPIs from the shared cohort and groups."""
    selected, cutoff_dt, start_dt, end_dt = cohort.rows, cohort.cutoff, cohort.start, cohort.end
    total = counts['qsos']
    worked = set(dx_groups)
    challenge_pairs = {pair for pair in pairs if pair[0] in CHALLENGE}
    kpi = {'total_qsos': total, 'worked_dxcc': len(worked), 'worked_challenge_pairs': len(challenge_pairs)}
    kpi.update({f'{service}_confirmed_qsos': counts[f'{service}_confirmed'] for service in SERVICES})
    for service in SERVICES:
        confirmed_codes = confirmed_entities[service]
        confirmed_pairs = {pair for pair in challenge_pairs if confirmed(pairs[pair], service)}
        kpi[f'{service}_qso_rate'] = counts[f'{service}_rate']
        kpi[f'{service}_unconfirmed_qsos'] = total - kpi[f'{service}_confirmed_qsos']
        kpi[f'{service}_confirmed_dxcc'] = len(confirmed_codes)
        kpi[f'{service}_pending_dxcc'] = len(worked - confirmed_codes)
        kpi[f'{service}_dxcc_efficiency'] = rate(len(confirmed_codes), len(worked))
        kpi[f'{service}_confirmed_challenge_pairs'] = len(confirmed_pairs)
        kpi[f'{service}_pending_challenge_pairs'] = len(challenge_pairs - confirmed_pairs)

    year = cutoff_dt.year
    period_start = datetime(year, 1, 1, tzinfo=timezone.utc)
    elapsed = cutoff_dt - period_start
    current_start = max(period_start, start_dt) if start_dt else period_start
    kpi['ytd_qsos'] = sum(row['date'] is not None and current_start <= row['date'] < cutoff_dt
                          for row in selected)
    if end_dt == cutoff_dt and (not start_dt or start_dt <= period_start):
        previous_start = datetime(year - 1, 1, 1, tzinfo=timezone.utc)
        previous_end = previous_start + elapsed
        previous_count = sum(row['date'] is not None and previous_start <= row['date'] < previous_end
                             for row in selected)
        kpi['annual_comparable_growth_pct'] = rate(kpi['ytd_qsos'] - previous_count, previous_count)
        kpi['previous_comparable_qsos'] = previous_count
    else:
        kpi['annual_comparable_growth_pct'] = None
        kpi['previous_comparable_qsos'] = None
    return kpi


def entity_row(code, rows, meta, ref):
    name, continent = entity_meta(code, meta, ref)
    return {
        'dxcc': code, 'entity_name': name, 'continent': continent,
        'callsigns': sorted({str(row['callsign']).strip().upper() for row in rows}),
        'qso_count': len(rows),
        'latest_qso_utc': iso(max((row['date'] for row in rows if row['date']), default=None)),
    }


def pending_sort(row):
    return (cont_sort(row['continent']), row['entity_name'].casefold(), row['dxcc'])


def pending_entities(dx_groups, confirmed_entities, meta, ref, service):
    """List worked entities without a recorded confirmation for the service."""
    pending_codes = dx_groups.keys() - confirmed_entities[service]
    return sorted((entity_row(code, dx_groups[code], meta, ref) for code in pending_codes), key=pending_sort)


def pending_status_matrix(worked, confirmed_entities, meta, ref):
    """Compare recorded status for entities pending on either service."""
    rows = []
    for code in worked:
        if any(code not in confirmed_entities[service] for service in SERVICES):
            name, continent = entity_meta(code, meta, ref)
            statuses = {
                f'{service}_status': 'Confirmed' if code in confirmed_entities[service] else 'Pending'
                for service in SERVICES
            }
            rows.append({'dxcc': code, 'entity_name': name, 'continent': continent, **statuses})
    return sorted(rows, key=pending_sort)


def dxcc_by_band(pairs):
    """Summarize worked, confirmed and pending entity counts by band."""
    rows = []
    for band in sorted({pair[0] for pair in pairs}, key=band_sort):
        band_pairs = [pair for pair in pairs if pair[0] == band]
        worked = len(band_pairs)
        row = {'band': band, 'worked_dxcc': worked}
        for service in SERVICES:
            count = sum(confirmed(pairs[pair], service) for pair in band_pairs)
            row.update({f'{service}_confirmed': count, f'{service}_pending': worked - count,
                        f'{service}_rate': rate(count, worked)})
        rows.append(row)
    return rows


def challenge_summary(states):
    counts = Counter(states)
    total = sum(counts.values())
    return {'confirmed': counts['confirmed'], 'pending': counts['pending'],
            'unworked': counts['unworked'], 'percentage': rate(counts['confirmed'], total)}


def challenge_totals(entities, bands):
    return {
        'entities': len(entities),
        'cells': [challenge_summary(row['states'][band] for row in entities) for band in bands],
        'total': challenge_summary(state for row in entities for state in row['states'].values()),
    }


def challenge_gaps(pairs, ref, selected_bands):
    """Classify active pairs before attributing pending contacts to callsigns."""
    if not ref:
        return None
    bands = [band for band in CHALLENGE if band in selected_bands]
    active = [{'dxcc': code, 'entity_name': item['name'], 'continent': item['continent']}
              for code, item in ref.items() if item['active']]
    result = {'bands': bands}
    for service in SERVICES:
        entities = []
        regions = defaultdict(list)
        calls = defaultdict(dict)
        for entity in sorted(active, key=pending_sort):
            code = entity['dxcc']
            states = {}
            for band in bands:
                contacts = pairs.get((band, code), [])
                if not contacts:
                    states[band] = 'unworked'
                elif confirmed(contacts, service):
                    states[band] = 'confirmed'
                else:
                    states[band] = 'pending'
                    for contact in contacts:
                        call = str(contact['callsign'] or '').strip().upper()
                        if not call:
                            continue
                        entry = calls[call].setdefault(code, {**entity, 'bands': [], 'latest': None})
                        if band not in entry['bands']:
                            entry['bands'].append(band)
                        date = contact['date']
                        if date and (entry['latest'] is None or date > entry['latest']):
                            entry['latest'] = date
            row = {**entity, 'states': states, 'total': challenge_summary(states.values())}
            entities.append(row)
            regions[entity['continent']].append(row)

        outstanding = []
        for call, by_code in calls.items():
            count = sum(len(item['bands']) for item in by_code.values())
            if count >= 2:
                latest = max((item['latest'] for item in by_code.values() if item['latest']), default=None)
                outstanding.append({'callsign': call, 'count': count, 'latest_qso_utc': iso(latest),
                                    'entities': [{key: value for key, value in item.items() if key != 'latest'}
                                                 for item in by_code.values()]})
        result[service] = {
            'entities': entities,
            'continents': {region: challenge_totals(rows, bands) for region, rows in regions.items()},
            'overall': challenge_totals(entities, bands),
            'calls': sorted(outstanding, key=lambda row: (-row['count'], row['callsign'])),
        }
    return result



def pending_band_entities(pairs, meta, ref):
    """List outstanding band and entity pairs separately for each service."""
    outstanding = {}
    for service in SERVICES:
        rows = []
        for (band, code), contacts in pairs.items():
            if not confirmed(contacts, service):
                rows.append({'service': service, 'band': band, **entity_row(code, contacts, meta, ref)})
        outstanding[service] = sorted(rows, key=lambda row: (band_sort(row['band']), pending_sort(row)))
    return outstanding


def group_continental_entities(dx_groups, ref):
    """Assign each worked code using the reference or its stored continents."""
    continent_codes = defaultdict(set)
    for code, rows in dx_groups.items():
        if ref and code in ref:
            continents = [ref[code]['continent']]
        else:
            # Provisional classification can put one entity in multiple continental rows.
            continents = sorted({row['continent'] for row in rows}) or ['Unknown']
        for continent in continents:
            continent_codes[continent].add(code)
    return continent_codes


def dxcc_by_continent(continent_codes, confirmed_entities):
    """Summarize worked, confirmed and pending DXCC codes by continent."""
    rows = []
    for continent in CONTINENTS:
        codes = continent_codes[continent]
        worked = len(codes)
        row = {'continent': continent, 'worked_dxcc': worked}
        for service in SERVICES:
            count = len(codes & confirmed_entities[service])
            row.update({f'{service}_confirmed': count, f'{service}_pending': worked - count,
                        f'{service}_rate': rate(count, worked)})
        rows.append(row)
    return rows


def continental_coverage(ref, confirmed_entities):
    """Measure service coverage against active reference entities."""
    if not ref:
        return []
    coverage = []
    for continent in CONTINENTS[:-1]:
        eligible = {code for code, entity in ref.items() if entity['continent'] == continent and entity['active']}
        total = len(eligible)
        row = {'continent': continent, 'eligible_total': total}
        for service in SERVICES:
            count = len(eligible & confirmed_entities[service])
            row.update({f'{service}_confirmed': count, f'{service}_missing': total - count,
                        f'{service}_coverage_rate': rate(count, total)})
        coverage.append(row)
    return coverage


def unworked_dxcc(ref, worked, pairs, unworked_bands):
    """List active reference entities with no QSO in each band scope."""
    unworked_entities = []
    if ref:
        active_codes = sorted(
            (code for code, entity in ref.items() if entity['active']),
            key=lambda code: (cont_sort(ref[code]['continent']), ref[code]['name'].casefold(), code),
        )
        worked_by_band = defaultdict(set)
        for band, code in pairs:
            worked_by_band[band].add(code)
        scopes = [('All bands', worked)] + [(band, worked_by_band[band]) for band in unworked_bands]
        for band, worked_codes in scopes:
            unworked_entities.extend(
                {'band': band, 'continent': ref[code]['continent'], 'dxcc': code, 'entity_name': ref[code]['name']}
                for code in active_codes if code not in worked_codes
            )

    return unworked_entities


def confirmed_dxcc_by_continent_band(pairs, continent_codes):
    """Count service-specific confirmed entities for each continent and band."""
    rows = []
    bands = sorted({pair[0] for pair in pairs}, key=band_sort)
    for continent in CONTINENTS:
        for band in bands:
            matches = {code for pair_band, code in pairs if pair_band == band and code in continent_codes[continent]}
            if matches:
                counts = {f'{service}_confirmed': sum(confirmed(pairs[band, code], service) for code in matches)
                          for service in SERVICES}
                rows.append({'continent': continent, 'band': band, **counts})
    return rows


def lotw_band_coverage(pairs, ref, continental_totals):
    """Measure band-level LoTW coverage against active entities in each continent."""
    if not ref:
        return []
    totals = {row['continent']: row['eligible_total'] for row in continental_totals}
    confirmed_counts = Counter()
    for (band, code), contacts in pairs.items():
        entity = ref.get(code)
        if entity and entity['active'] and confirmed(contacts, 'lotw'):
            confirmed_counts[entity['continent'], band] += 1
    bands = sorted({band for band, _ in pairs}, key=band_sort)
    rows = []
    for continent in CONTINENTS:
        total = totals.get(continent)
        for band in bands:
            count = confirmed_counts[continent, band]
            rows.append({'continent': continent, 'band': band, 'eligible_total': total,
                         'confirmed': count if total else None,
                         'coverage_rate': rate(count, total) if total else None})
    return rows


def cumulative_worked_dxcc(dx_groups, months):
    """Accumulate entities by first QSO month in the selected cohort."""
    first_dates = [min((row['date'] for row in rows if row['date']), default=None) for rows in dx_groups.values()]
    new_months = Counter(date.strftime('%Y-%m') for date in first_dates if date)
    cumulative = []
    running = 0
    for month in months:
        running += new_months[month]
        cumulative.append({'month': month, 'worked_dxcc': running})
    return cumulative


def first_confirmed_months(groups):
    """Find each service's first dated QSO with a currently recorded confirmation."""
    first_months = {}
    for code, rows in groups.items():
        for service in SERVICES:
            first = min((row['date'] for row in rows
                         if row['date'] is not None and row['flags'][service]), default=None)
            if first is not None:
                first_months[service, code] = first.strftime('%Y-%m')
    return first_months


def cumulative_confirmation_progress(dx_groups, worked):
    """Add each service's distinct confirmed DXCC series to the worked timeline."""
    monthly = {service: Counter() for service in SERVICES}
    for (service, _), month in first_confirmed_months(dx_groups).items():
        monthly[service][month] += 1
    counts = dict.fromkeys(SERVICES, 0)
    progress = []
    for row in worked:
        for service in SERVICES:
            counts[service] += monthly[service][row['month']]
        progress.append({**row, **{f'{service}_confirmed': count for service, count in counts.items()}})
    return progress


def cumulative_confirmed_dxcc(dx_groups, pairs, continent_codes, bands, months):
    """Accumulate entities by first QSO month with a recorded confirmation."""
    band_groups = defaultdict(dict)
    for (band, code), rows in pairs.items():
        band_groups[band][code] = rows

    cumulative_confirmed = []
    for band, groups in [(None, dx_groups)] + [
        (band, band_groups[band]) for band in bands
    ]:
        first_months = first_confirmed_months(groups)

        for continent in CONTINENTS:
            monthly = {
                service: Counter(first_months[service, code] for code in continent_codes[continent]
                                 if (service, code) in first_months)
                for service in SERVICES
            }
            running_confirmed = dict.fromkeys(SERVICES, 0)
            for month in months:
                for service in SERVICES:
                    running_confirmed[service] += monthly[service][month]
                cumulative_confirmed.append({'month': month, 'continent': continent, 'band': band, **{
                    service + '_confirmed': count for service, count in running_confirmed.items()
                }})

    return cumulative_confirmed


def data_quality(cohort, dx_groups, meta):
    """Return quality counts in table order and the explanatory details."""
    quality = cohort.quality.copy()
    selected, ref = cohort.rows, cohort.reference
    conflicts = {}
    for code, entity in meta.items():
        known_continents = entity['continents'] - {'Unknown'}
        if len(known_continents) > 1:
            conflicts[str(code)] = sorted(known_continents)
    quality['conflicting_dxcc_continents'] = len(conflicts)
    if ref is None:
        quality['missing_verified_reference'] = 1
    else:
        quality['dxcc_codes_absent_from_reference'] = sum(code not in ref for code in dx_groups)
    details = {
        'conflicting_dxcc_continents': conflicts,
        'invalid_date_qsos_excluded_from_period_views': quality['invalid_qso_timestamps'],
        'unrecognized_bands': sorted({row['band'] for row in selected
                                     if row['band'] not in BANDS and row['band'] != 'Unknown'}),
        'provisional_continent_assignments': ref is None,
        'reference_eligibility_assumed_verified_by_user': ref is not None,
    }
    return dict(quality), details


def unavailable_metrics(ref):
    """Return the existing availability notices for the supplied reference."""
    unavailable = {
        'EXT-004': 'Confirmation receipt-date/timezone semantics not validated',
        'EXT-005': 'Historical confirmation state unavailable',
        'EXT-009': 'Distance unit/field validation outstanding',
        'EXT-010': 'Antenna classification and causality not validated',
        'EXT-011': 'QRZ award rules not supplied',
        'EXT-001': 'First-ever historical reference implementation deferred',
        'EXT-002': 'First-ever band-entity history extension deferred',
        'EXT-003': 'First-ever DX efficiency extension deferred',
        'EXT-006': 'Operating hour extension deferred',
        'EXT-007': 'Seasonal activity extension deferred',
        'EXT-008': 'Geographic activity extension deferred',
    }
    if not ref:
        unavailable.update({
            'TABLE-012': 'Verified DXCC_ENTITIES.csv not supplied',
            'TABLE-015': 'Verified DXCC_ENTITIES.csv not supplied',
            'GRAPH-016': 'Verified entity denominator not supplied',
            'GRAPH-017': 'Verified entity denominator not supplied',
            'KPI-019': 'Verified entity denominator not supplied',
            'KPI-020': 'Verified entity denominator not supplied',
        })
    return unavailable


def calculate_sections(cohort: Cohort, *section_ids: str) -> dict:
    """Calculate requested sections and share prerequisites within this call."""
    rows, ref = cohort.rows, cohort.reference

    @cache
    def counts():
        return service_counts(rows)

    @cache
    def dx_groups():
        return group_dxcc(rows)

    @cache
    def pairs():
        return group_band_entities(rows)

    @cache
    def entity_metadata():
        return stored_entity_metadata(dx_groups())

    @cache
    def confirmed_entities():
        return confirmed_dxcc(dx_groups())

    @cache
    def coverage():
        return continental_coverage(ref, confirmed_entities()) if ref else []

    @cache
    def continent_codes():
        return group_continental_entities(dx_groups(), ref)

    @cache
    def month_groups():
        return group_by_qso_month(rows)

    @cache
    def months():
        return cumulative_months(rows, cohort.end)

    @cache
    def worked_timeline():
        return cumulative_worked_dxcc(dx_groups(), months())

    @cache
    def quality():
        return data_quality(cohort, dx_groups(), entity_metadata())

    calculations = {
        'TABLE-001': lambda: pending_entities(dx_groups(), confirmed_entities(), entity_metadata(), ref, 'lotw'),
        'TABLE-002': lambda: pending_entities(dx_groups(), confirmed_entities(), entity_metadata(), ref, 'qrz'),
        'TABLE-003': lambda: pending_status_matrix(dx_groups(), confirmed_entities(), entity_metadata(), ref),
        'TABLE-004': lambda: [station_overview(cohort, counts(), dx_groups(), pairs(), confirmed_entities())],
        'TABLE-005': lambda: annual_activity(rows, cohort.start, cohort.end),
        'TABLE-006': lambda: monthly_activity(month_groups(), cohort.end),
        'TABLE-007': lambda: confirmation_summary(rows, counts()),
        'TABLE-008': lambda: qso_activity_breakdown(rows, 'band'),
        'TABLE-009': lambda: dxcc_by_band(pairs()),
        'TABLE-010': lambda: qso_activity_breakdown(rows, 'mode'),
        'TABLE-011': lambda: dxcc_by_continent(continent_codes(), confirmed_entities()),
        'TABLE-012': coverage,
        'challenge_gaps': lambda: challenge_gaps(pairs(), ref, cohort.metadata['unworked_dxcc_bands']),
        'TABLE-013': lambda: pending_band_entities(pairs(), entity_metadata(), ref),
        'TABLE-014': lambda: [quality()[0]],
        'TABLE-015': lambda: unworked_dxcc(ref, dx_groups().keys(), pairs(), cohort.metadata['unworked_dxcc_bands']) if ref else [],
        'CUMULATIVE-QSOS': lambda: cumulative_qso_activity(month_groups(), months()),
        'CUMULATIVE-DXCC': worked_timeline,
        'CONTINENT-BAND': lambda: confirmed_dxcc_by_continent_band(pairs(), continent_codes()),
        'GRAPH-010': lambda: cumulative_confirmation_progress(dx_groups(), worked_timeline()),
        'GRAPH-017': lambda: lotw_band_coverage(pairs(), ref, coverage()),
        'CUMULATIVE-CONFIRMED-CONTINENT': lambda: cumulative_confirmed_dxcc(
            dx_groups(), pairs(), continent_codes(), sorted({row['band'] for row in rows}, key=band_sort), months()),
        'data_quality': lambda: {'counts': dict(sorted(quality()[0].items())), 'details': quality()[1]},
    }
    requested = section_ids or calculations
    return {section_id: calculations[section_id]() for section_id in requested}


def analyze(database, *, cutoff, start=None, end=None, bands=None, modes=None, reference=None):
    """Orchestrate the complete deterministic report using the existing output schema."""
    cohort = load_cohort(database, cutoff=cutoff, start=start, end=end,
                         bands=bands, modes=modes, reference=reference)
    return _assemble_report(cohort)


def analyze_latest(database, *, start=None, end=None, bands=None, modes=None, reference=None):
    """Generate the full report with a cutoff derived from the same SQLite snapshot."""
    cohort = load_cohort(database, cutoff=None, start=start, end=end, bands=bands, modes=modes,
                         reference=reference, _use_latest=True)
    return _assemble_report(cohort)


def _assemble_report(cohort):
    tables = calculate_sections(cohort)
    quality = tables.pop('data_quality')
    chart_data = {chart: tables.pop(chart) for chart in ('GRAPH-010', 'GRAPH-017')}
    return {
        'challenge_gaps': tables.pop('challenge_gaps'),
        'metadata': cohort.metadata,
        'kpis': tables['TABLE-004'][0],
        'tables': tables,
        'chart_data': chart_data,
        'data_quality': quality,
        'unavailable': unavailable_metrics(cohort.reference),
    }
