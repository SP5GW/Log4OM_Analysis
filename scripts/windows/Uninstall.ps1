param(
    [string]$InstallRoot,
    [Collections.Concurrent.ConcurrentQueue[string]]$Progress
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$uninstallKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Log4OM Analysis'

function Get-InstalledPath([string]$Root, [string]$Relative) {
    if ([IO.Path]::IsPathRooted($Relative) -or $Relative.Contains(':')) {
        throw "Invalid installed file path: $Relative"
    }
    $prefix = $Root + [IO.Path]::DirectorySeparatorChar
    $path = [IO.Path]::GetFullPath([IO.Path]::Combine($Root, $Relative))
    if (!$path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Invalid installed file path: $Relative"
    }
    $directory = [IO.DirectoryInfo]::new([IO.Path]::GetDirectoryName($path))
    while ($null -ne $directory) {
        if ($directory.Exists -and ($directory.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Cannot uninstall through a linked folder: $($directory.FullName)"
        }
        $directory = $directory.Parent
    }
    return $path
}

function Remove-DisposableTree([string]$Path) {
    if (![IO.Directory]::Exists($Path)) { return }
    $attributes = [IO.File]::GetAttributes($Path)
    if (!($attributes -band [IO.FileAttributes]::ReparsePoint)) {
        foreach ($entry in [IO.Directory]::GetFileSystemEntries($Path)) {
            if ([IO.File]::GetAttributes($entry) -band [IO.FileAttributes]::Directory) {
                Remove-DisposableTree $entry
            } else {
                Remove-Item -LiteralPath $entry -Force
            }
        }
    }
    [IO.Directory]::Delete($Path, $false)
}

function Remove-InstalledFiles([string]$Root, [string[]]$Files, [Collections.Concurrent.ConcurrentQueue[string]]$Status) {
    $directories = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    [void]$directories.Add($Root)
    $prefix = $Root + [IO.Path]::DirectorySeparatorChar
    $paths = foreach ($name in $Files) {
        $file = Get-InstalledPath $Root $name
        if (($file.Substring($prefix.Length) -split '[/\\]', 2)[0] -in @('data', 'output', '.log4om-cache', '.venv')) {
            throw "Invalid installed file path: $name"
        }
        $file
    }
    if ($null -ne $Status) { $Status.Enqueue('Removing application files...') }
    foreach ($file in $paths) {
        $parent = [IO.Path]::GetDirectoryName($file)
        while ($parent.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
            [void]$directories.Add($parent)
            $parent = [IO.Path]::GetDirectoryName($parent)
        }
        if ([IO.File]::Exists($file)) { Remove-Item -LiteralPath $file -Force }
    }
    if ($null -ne $Status) { $Status.Enqueue('Removing the private Python environment...') }
    Remove-DisposableTree (Get-InstalledPath $Root '.venv')
    foreach ($directory in ($directories | Sort-Object Length -Descending)) {
        Remove-DisposableTree ([IO.Path]::Combine($directory, '__pycache__'))
        if ($directory -ne $Root -and [IO.Directory]::Exists($directory) -and
            [IO.Directory]::GetFileSystemEntries($directory).Count -eq 0) {
            [IO.Directory]::Delete($directory, $false)
        }
    }
}

function Remove-OwnedShortcut([string]$Path, [string]$Executable, $Shell) {
    if ([IO.File]::Exists($Path) -and $Shell.CreateShortcut($Path).TargetPath -eq $Executable) {
        Remove-Item -LiteralPath $Path
    }
}

function Get-RegisteredInstall([string]$Root) {
    $entry = Get-ItemProperty -LiteralPath $uninstallKey
    if ($Root.Length -le 2 -or $Root -ne $entry.InstallLocation -or !$entry.InstalledFiles) {
        throw 'The folder does not match the registered Log4OM Analysis installation.'
    }
    return $entry
}

function Invoke-InstalledUninstall([string]$Root, [Collections.Concurrent.ConcurrentQueue[string]]$Status) {
    $Status.Enqueue('Checking that Log4OM Analysis is closed...')
    $entry = Get-RegisteredInstall $Root
    $launcher = Get-InstalledPath $Root 'Log4OM Analysis.exe'
    $python = Get-InstalledPath $Root '.venv\Scripts\python.exe'
    foreach ($file in @($launcher, $python)) {
        if ([IO.File]::Exists($file)) {
            try { [IO.File]::Open($file, 'Open', 'ReadWrite', 'None').Dispose() }
            catch { throw 'Close Log4OM Analysis and Log4OM MCP, then try uninstalling again.' }
        }
    }
    $uninstaller = Get-InstalledPath $Root 'Uninstall-Log4OM.ps1'
    Remove-InstalledFiles $Root @($entry.InstalledFiles | Where-Object { $_ -ne 'Uninstall-Log4OM.ps1' }) $Status
    $Status.Enqueue('Removing desktop and Start menu shortcuts...')
    $shell = New-Object -ComObject WScript.Shell
    $desktop = [Environment]::GetFolderPath('DesktopDirectory')
    $programs = [IO.Path]::Combine([Environment]::GetFolderPath('Programs'), 'Log4OM Analysis')
    Remove-OwnedShortcut ([IO.Path]::Combine($desktop, 'Log4OM Analysis.lnk')) $launcher $shell
    Remove-OwnedShortcut ([IO.Path]::Combine($programs, 'Log4OM Analysis.lnk')) $launcher $shell
    Remove-OwnedShortcut ([IO.Path]::Combine($programs, 'Log4OM MCP.lnk')) ([IO.Path]::Combine($Root, 'Start Log4OM MCP.cmd')) $shell
    if ([IO.Directory]::Exists($programs) -and [IO.Directory]::GetFileSystemEntries($programs).Count -eq 0) {
        [IO.Directory]::Delete($programs, $false)
    }
    $Status.Enqueue('Finishing uninstall...')
    Remove-Item -LiteralPath $uninstallKey
    Remove-Item -LiteralPath $uninstaller
    if ([IO.Directory]::GetFileSystemEntries($Root).Count -eq 0) { [IO.Directory]::Delete($Root, $false) }
}

function New-UninstallProgressDialog([string]$Root) {
    $form = [Windows.Forms.Form]::new()
    $form.Text = 'Uninstalling Log4OM Analysis'
    $form.Font = [Drawing.SystemFonts]::MessageBoxFont
    $form.StartPosition = 'CenterScreen'
    $form.FormBorderStyle = 'FixedDialog'
    $form.AutoSize = $true
    $form.AutoSizeMode = 'GrowAndShrink'
    $form.ControlBox = $false
    $launcher = Get-InstalledPath $Root 'Log4OM Analysis.exe'
    if ([IO.File]::Exists($launcher)) { $form.Icon = [Drawing.Icon]::ExtractAssociatedIcon($launcher) }
    $layout = [Windows.Forms.FlowLayoutPanel]::new()
    $layout.AutoSize = $true
    $layout.FlowDirection = 'TopDown'
    $layout.WrapContents = $false
    $layout.Padding = [Windows.Forms.Padding]::new(18)
    $status = [Windows.Forms.Label]::new()
    $status.AutoSize = $true
    $status.Text = 'Preparing to uninstall...'
    $bar = [Windows.Forms.ProgressBar]::new()
    $bar.Size = [Drawing.Size]::new(384, 15)
    $bar.Margin = [Windows.Forms.Padding]::new(3, 10, 3, 10)
    $bar.Style = 'Marquee'
    $bar.MarqueeAnimationSpeed = 30
    $hint = [Windows.Forms.Label]::new()
    $hint.AutoSize = $true
    $hint.Text = 'Your snapshots, saved reports, and settings will be kept.'
    $layout.Controls.AddRange(@($status, $bar, $hint))
    $form.Controls.Add($layout)
    return @{ Form = $form; Status = $status }
}

function Show-UninstallProgress([string]$Root, [string]$Source) {
    $popup = New-UninstallProgressDialog $Root
    $form = $popup.Form
    $status = $popup.Status
    $queue = [Collections.Concurrent.ConcurrentQueue[string]]::new()
    $worker = [PowerShell]::Create()
    $timer = [Windows.Forms.Timer]::new()
    try {
        [void]$worker.AddScript($Source).AddArgument($Root).AddArgument($queue)
        $pending = $worker.BeginInvoke()
        $timer.Interval = 125
        $timer.Add_Tick({
            $message = ''
            while ($queue.TryDequeue([ref]$message)) { $status.Text = $message }
            if ($pending.IsCompleted) {
                $timer.Stop()
                $form.Close()
            }
        }.GetNewClosure())
        $form.Add_FormClosing({
            param($sender, $eventArgs)
            if ($eventArgs.CloseReason -eq 'UserClosing' -and !$pending.IsCompleted) {
                $eventArgs.Cancel = $true
            }
        }.GetNewClosure())
        $timer.Start()
        [void]$form.ShowDialog()
        [void]$worker.EndInvoke($pending)
    } finally {
        $timer.Dispose()
        $form.Dispose()
        $worker.Dispose()
    }
}

if ($null -ne $Progress) {
    Invoke-InstalledUninstall $InstallRoot $Progress
} elseif ($MyInvocation.InvocationName -ne '.') {
    Add-Type -AssemblyName System.Windows.Forms
    [Windows.Forms.Application]::EnableVisualStyles()
    try {
        $root = [IO.Path]::GetFullPath($InstallRoot).TrimEnd([IO.Path]::DirectorySeparatorChar)
        [void](Get-RegisteredInstall $root)
        $confirmation = [Windows.Forms.MessageBox]::Show(
            "Uninstall Log4OM Analysis? Close the app and any Log4OM MCP window first.`r`n`r`n" +
            'Logbook snapshots, exported reports, and settings will be kept.',
            'Log4OM Analysis Uninstall', 'OKCancel', 'Question')
        if ($confirmation -ne [Windows.Forms.DialogResult]::OK) { return }
        $source = [IO.File]::ReadAllText((Get-InstalledPath $root 'Uninstall-Log4OM.ps1'))
        Show-UninstallProgress $root $source
        [void][Windows.Forms.MessageBox]::Show('Log4OM Analysis was uninstalled.', 'Log4OM Analysis')
    } catch {
        [void][Windows.Forms.MessageBox]::Show($_.Exception.GetBaseException().Message, 'Log4OM Analysis Uninstall', 'OK', 'Error')
    }
}
