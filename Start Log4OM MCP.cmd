@echo off
setlocal
pushd "%~dp0" || goto failed

if exist ".venv\Scripts\python.exe" goto dependencies

for %%V in (3.14 3.13 3.12 3.11 3.10) do (
    py -%%V -c "import venv, ensurepip" >nul 2>&1
    if not errorlevel 1 (
        py -%%V -m venv .venv
        if errorlevel 1 goto failed
        goto dependencies
    )
)

python -c "import sys, venv, ensurepip; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 (
    echo Install Python 3.10 or later from https://www.python.org/downloads/windows/
    echo Enable the Python launcher or add Python to PATH, then run this file again.
    goto failed
)
python -m venv .venv
if errorlevel 1 goto failed

:dependencies
".venv\Scripts\python.exe" -c "from importlib.metadata import version; major, minor = version('mcp').split('.')[:2]; raise SystemExit(major != '2' or int(minor) < 3)" >nul 2>&1
if errorlevel 1 (
    echo Installing the optional Log4OM MCP dependency...
    ".venv\Scripts\python.exe" -m pip install -r requirements-mcp.txt
    if errorlevel 1 goto failed
)

".venv\Scripts\python.exe" "mcp_server.py" %*
if errorlevel 1 goto failed
popd
exit /b 0

:failed
pause
exit /b 1
