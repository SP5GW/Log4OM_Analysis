"""Export the selected report's chart images and filtered DXCC gap tables to PDF."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from textwrap import wrap

from .dashboard import PROJECT_URL, REPORT_CREDIT, chart_all, chart_inventory
from .gap_tables import GapTable, displayed_gap_tables

PAGE_SIZE = (11.7, 8.3)
TABLE_WIDTH = 148
TABLE_LINES = 55
TABLE_LINE_HEIGHT = .0156
TABLE_HEADING_LINES = 4
TABLE_GAP_LINES = 2


def _column_groups(headers, rows, row_width):
    group = []
    used = row_width
    for column, header in enumerate(headers):
        longest = max((len(row[column]) for row in rows), default=0)
        width = min(32, max(8, len(header), longest))
        if used + width + 2 > TABLE_WIDTH:
            yield group
            group = []
            used = row_width
        group.append((column, width))
        used += width + 2
    if group:
        yield group


def _table_lines(rows, group, row_width):
    for number, row in enumerate(rows, start=1):
        cells = [wrap(row[column], width) or [''] for column, width in group]
        for line in range(max(map(len, cells))):
            index = str(number).rjust(row_width) if line == 0 else ' ' * row_width
            values = [(cell[line] if line < len(cell) else '').ljust(width)
                      for cell, (_, width) in zip(cells, group)]
            yield '  '.join([index, *values]).rstrip()


def _table_blocks(table: GapTable):
    headers, rows = table.headers, table.rows
    row_width = max(3, len(str(len(rows))))
    groups = list(_column_groups(headers, rows, row_width)) or [[]]
    for index, group in enumerate(groups, start=1):
        headings = [wrap(headers[column].replace('_', ' '), width) for column, width in group]
        heading_lines = max(map(len, headings), default=0)
        header = []
        if group:
            for line in range(heading_lines):
                values = [(cell[line] if line < len(cell) else '').ljust(width)
                          for cell, (_, width) in zip(headings, group)]
                header.append('  '.join(['#'.rjust(row_width) if line == 0 else ' ' * row_width, *values]))
        lines = list(_table_lines(rows, group, row_width)) if group else []
        if not lines:
            lines = [table.empty_message]
        label = table.scope
        if len(groups) > 1:
            label += f'  •  Columns {index}/{len(groups)}'
        yield table.title, label, header, lines


def _table_pages(tables: list[GapTable]):
    page = []
    next_line = 0
    for table in tables:
        for title, label, header, rows in _table_blocks(table):
            overhead = TABLE_HEADING_LINES + len(header)
            offset = 0
            while offset < len(rows):
                if next_line + overhead + min(3, len(rows) - offset) > TABLE_LINES:
                    yield page
                    page = []
                    next_line = 0
                count = min(TABLE_LINES - next_line - overhead, len(rows) - offset)
                heading = f'{title} (continued)' if offset else title
                page.append((next_line, heading, label, header, rows[offset:offset + count]))
                offset += count
                next_line += overhead + count + TABLE_GAP_LINES
    if page:
        yield page


def _chart_pages(charts):
    pages = []
    for chart in charts:
        if chart.stem == 'GRAPH-006' and pages and pages[-1][0].stem == 'GRAPH-005':
            pages[-1].append(chart)
        else:
            pages.append([chart])
    return pages


def write_pdf(path: Path, stats: dict, charts: list[Path], tables: list[GapTable], missing: dict,
              *, progress=None) -> None:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    metadata = stats['metadata']
    filters = metadata['filters']
    if progress:
        progress(36, 'Preparing table layout')
    chart_pages = _chart_pages(charts)
    table_pages = list(_table_pages(tables))
    total_pages = 1 + len(chart_pages) + len(table_pages)

    def report_page(page, section):
        if progress:
            progress(37 + 62 * (page - 1) // total_pages, f'Writing PDF page {page} of {total_pages} · {section}')

    with PdfPages(path, metadata={'Title': 'Log4OM performance and DXCC gap analysis'}) as pdf:
        report_page(1, 'cover')
        fig = plt.figure(figsize=PAGE_SIZE)
        fig.text(.07, .88, 'Log4OM Analysis', fontsize=27, weight='bold', color='#172B41')
        fig.text(.07, .82, 'Performance report and DXCC gap analysis', fontsize=16, color='#485C72')
        fig.text(.07, .775, REPORT_CREDIT, fontsize=11, color='#203043')
        fig.text(.07, .74, PROJECT_URL, fontsize=10, color='#235a89', url=PROJECT_URL)
        lines = [
            f"Station  {', '.join(metadata['station_callsigns']) or 'Unavailable'}",
            f"Snapshot  {metadata['source_database']}",
            f"Snapshot SHA-256  {metadata['snapshot_sha256']}",
            f"Cutoff (exclusive)  {metadata['cutoff_utc']}",
            f"Start (inclusive)  {filters['start_utc'] or 'Earliest available QSO'}",
            f"End (exclusive)  {filters['end_utc']}",
            f"Bands  {', '.join(filters['bands'] or []) or 'All'}",
            f"Modes  {', '.join(filters['modes'] or []) or 'All'}",
            f"Calculation version  {metadata['analytics_version']}",
            f"DXCC reference  {metadata['reference_filename'] or 'Unavailable'}",
            f"DXCC reference SHA-256  {metadata['reference_sha256'] or 'Unavailable'}",
            '',
            f'{len(charts)} charts and {len(tables)} tables',
        ]
        lines.extend(f'{chart}: {reason}' for chart, reason in missing.items())
        text = '\n'.join(part for line in lines for part in (wrap(line, 105) or ['']))
        fig.text(.07, .69, text, fontsize=10, linespacing=1.55, va='top', color='#203043')
        pdf.savefig(fig)
        plt.close(fig)

        for page, charts_on_page in enumerate(chart_pages, start=2):
            report_page(page, ' + '.join(chart.stem for chart in charts_on_page))
            fig = plt.figure(figsize=PAGE_SIZE)
            placements = [(0.035, .035, .93, .88)] if len(charts_on_page) == 1 else [
                (.035, .12, .45, .68), (.515, .12, .45, .68),
            ]
            for chart, placement in zip(charts_on_page, placements):
                left, bottom, _, height = placement
                fig.text(left, bottom + height + .03, chart.stem, fontsize=10, weight='bold', color='#485C72')
                axes = fig.add_axes(placement)
                axes.imshow(plt.imread(chart))
                if len(charts_on_page) > 1:
                    axes.set_anchor('N')
                axes.set_axis_off()
            pdf.savefig(fig, dpi=150)
            plt.close(fig)
        text_style = {'family': 'DejaVu Sans Mono', 'fontsize': 7.5, 'va': 'top', 'linespacing': 1.24}
        for page, blocks in enumerate(table_pages, start=2 + len(chart_pages)):
            report_page(page, blocks[0][1])
            fig = plt.figure(figsize=PAGE_SIZE)
            for line, title, label, header, rows in blocks:
                top = .95 - line * TABLE_LINE_HEIGHT
                fig.text(.055, top, title, fontsize=15, weight='bold', va='top', color='#172B41')
                fig.text(.055, top - 2 * TABLE_LINE_HEIGHT, label, fontsize=8, va='top', color='#485C72')
                header_top = top - 3 * TABLE_LINE_HEIGHT
                fig.text(.055, header_top, '\n'.join(header), weight='bold', color='#172B41', **text_style)
                body_top = top - (TABLE_HEADING_LINES + len(header)) * TABLE_LINE_HEIGHT
                fig.text(.055, body_top, '\n'.join(rows), color='#203043', **text_style)
            pdf.savefig(fig)
            plt.close(fig)


class PdfExport:
    """Track a cancellable renderer for one snapshot and date range."""

    def __init__(self, report: Path, cache: Path, filters: dict[str, str]):
        self.report = report
        self.cache = cache
        self.filters = filters
        fingerprint = hashlib.sha256(json.dumps(filters, sort_keys=True).encode()).hexdigest()[:16]
        self.filename = f'report-{fingerprint}.pdf'
        self.process = None
        self.workspace = None
        self.result = {'state': 'idle'}
        self.progress = {'percent': 0, 'message': 'Starting PDF export'}

    def start(self):
        current = self.status()
        if current['state'] in ('running', 'ready'):
            return current
        self.progress = {'percent': 0, 'message': 'Starting PDF export'}
        try:
            self.workspace = tempfile.TemporaryDirectory(prefix='pdf-', dir=self.cache)
            settings = {'filters': self.filters, 'filename': self.filename}
            (Path(self.workspace.name) / 'settings.json').write_text(json.dumps(settings), encoding='utf-8')
            self.process = subprocess.Popen(
                [sys.executable, '-m', 'log4om_analysis.report_pdf', str(self.report), self.workspace.name],
                cwd=Path(__file__).resolve().parents[1],
            )
        except OSError:
            self._finish('failed')
            return self.result
        return self.status()

    def status(self):
        if self.process is not None:
            if self.process.poll() is None:
                try:
                    self.progress = json.loads((Path(self.workspace.name) / 'progress.json').read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    # Keep the last reading if the worker has the file open.
                    pass
                return {'state': 'running', **self.progress}
            self._finish('ready' if (self.report / self.filename).is_file() else 'failed')
        return self.result

    def cancel(self):
        if self.process is not None:
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
            self._finish('ready' if (self.report / self.filename).is_file() else 'cancelled')
        return self.result

    def _finish(self, state):
        self.process = None
        self.result = {'state': state}
        if state == 'ready':
            self.result['download'] = self.filename
        if self.workspace is not None:
            self.workspace.cleanup()
            self.workspace = None


def _render_export(report: Path, workspace: Path) -> None:
    status_path = workspace / 'progress.json'
    pending_status = workspace / 'progress.tmp'

    def progress(percent, message):
        pending_status.write_text(json.dumps({'percent': percent, 'message': message}), encoding='utf-8')
        try:
            pending_status.replace(status_path)
        except PermissionError:
            # Windows can briefly lock the destination while the server reads it.
            pass

    stats = json.loads((report / 'statistics.json').read_text(encoding='utf-8'))
    settings = json.loads((workspace / 'settings.json').read_text(encoding='utf-8'))
    chart_ids, missing = chart_inventory(stats)
    charts = []
    for index, chart_id in enumerate(chart_ids, start=1):
        progress(35 * (index - 1) // len(chart_ids), f'Preparing graph {index} of {len(chart_ids)}')
        chart = report / 'charts' / f'{chart_id}.png'
        if not chart.is_file():
            chart_all(stats, workspace, eager_variants=False, only=chart_id)
            chart = workspace / chart.name
        charts.append(chart)
    tables = list(displayed_gap_tables(stats, settings['filters']))
    temporary = workspace / 'report.pdf'
    write_pdf(temporary, stats, charts, tables, missing, progress=progress)
    progress(99, 'Finalizing the PDF')
    temporary.replace(report / settings['filename'])


if __name__ == '__main__':
    _render_export(Path(sys.argv[1]), Path(sys.argv[2]))
