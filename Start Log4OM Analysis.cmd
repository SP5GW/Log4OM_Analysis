@echo off
setlocal
pushd "%~dp0" || goto failed

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
    if not errorlevel 1 goto existing
)

for %%V in (3.14 3.13 3.12 3.11 3.10) do (
    py -%%V -c "import venv, ensurepip" >nul 2>&1
    if not errorlevel 1 (
        py -%%V -m log4om_analysis.launcher %*
        goto finished
    )
)

python -c "import sys, venv, ensurepip; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 (
    echo Install Python 3.10 or later from https://www.python.org/downloads/windows/
    echo Enable the Python launcher or add Python to PATH, then run this file again.
    goto failed
)
python -m log4om_analysis.launcher %*
goto finished

:existing
".venv\Scripts\python.exe" -m log4om_analysis.launcher %*

:finished
if errorlevel 1 goto failed
popd
exit /b 0

:failed
if not defined LOG4OM_DESKTOP pause
exit /b 1
