"""Manage the optional MCP process owned by a desktop report session."""

from contextlib import contextmanager
import ctypes
from pathlib import Path
import socket
import subprocess
import time

MCP_PORT = 8766


def _is_listening() -> bool:
    try:
        with socket.create_connection(('127.0.0.1', MCP_PORT), timeout=0.25):
            return True
    except OSError:
        return False


def _start(python: Path, project: Path, snapshot: str) -> subprocess.Popen:
    if _is_listening():
        raise RuntimeError(f'Port {MCP_PORT} is already in use. Close the other MCP server and reopen the app.')

    check = subprocess.run(
        [python, '-c', "from importlib.metadata import version; "
                       "major, minor = version('mcp').split('.')[:2]; "
                       "raise SystemExit(major != '2' or int(minor) < 3)"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if check.returncode:
        print('Installing the optional MCP dependency...', flush=True)
        subprocess.run([python, '-m', 'pip', 'install', '-r', project / 'requirements-mcp.txt'], check=True)

    process = subprocess.Popen(
        [python, project / 'mcp_server.py', '--database', snapshot, '--port', str(MCP_PORT)],
        stdin=subprocess.DEVNULL,
    )
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and process.poll() is None:
            if _is_listening():
                return process
            time.sleep(0.1)
        raise RuntimeError('The local MCP server did not start.')
    except BaseException:
        _stop(process)
        raise


def _stop(process: subprocess.Popen) -> None:
    if process.poll() is None:
        process.terminate()
        process.wait()


@contextmanager
def desktop_mcp(enabled: bool, python: Path, project: Path, snapshot: str):
    process = None
    if enabled:
        try:
            process = _start(python, project, snapshot)
        except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
            ctypes.windll.user32.MessageBoxW(
                None, f'MCP could not start. The reports will still open.\n\n{error}',
                'Log4OM Analysis', 0x30,
            )
    try:
        yield
    finally:
        if process is not None:
            _stop(process)
