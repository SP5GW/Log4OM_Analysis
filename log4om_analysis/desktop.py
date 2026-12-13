"""Host the interactive reports in a dedicated Microsoft Edge window."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def serve_desktop(server, url: str, cache: Path) -> None:
    edge = shutil.which('msedge.exe')
    if edge is None:
        for variable in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA'):
            if location := os.environ.get(variable):
                candidate = Path(location) / 'Microsoft' / 'Edge' / 'Application' / 'msedge.exe'
                if candidate.is_file():
                    edge = str(candidate)
                    break
    if edge is None:
        raise FileNotFoundError('Microsoft Edge is required to open the desktop report window.')

    with tempfile.TemporaryDirectory(prefix='desktop-', dir=cache, ignore_cleanup_errors=True) as profile:
        window = subprocess.Popen(
            [edge, f'--app={url}', f'--user-data-dir={profile}', '--no-first-run',
             '--disable-background-mode'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            server.timeout = 0.4
            server.desktop_exit_requested = False
            while not server.desktop_exit_requested and window.poll() is None:
                server.handle_request()
            if not server.desktop_exit_requested and window.returncode:
                raise RuntimeError(f'The Microsoft Edge report window exited with code {window.returncode}.')
        finally:
            if window.poll() is None:
                window.terminate()
                window.wait()
