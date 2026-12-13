"""Set up the Windows installation and open the interactive Log4OM report."""

import argparse
import hashlib
from pathlib import Path
import sqlite3
import subprocess
import sys
import venv

from prepare_snapshot import configured_logbook, prepare_snapshot
from .desktop_mcp import desktop_mcp

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def install_dependencies() -> Path:
    environment = PROJECT_ROOT / '.venv'
    python = environment / 'Scripts' / 'python.exe'
    if Path(sys.executable).absolute() != python:
        print('Preparing the local Python environment...', flush=True)
        venv.EnvBuilder(with_pip=True).create(environment)

    requirements = PROJECT_ROOT / 'requirements.txt'
    fingerprint = hashlib.sha256(requirements.read_bytes()).hexdigest()
    installed = environment / 'log4om-requirements.sha256'
    if not installed.is_file() or installed.read_text(encoding='ascii').strip() != fingerprint:
        print('Installing report dependencies...', flush=True)
        subprocess.run([python, '-m', 'pip', 'install', '-r', requirements], check=True)
        installed.write_text(fingerprint + '\n', encoding='ascii')
    return python


def choose_logbook(*, title='Choose your Log4OM SQLite logbook or export',
                   initial_directory: Path | None = None) -> Path | None:
    try:
        import tkinter
        from tkinter import filedialog
    except ImportError:
        selection = input('Enter the full path to your Log4OM SQLite file: ').strip().strip('"')
    else:
        root = tkinter.Tk()
        try:
            root.withdraw()
            selection = filedialog.askopenfilename(
                parent=root,
                title=title,
                initialdir=str(initial_directory) if initial_directory else None,
                filetypes=[('SQLite databases', '*.sqlite *.sqlite3 *.db'), ('All files', '*.*')],
            )
        finally:
            root.destroy()
    return Path(selection) if selection else None


def find_logbook(preference: Path) -> Path | None:
    if preference.is_file():
        saved = Path(preference.read_text(encoding='utf-8'))
        if saved.is_file():
            return saved
    try:
        source = configured_logbook()
        if source.is_file():
            return source
        print(f'The configured logbook was not found at {source}', flush=True)
    except (OSError, ValueError) as error:
        print(error, flush=True)
    print('Select a Log4OM logbook in the file picker.', flush=True)
    return choose_logbook()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, help='Use a specific Log4OM SQLite logbook or export')
    parser.add_argument('--desktop', action='store_true', help='Open the dedicated Windows report window')
    args = parser.parse_args()
    try:
        preference = PROJECT_ROOT / '.log4om-cache' / 'launcher-logbook.txt'
        source = args.database or find_logbook(preference)
        if source is None:
            print('No logbook selected.')
            return 0

        python = install_dependencies()
        print('Creating a verified snapshot and starting the interactive reports...', flush=True)
        snapshot = prepare_snapshot(source.expanduser(), PROJECT_ROOT / 'data')
        preference.parent.mkdir(parents=True, exist_ok=True)
        preference.write_text(snapshot['source'], encoding='utf-8')
        start_mcp = args.desktop and preference.with_name('desktop-start-mcp').is_file()
        with desktop_mcp(start_mcp, python, PROJECT_ROOT, snapshot['snapshot']):
            subprocess.run(
                [python, PROJECT_ROOT / 'generate_report.py', '--database', snapshot['snapshot'],
                 '--reference', PROJECT_ROOT / 'DXCC_ENTITIES.csv', '--serve', '--port', '0',
                 '--desktop' if args.desktop else '--open-browser', '--snapshot-source', snapshot['source']],
                check=True,
            )
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError, sqlite3.Error, subprocess.CalledProcessError) as error:
        print(f'Log4OM Analysis setup or report generation failed. {error}', file=sys.stderr)
        return 1

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
