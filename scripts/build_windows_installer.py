"""Build the per-user Windows desktop installer with the .NET Framework compiler."""

import os
from pathlib import Path
import subprocess
import tempfile

from build_windows_release import PROJECT_ROOT, main as build_release


def main() -> None:
    framework = Path(os.environ['WINDIR']) / 'Microsoft.NET' / 'Framework' / 'v4.0.30319'
    compiler = framework / 'csc.exe'
    if not compiler.is_file():
        raise FileNotFoundError(f'.NET Framework C# compiler not found at {compiler}')
    build_release()
    dist = PROJECT_ROOT / 'dist'
    sources = PROJECT_ROOT / 'scripts' / 'windows'
    cache = PROJECT_ROOT / '.log4om-cache'
    cache.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='installer-', dir=cache) as directory:
        build = Path(directory)
        desktop = build / 'Log4OM Analysis.exe'
        setup = build / 'Log4OM-Analysis-Setup.exe'
        command = [compiler, '/nologo', '/target:winexe', '/optimize+', '/reference:System.Windows.Forms.dll',
                   '/reference:System.Drawing.dll',
                   f'/win32icon:{sources / "Log4OM.ico"}']
        subprocess.run([*command, f'/out:{desktop}', sources / 'DesktopLauncher.cs'], check=True)
        subprocess.run([*command, '/reference:System.IO.Compression.dll', '/reference:Microsoft.CSharp.dll',
                        f'/out:{setup}', f'/resource:{desktop},desktop.exe',
                        f'/resource:{sources / "Uninstall.ps1"},uninstall.ps1',
                        f'/resource:{dist / "Log4OM-Analysis-Windows.zip"},application.zip',
                        sources / 'Setup.cs'], check=True)
        target = dist / setup.name
        setup.replace(target)
    print(target)


if __name__ == '__main__':
    main()
