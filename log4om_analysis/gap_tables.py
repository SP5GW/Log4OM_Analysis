"""Selections and table presentation shared by the gap report and PDF export."""

from dataclasses import dataclass

from .analytics import CHALLENGE

ALL_BANDS = 'All bands'
CONTINENT_NAMES = {'EU': 'Europe', 'AF': 'Africa', 'AS': 'Asia', 'NA': 'North America',
                   'SA': 'South America', 'OC': 'Oceania', 'AN': 'Antarctica', 'Unknown': 'Unknown'}


def gap_filters(stats, selected=None):
    bands = stats['metadata']['unworked_dxcc_bands']
    filters = {
        'gap-band': '80m' if '80m' in bands else ALL_BANDS,
        'gap-continent': 'EU',
        'gap-lotw-band': ALL_BANDS,
        'gap-lotw-continent': '',
        'gap-qrz-band': ALL_BANDS,
        'gap-qrz-continent': '',
    }
    for key, value in (selected or {}).items():
        if key not in filters:
            raise ValueError(f'Unknown gap filter: {key}')
        allowed = (ALL_BANDS, *bands) if key.endswith('-band') else ('', *CONTINENT_NAMES)
        if value not in allowed:
            raise ValueError(f'Invalid value for {key}')
        filters[key] = value
    return filters


@dataclass
class GapTable:
    title: str
    scope: str
    headers: tuple[str, ...]
    rows: list[tuple[str, ...]]
    empty_message: str = 'No matching records in this report.'


def displayed_gap_tables(stats, filters):
    tables = stats['tables']
    band, continent = filters['gap-band'], filters['gap-continent']
    available = 'TABLE-015' not in stats['unavailable']
    entity_headers = ('Continent', 'DXCC code', 'Entity')

    def unworked(scope):
        return [row for row in tables['TABLE-015']
                if row['band'] == scope and (not continent or row['continent'] == continent)]

    def pending(service, scope, region):
        if scope == ALL_BANDS:
            rows = tables['TABLE-001' if service == 'lotw' else 'TABLE-002']
        else:
            rows = [row for row in tables['TABLE-013'][service] if row['band'] == scope]
        return [row for row in rows if not region or row['continent'] == region]

    def entity(row):
        return row['continent'], str(row['dxcc']), row['entity_name']

    def region_label(region):
        return CONTINENT_NAMES[region] if region else 'All continents'

    yield GapTable('Unworked DXCC entities', f'{band} · {region_label(continent)}', entity_headers,
                   [entity(row) for row in unworked(band)],
                   'No unworked entities for this selection.' if available else
                   'A verified DXCC reference is required to list unworked entities.')

    for service, label in (('lotw', 'LoTW'), ('qrz', 'QRZ')):
        scope, region = filters[f'gap-{service}-band'], filters[f'gap-{service}-continent']
        rows = sorted(pending(service, scope, region), key=lambda row: row['latest_qso_utc'] or '', reverse=True)
        yield GapTable(
            f'Pending {label} confirmations', f'{scope} · {region_label(region)}',
            (*entity_headers, 'Callsigns', 'QSOs', 'Latest QSO (UTC)'),
            [(*entity(row), ', '.join(row['callsigns']), str(row['qso_count']), row['latest_qso_utc'] or 'N/A')
             for row in rows], 'No pending confirmations for this selection.',
        )

    summary = [ALL_BANDS, *(item for item in CHALLENGE if item in stats['metadata']['unworked_dxcc_bands'])]
    if band not in summary:
        summary.append(band)
    yield GapTable(
        'Gap overview', region_label(continent), ('Band', 'Unworked', 'LoTW pending', 'QRZ pending'),
        [(scope, str(len(unworked(scope))) if available else 'Unavailable',
          str(len(pending('lotw', scope, continent))), str(len(pending('qrz', scope, continent))))
         for scope in summary],
    )
