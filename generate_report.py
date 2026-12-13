"""Command line deterministic Log4OM report generator."""
import argparse
import json
import os
import re
import secrets
import shutil
import sqlite3
import tempfile
import webbrowser
from contextlib import ExitStack
from datetime import date, timedelta
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, parse_qsl, urlsplit
from log4om_analysis.analytics import analyze, analyze_latest
from log4om_analysis.dashboard import AI_CLIENT_HELP, REPORT_FILES, chart_all, chart_inventory, export_tables, graph018_variants, render_graph018_variant, render_html
from log4om_analysis.report_pdf import PdfExport
from log4om_analysis.gap_tables import gap_filters
from prepare_snapshot import PROJECT_ROOT, configured_logbook, prepare_snapshot, snapshot_origin

def write_report(args, target, reference, *, start=None, end=None, end_date=None, snapshot_token=None):
    target.mkdir(parents=True, exist_ok=True)
    filters = {'start': start, 'end': end, 'bands': args.bands, 'modes': args.modes, 'reference': reference}
    if args.cutoff is None:
        stats = analyze_latest(args.database, **filters)
    else:
        stats = analyze(args.database, cutoff=args.cutoff, **filters)
    if origin := snapshot_origin(Path(args.database)):
        stats['metadata']['original_database_path'] = origin
    if end_date:
        stats['metadata']['selected_end_date'] = end_date
    (target/'statistics.json').write_text(json.dumps(stats,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    files = export_tables(stats, target/'tables')
    if snapshot_token is not None:
        (target/'charts').mkdir(exist_ok=True)
        charts, missing = chart_inventory(stats)
    else:
        charts, missing = chart_all(stats, target/'charts')
    date_action = '/' if snapshot_token is not None else f'http://127.0.0.1:{args.port}/'
    shutil.copyfile(AI_CLIENT_HELP, target / AI_CLIENT_HELP.name)
    for view in REPORT_FILES:
        render_html(stats, target, charts, missing, files, date_action=date_action,
                    snapshot_token=snapshot_token, view=view, desktop=getattr(args, 'desktop', False))
    return stats, charts, files


def serve_reports(args, reference):
    desktop = getattr(args, 'desktop', False)
    cache_directory = PROJECT_ROOT / '.log4om-cache' / 'reports'
    cache_directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='session-', dir=cache_directory) as directory, ExitStack() as cleanup:
        snapshot_token = secrets.token_urlsafe(32)
        root = Path(directory)
        active_args = args
        generation = 0
        desktop_ready = False
        reports = {}
        variants = {}
        exports = {}

        def ensure_report(report_args, name, **date_filters):
            if name not in reports:
                stats, _, _ = write_report(report_args, root / name, reference,
                                           snapshot_token=snapshot_token, **date_filters)
                reports[name] = stats
                variants[name] = graph018_variants(stats['tables']['CUMULATIVE-CONFIRMED-CONTINENT'])

        ensure_report(active_args, 'full')

        class ReportHandler(SimpleHTTPRequestHandler):
            def send_json(self, payload, status=200):
                body = json.dumps(payload).encode('utf-8')
                self.send_response(status)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(body)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(body)

            def authorized(self):
                expected_host = f'127.0.0.1:{self.server.server_port}'
                token = self.headers.get('X-Log4OM-Snapshot-Token', '')
                if self.headers.get('Host') == expected_host and secrets.compare_digest(
                    token.encode(), snapshot_token.encode()
                ):
                    return True
                self.send_error(403)
                return False

            def pdf_action(self, name, query, action):
                if not self.authorized():
                    return
                try:
                    filters = gap_filters(reports[name], dict(parse_qsl(query, keep_blank_values=True)))
                except ValueError as error:
                    self.send_error(400, str(error))
                    return
                key = name, tuple(filters.items())
                export = exports.get(key)
                if action == 'start':
                    if export is None:
                        export = exports[key] = PdfExport(root / name, cache_directory, filters)
                        cleanup.callback(export.cancel)
                    result = export.start()
                elif action == 'cancel' and export:
                    result = export.cancel()
                else:
                    result = export.status() if export else {'state': 'idle'}
                self.send_json(result)

            def do_POST(self):
                nonlocal active_args, generation
                request = urlsplit(self.path)
                parts = request.path.strip('/').split('/')
                if len(parts) == 3 and parts[0] in reports and parts[1] == 'pdf' and parts[2] in ('start', 'cancel'):
                    return self.pdf_action(parts[0], request.query, parts[2])
                if self.path not in ('/refresh-snapshot', '/exit-app') or (self.path == '/exit-app' and not desktop):
                    self.send_error(404)
                    return
                if not self.authorized():
                    return
                if self.path == '/exit-app':
                    self.send_response(204)
                    self.end_headers()
                    self.server.desktop_exit_requested = True
                    return
                current = reports.get(self.headers.get('X-Log4OM-Report', ''))
                if current is None:
                    self.send_error(400, 'Reload the report before refreshing its snapshot.')
                    return
                try:
                    source = args.snapshot_source or configured_logbook()
                    result = prepare_snapshot(source, PROJECT_ROOT / 'data')
                except (OSError, sqlite3.Error, ValueError) as error:
                    payload = {'error': str(error)}
                    status = 422
                else:
                    next_args = argparse.Namespace(**{**vars(active_args), 'database': result['snapshot']})
                    metadata = current['metadata']
                    end_date = metadata.get('selected_end_date')
                    date_filters = {}
                    suffix = 'full'
                    if end_date:
                        start = metadata['filters']['start_utc']
                        exclusive_end = date.fromisoformat(end_date) + timedelta(days=1)
                        date_filters = {'start': start, 'end': f'{exclusive_end.isoformat()}T00:00:00Z',
                                        'end_date': end_date}
                        suffix = f'{start[:10]}_{end_date}'
                    name = f'snapshot-{generation + 1}-{suffix}'
                    try:
                        ensure_report(next_args, name, **date_filters)
                    except Exception as error:
                        self.log_error('Could not recalculate with the refreshed snapshot: %s', error)
                        payload = {'error': 'The snapshot was copied, but the report could not be recalculated.'}
                        status = 500
                    else:
                        active_args = next_args
                        generation += 1
                        filename = REPORT_FILES.get(self.headers.get('X-Log4OM-View'), REPORT_FILES['performance'])
                        payload = {'report_url': f'/{name}/{filename}#refresh-snapshot'}
                        status = 201
                self.send_json(payload, status)

            def send_report_pdf(self, name, filename):
                if self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}':
                    self.send_error(403)
                    return
                pdf = root / name / filename
                if not pdf.is_file():
                    self.send_error(404, 'The report PDF is not ready.')
                    return
                self.send_response(200)
                self.send_header('Content-Type', 'application/pdf')
                self.send_header('Content-Disposition', 'attachment; filename="Log4OM-report.pdf"')
                self.send_header('Content-Length', str(pdf.stat().st_size))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                with pdf.open('rb') as stream:
                    shutil.copyfileobj(stream, self.wfile)

            def do_GET(self):
                nonlocal desktop_ready
                request = urlsplit(self.path)
                if request.path != '/':
                    parts = request.path.strip('/').split('/')
                    if desktop and not desktop_ready and parts == ['full', REPORT_FILES['performance']]:
                        desktop_ready = True
                        print('Log4OM desktop report ready.', flush=True)
                    if len(parts) == 2 and parts[0] in reports and re.fullmatch(r'report-[0-9a-f]{16}\.pdf', parts[1]):
                        return self.send_report_pdf(*parts)
                    if len(parts) == 3 and parts[0] in reports and parts[1:] == ['pdf', 'status']:
                        return self.pdf_action(parts[0], request.query, 'status')
                    if len(parts) == 3 and parts[1] == 'charts' and parts[2].endswith('.png'):
                        report_name, _, filename = parts
                        stats = reports.get(report_name)
                        if stats is not None:
                            chart_id = filename[:-4]
                            path = root / report_name / 'charts' / filename
                            if not path.is_file():
                                variant = variants[report_name].get(chart_id)
                                try:
                                    if variant:
                                        render_graph018_variant(path, variant)
                                    elif chart_id in chart_inventory(stats)[0]:
                                        chart_all(stats, path.parent, eager_variants=False, only=chart_id)
                                except Exception as error:
                                    self.log_error('Could not render %s: %s', chart_id, error)
                                    self.send_error(500, f'{chart_id} could not be rendered.')
                                    return
                    return super().do_GET()

                suffix = 'full'
                date_filters = {}
                query = parse_qs(request.query)
                view = query.pop('view', ['performance'])[0]
                filename = REPORT_FILES.get(view, REPORT_FILES['performance'])
                if query:
                    try:
                        start = date.fromisoformat(query['start'][0])
                        end = date.fromisoformat(query['end'][0])
                        if end < start:
                            raise ValueError
                        exclusive_end = end + timedelta(days=1)
                    except (KeyError, ValueError, OverflowError):
                        self.send_error(400, 'Enter a valid UTC start and end date in chronological order.')
                        return
                    suffix = f'{start.isoformat()}_{end.isoformat()}'
                    date_filters = {'start': f'{start.isoformat()}T00:00:00Z',
                                    'end': f'{exclusive_end.isoformat()}T00:00:00Z',
                                    'end_date': end.isoformat()}

                name = f'snapshot-{generation}-{suffix}' if generation else suffix
                try:
                    ensure_report(active_args, name, **date_filters)
                except Exception as error:
                    self.log_error('Report generation failed: %s', error)
                    self.send_error(500, 'The report could not be recalculated. Return to the report to retry.')
                    return

                self.send_response(303)
                self.send_header('Location', f'/{name}/{filename}')
                self.end_headers()

        handler = partial(ReportHandler, directory=directory)
        with HTTPServer(('127.0.0.1', args.port), handler) as server:
            url = f'http://127.0.0.1:{server.server_port}/'
            try:
                print(f'Interactive Log4OM report: {url}', flush=True)
                if desktop:
                    from log4om_analysis.desktop import serve_desktop
                    serve_desktop(server, url, cache_directory.parent)
                    return
                if args.open_browser:
                    print('Keep this window open while using the reports. Press Ctrl+C to stop.', flush=True)
                    try:
                        opened = webbrowser.open(url)
                    except (OSError, webbrowser.Error):
                        opened = False
                    if not opened:
                        print(f'Open {url} in your browser.', flush=True)
                server.serve_forever()
            except KeyboardInterrupt:
                pass


