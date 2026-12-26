"""Build a Windows release ZIP from the public project files."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RELEASE_FILES = (
    'Start Log4OM Analysis.cmd', 'Start Log4OM MCP.cmd', 'requirements.txt', 'requirements-mcp.txt',
    'prepare_snapshot.py', 'generate_report.py', 'tools.py', 'analytics.py',
    'mcp_server.py', 'log4om_analysis/__init__.py', 'log4om_analysis/launcher.py',
    'log4om_analysis/analytics.py', 'log4om_analysis/dashboard.py',
    'log4om_analysis/desktop.py', 'log4om_analysis/desktop_mcp.py', 'log4om_analysis/report_pdf.py',
    'log4om_analysis/gap_tables.py',
    'log4om_analysis/connect_ai_client.html', 'log4om_analysis/challenge.html',
    'log4om_analysis/database.py', 'log4om_analysis/queries.sql', 'DXCC_ENTITIES.csv', 'docs/DXCC_ENTITIES.md',
    'Agents.md', 'README.md', 'img/banner_analysis_tool.png', 'ARCHITECTURE.md', 'REQUIREMENTS.md', 'ANALYTICS_RULES.md',
    'docs/LOG4OM_SCHEMA.md', 'docs/LOG4OM_SEMANTICS.md', 'TOOLS.md',
    'tests/test_analytics.py', 'tests/test_snapshot.py',
    '.agents/skills/dxcc-gap-report/SKILL.md',
    '.agents/skills/log4om-chat-analysis/SKILL.md',
    '.agents/skills/prepare-log4om-snapshot/SKILL.md',
)


def main() -> None:
    for name in RELEASE_FILES:
        if not (PROJECT_ROOT / name).is_file():
            raise FileNotFoundError(name)
    target = PROJECT_ROOT / 'dist' / 'Log4OM-Analysis-Windows.zip'
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target, 'w', compression=ZIP_DEFLATED) as archive:
        for name in RELEASE_FILES:
            archive.write(PROJECT_ROOT / name, f'Log4OM-Analysis/{name}')
    print(target)


if __name__ == '__main__':
    main()
