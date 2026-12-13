"""Provider-neutral entry points for predefined Log4OM analytics."""

from typing import Literal

from log4om_analysis.analytics import calculate_sections, load_cohort, unavailable_metrics

QsoBreakdown = Literal['annual', 'monthly', 'cumulative', 'band', 'mode']
DxccBreakdown = Literal[
    'band', 'continent', 'coverage', 'pending_lotw', 'pending_qrz', 'pending_matrix',
    'pending_band_entities', 'unworked', 'cumulative_worked',
    'confirmed_by_continent_band', 'cumulative_confirmed_by_continent',
]

QSO_SECTIONS = {
    'annual': 'TABLE-005',
    'monthly': 'TABLE-006',
    'cumulative': 'CUMULATIVE-QSOS',
    'band': 'TABLE-008',
    'mode': 'TABLE-010',
}
DXCC_SECTIONS = {
    'band': 'TABLE-009',
    'continent': 'TABLE-011',
    'coverage': 'TABLE-012',
    'pending_lotw': 'TABLE-001',
    'pending_qrz': 'TABLE-002',
    'pending_matrix': 'TABLE-003',
    'pending_band_entities': 'TABLE-013',
    'unworked': 'TABLE-015',
    'cumulative_worked': 'CUMULATIVE-DXCC',
    'confirmed_by_continent_band': 'CONTINENT-BAND',
    'cumulative_confirmed_by_continent': 'CUMULATIVE-CONFIRMED-CONTINENT',
}


def _section_for(breakdown, sections):
    if not isinstance(breakdown, str) or breakdown not in sections:
        raise ValueError(f"breakdown must be one of: {', '.join(sections)}")
    return sections[breakdown]


def _run_tool(section_id, database, cutoff, start, end, bands, modes, reference):
    for name, value in (('database', database), ('cutoff', cutoff), ('start', start),
                        ('end', end), ('reference', reference)):
        if value is None and name in ('start', 'end', 'reference'):
            continue
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f'{name} must be a non-empty string')
    for name, values in (('bands', bands), ('modes', modes)):
        if values is not None and (not isinstance(values, list) or not all(
            isinstance(value, str) and value.strip() for value in values
        )):
            raise ValueError(f'{name} must be a list of non-empty strings')

    cohort = load_cohort(database, cutoff=cutoff, start=start, end=end,
                         bands=bands, modes=modes, reference=reference)
    data = calculate_sections(cohort, section_id)[section_id]
    if section_id == 'TABLE-004':
        data = data[0]
    unavailable = unavailable_metrics(cohort.reference)
    return {
        'metadata': cohort.metadata,
        'section_id': section_id,
        'data': data,
        'unavailable': {section_id: unavailable[section_id]} if section_id in unavailable else {},
    }


def get_station_overview(
    database: str, *, cutoff: str, start: str | None = None, end: str | None = None,
    bands: list[str] | None = None, modes: list[str] | None = None, reference: str | None = None,
) -> dict:
    """Return the report's overview KPIs for the selected QSO cohort."""
    return _run_tool('TABLE-004', database, cutoff, start, end, bands, modes, reference)


def get_confirmation_summary(
    database: str, *, cutoff: str, start: str | None = None, end: str | None = None,
    bands: list[str] | None = None, modes: list[str] | None = None, reference: str | None = None,
) -> dict:
    """Return QSO confirmation counts, rates, and unknown status for each service."""
    return _run_tool('TABLE-007', database, cutoff, start, end, bands, modes, reference)


def get_qso_activity(
    database: str, *, cutoff: str, breakdown: QsoBreakdown,
    start: str | None = None, end: str | None = None, bands: list[str] | None = None,
    modes: list[str] | None = None, reference: str | None = None,
) -> dict:
    """Return one QSO breakdown by year, month, cumulative month, band, or mode."""
    section_id = _section_for(breakdown, QSO_SECTIONS)
    return _run_tool(section_id, database, cutoff, start, end, bands, modes, reference)


def get_dxcc_analysis(
    database: str, *, cutoff: str, breakdown: DxccBreakdown,
    start: str | None = None, end: str | None = None, bands: list[str] | None = None,
    modes: list[str] | None = None, reference: str | None = None,
) -> dict:
    """Return one DXCC breakdown for the selected QSO cohort."""
    section_id = _section_for(breakdown, DXCC_SECTIONS)
    return _run_tool(section_id, database, cutoff, start, end, bands, modes, reference)


def get_data_quality(
    database: str, *, cutoff: str, start: str | None = None, end: str | None = None,
    bands: list[str] | None = None, modes: list[str] | None = None, reference: str | None = None,
) -> dict:
    """Return the report's data-quality counts and explanatory details."""
    return _run_tool('data_quality', database, cutoff, start, end, bands, modes, reference)