def run():
    parser=argparse.ArgumentParser(description='Read-only deterministic Log4OM analytics')
    parser.add_argument('--database',required=True)
    parser.add_argument('--cutoff',help='Fixed offset-aware ISO timestamp (default: first UTC second after the latest QSO)')
    parser.add_argument('--start',help='Inclusive UTC filter')
    parser.add_argument('--end',help='Exclusive UTC filter')
    parser.add_argument('--band',action='append',dest='bands',help='Repeat for multiple bands')
    parser.add_argument('--mode',action='append',dest='modes',help='Repeat for multiple modes')
    parser.add_argument('--reference',type=Path,help='DXCC entity CSV (defaults to the project DXCC_ENTITIES.csv when present)')
    parser.add_argument('--output',default='output')
    parser.add_argument('--serve', action='store_true', help='Serve a local report with global date controls')
    parser.add_argument('--port', type=int, default=8765, help='Local port for --serve')
    window = parser.add_mutually_exclusive_group()
    window.add_argument('--open-browser', action='store_true', help='Open the default browser with --serve')
    window.add_argument('--desktop', action='store_true', help='Open the Windows app window with --serve')
    parser.add_argument('--snapshot-source', type=Path, help='Original logbook to use for refresh with --serve')
    args=parser.parse_args()
    os.environ.setdefault('MPLCONFIGDIR', str(PROJECT_ROOT / '.log4om-cache' / 'matplotlib'))
    reference = args.reference
    if reference is None:
        default_reference = Path(__file__).with_name('DXCC_ENTITIES.csv')
        if default_reference.is_file():
            reference = default_reference
    if args.serve:
        if args.start or args.end:
            parser.error('--serve starts with the full database date range. Apply dates in the report.')
        serve_reports(args, reference)
        return
    if args.open_browser or args.desktop or args.snapshot_source is not None:
        parser.error('--open-browser, --desktop and --snapshot-source require --serve')
    target=Path(args.output).resolve()
    stats, charts, files = write_report(args, target, reference, start=args.start, end=args.end)
    print(json.dumps({'output':str(target),'qsos':stats['kpis']['total_qsos'],'worked_dxcc':stats['kpis']['worked_dxcc'],'charts':len(charts),'csv':len(files)},indent=2))
if __name__=='__main__':run()
