"""Expose the read-only Log4OM tools as an optional local MCP server."""

import argparse
from pathlib import Path

import tools
from log4om_analysis.launcher import choose_logbook

DEFAULT_REFERENCE = Path(__file__).resolve().parent / 'DXCC_ENTITIES.csv'


def create_server(database: Path, reference: Path):
    from mcp.server.mcpserver import MCPServer

    server = MCPServer(
        'Log4OM Analysis',
        instructions='Use an explicit ISO 8601 UTC cutoff ending in Z. Start is inclusive and end is exclusive. '
                     'LoTW and QRZ results reflect recorded logbook status.',
    )
    source = {'database': str(database.resolve()), 'reference': str(reference.resolve())}

    @server.tool()
    def get_station_overview(
        cutoff: str, start: str | None = None, end: str | None = None,
        bands: list[str] | None = None, modes: list[str] | None = None,
    ) -> dict:
        """Return station totals and separate LoTW and QRZ confirmation KPIs."""
        return tools.get_station_overview(**source, cutoff=cutoff, start=start, end=end,
                                          bands=bands, modes=modes)

    @server.tool()
    def get_confirmation_summary(
        cutoff: str, start: str | None = None, end: str | None = None,
        bands: list[str] | None = None, modes: list[str] | None = None,
    ) -> dict:
        """Return confirmation counts, rates, and unknown status for LoTW and QRZ."""
        return tools.get_confirmation_summary(**source, cutoff=cutoff, start=start, end=end,
                                               bands=bands, modes=modes)

    @server.tool()
    def get_qso_activity(
        cutoff: str, breakdown: tools.QsoBreakdown, start: str | None = None,
        end: str | None = None, bands: list[str] | None = None, modes: list[str] | None = None,
    ) -> dict:
        """Return one breakdown of QSO activity, including monthly confirmation counts and rates."""
        return tools.get_qso_activity(**source, cutoff=cutoff, breakdown=breakdown,
                                      start=start, end=end, bands=bands, modes=modes)

    @server.tool()
    def get_dxcc_analysis(
        cutoff: str, breakdown: tools.DxccBreakdown, start: str | None = None,
        end: str | None = None, bands: list[str] | None = None, modes: list[str] | None = None,
    ) -> dict:
        """Return one DXCC breakdown for worked, confirmed, pending, or unworked entities."""
        return tools.get_dxcc_analysis(**source, cutoff=cutoff, breakdown=breakdown,
                                        start=start, end=end, bands=bands, modes=modes)

    @server.tool()
    def get_data_quality(
        cutoff: str, start: str | None = None, end: str | None = None,
        bands: list[str] | None = None, modes: list[str] | None = None,
    ) -> dict:
        """Return logbook data-quality counts and details."""
        return tools.get_data_quality(**source, cutoff=cutoff, start=start, end=end,
                                      bands=bands, modes=modes)

    return server


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, help='Log4OM SQLite snapshot (opens a picker if omitted)')
    parser.add_argument('--reference', type=Path, default=DEFAULT_REFERENCE, help='DXCC reference CSV')
    parser.add_argument('--port', type=int, default=8766, help='Local MCP port (default: 8766)')
    args = parser.parse_args()
    if args.database is None:
        args.database = choose_logbook(
            title='Choose a saved Log4OM SQLite snapshot',
            initial_directory=DEFAULT_REFERENCE.parent / 'data',
        )
        if args.database is None:
            return
    for path in (args.database, args.reference):
        if not path.is_file():
            parser.error(f'File not found: {path}')
    if not 1 <= args.port <= 65535:
        parser.error('--port must be between 1 and 65535')
    try:
        server = create_server(args.database, args.reference)
    except ModuleNotFoundError as error:
        if error.name not in ('mcp', 'mcp.server.mcpserver'):
            raise
        parser.exit(1, 'Install the optional SDK with python -m pip install -r requirements-mcp.txt\n')
    print(f'Connect your MCP client to http://127.0.0.1:{args.port}/mcp', flush=True)
    print('Keep this window open while using the tools. Press Ctrl+C to stop.', flush=True)
    server.run(transport='streamable-http', host='127.0.0.1', port=args.port,
               stateless_http=True, json_response=True)


if __name__ == '__main__':
    main()
