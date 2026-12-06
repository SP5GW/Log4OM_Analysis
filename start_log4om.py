"""Set up the local Windows installation and open its first Log4OM report."""

import argparse
import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import venv

from prepare_snapshot import configured_logbook, prepare_snapshot

PROJECT_ROOT = Path(__file__).resolve().parent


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


def choose_logbook() -> Path | None:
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
                title='Choose your Log4OM SQLite logbook or export',
                filetypes=[('SQLite databases', '*.sqlite *.sqlite3 *.db'), ('All files', '*.*')],
            )
        finally:
            root.destroy()
    return Path(selection) if selection else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, help='Use a specific Log4OM SQLite logbook or export')
    args = parser.parse_args()
    try:
        source = args.database
        if source is None:
            try:
                source = configured_logbook()
                if not source.is_file():
                    raise ValueError(f'The configured logbook was not found at {source}')
            except (OSError, ValueError) as error:
                print(error, flush=True)
                source = choose_logbook()
        if source is None:
            print('No logbook selected.')
            return 0

        python = install_dependencies()
        print('Creating a verified snapshot and generating reports...', flush=True)
        snapshot = prepare_snapshot(source.expanduser(), PROJECT_ROOT / 'data')
        output = PROJECT_ROOT / 'output'
        subprocess.run(
            [python, PROJECT_ROOT / 'generate_report.py', '--database', snapshot['snapshot'],
             '--reference', PROJECT_ROOT / 'DXCC_ENTITIES.csv', '--output', output],
            check=True,
        )
    except (OSError, ValueError, sqlite3.Error, subprocess.CalledProcessError) as error:
        print(f'Log4OM Analysis setup or report generation failed. {error}', file=sys.stderr)
        return 1

    report = output / 'performance_report.html'
    print(f'Open the performance report at {report}', flush=True)
    try:
        os.startfile(report)
    except OSError as error:
        print(f'Could not open the report automatically. {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
