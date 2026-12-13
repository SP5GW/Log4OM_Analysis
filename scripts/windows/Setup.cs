using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using System.Windows.Forms;
using Microsoft.Win32;

internal static class Setup
{
    private const string Product = "Log4OM Analysis";
    private const string Launcher = Product + ".exe";
    private const string Uninstaller = "Uninstall-Log4OM.ps1";
    private const string UninstallKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\Log4OM Analysis";
    private static readonly string PowerShell = Path.Combine(
        Environment.SystemDirectory, @"WindowsPowerShell\v1.0\powershell.exe");

    [STAThread]
    private static void Main()
    {
        var defaultFolder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), Product);
        try
        {
            string existingFolder = null;
            using (var registration = Registry.CurrentUser.OpenSubKey(UninstallKey))
                if (registration != null)
                    existingFolder = registration.GetValue("InstallLocation") as string;
            var target = existingFolder ?? defaultFolder;
            var desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
            var shortcut = Path.Combine(desktop, Product + ".lnk");
            var executable = Path.Combine(target, Launcher);
            var preference = Path.Combine(target, ".log4om-cache", "desktop-start-mcp");
            bool desktopIcon;
            bool startMcp;
            bool desktopShortcutSelected = existingFolder == null || IsAppShortcut(shortcut, executable);
            var choice = ChooseOptions(ref target, existingFolder != null, desktopShortcutSelected,
                                       File.Exists(preference), out desktopIcon, out startMcp);
            if (choice == DialogResult.Abort)
            {
                StartUninstall(existingFolder);
                return;
            }
            if (choice != DialogResult.OK)
                return;

            target = ValidateTarget(target, existingFolder, defaultFolder);
            executable = Path.Combine(target, Launcher);
            preference = Path.Combine(target, ".log4om-cache", "desktop-start-mcp");
            var installedFiles = InstallFiles(target);
            SaveOptions(shortcut, executable, target, preference, desktopIcon, startMcp);
            var programs = Environment.GetFolderPath(Environment.SpecialFolder.Programs);
            var folder = Path.Combine(programs, Product);
            Directory.CreateDirectory(folder);
            CreateShortcut(folder, Product, Path.Combine(target, Launcher), target);
            CreateShortcut(folder, "Log4OM MCP", Path.Combine(target, "Start Log4OM MCP.cmd"), target);
            RegisterUninstall(target, installedFiles);
            MessageBox.Show("Installation complete. Open Log4OM Analysis from the Start menu.",
                Product + " Setup", MessageBoxButtons.OK, MessageBoxIcon.Information);
        }
        catch (Exception error)
        {
            MessageBox.Show("Installation failed.\r\n\r\n" + error.Message,
                Product + " Setup", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    private static DialogResult ChooseOptions(ref string target, bool updating, bool existingDesktopIcon,
                                              bool existingMcp, out bool desktopIcon, out bool startMcp)
    {
        using (var form = new Form())
        {
            form.Text = Product + " Setup";
            form.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            form.Font = SystemFonts.MessageBoxFont;
            form.AutoSize = true;
            form.AutoSizeMode = AutoSizeMode.GrowAndShrink;
            form.FormBorderStyle = FormBorderStyle.FixedDialog;
            form.StartPosition = FormStartPosition.CenterScreen;
            form.MinimizeBox = false;
            form.MaximizeBox = false;
            var options = new FlowLayoutPanel {
                AutoSize = true, FlowDirection = FlowDirection.TopDown, WrapContents = false,
                Padding = new Padding(18)
            };
            options.Controls.Add(new Label {
                AutoSize = true, MaximumSize = new Size(380, 0), Margin = new Padding(3, 3, 3, 12),
                Text = "Install Log4OM Analysis for your Windows account. Close any running " +
                       "Log4OM Analysis windows before updating. The app uses Microsoft Edge and Python 3.10 or later."
            });
            options.Controls.Add(new Label { AutoSize = true, Text = "Installation folder" });
            var folderOptions = new FlowLayoutPanel { AutoSize = true, WrapContents = false, Margin = new Padding(0, 0, 0, 10) };
            var path = new TextBox { Width = 295, Text = target, ReadOnly = updating };
            var browse = new Button { AutoSize = true, Text = "Browse…", Enabled = !updating };
            browse.Click += (sender, args) =>
            {
                using (var picker = new FolderBrowserDialog())
                {
                    picker.Description = "Choose or create a folder for Log4OM Analysis.";
                    picker.SelectedPath = path.Text;
                    if (picker.ShowDialog(form) == DialogResult.OK)
                        path.Text = picker.SelectedPath;
                }
            };
            folderOptions.Controls.Add(path);
            folderOptions.Controls.Add(browse);
            options.Controls.Add(folderOptions);
            if (updating)
                options.Controls.Add(new Label { AutoSize = true, Text = "Uninstall first to change the installation folder." });
            var shortcut = new CheckBox { AutoSize = true, Text = "Add a desktop shortcut", Checked = existingDesktopIcon };
            var mcp = new CheckBox { AutoSize = true, Text = "Start the MCP server with the desktop app", Checked = existingMcp };
            options.Controls.Add(shortcut);
            options.Controls.Add(mcp);
            var buttons = new FlowLayoutPanel { AutoSize = true, Margin = new Padding(0, 10, 0, 0) };
            var install = new Button { Text = "Install", DialogResult = DialogResult.OK, AutoSize = true };
            var uninstall = new Button {
                Text = "Uninstall", DialogResult = DialogResult.Abort, AutoSize = true, Enabled = updating
            };
            var cancel = new Button { Text = "Cancel", DialogResult = DialogResult.Cancel, AutoSize = true };
            buttons.Controls.Add(install);
            buttons.Controls.Add(uninstall);
            buttons.Controls.Add(cancel);
            options.Controls.Add(buttons);
            form.Controls.Add(options);
            form.AcceptButton = install;
            form.CancelButton = cancel;
            var choice = form.ShowDialog();
            target = path.Text;
            desktopIcon = shortcut.Checked;
            startMcp = mcp.Checked;
            return choice;
        }
    }

    internal static string ValidateTarget(string path, string existingFolder, string defaultFolder)
    {
        path = path.Trim();
        if (path.Length < 3 || path[1] != ':' || (path[2] != '\\' && path[2] != '/'))
            throw new InvalidOperationException("Choose a folder on a local drive.");
        var target = Path.GetFullPath(path).TrimEnd(Path.DirectorySeparatorChar);
        if (target.Length <= 2)
            throw new InvalidOperationException("Choose a folder rather than the root of a drive.");
        for (var directory = new DirectoryInfo(target); directory != null; directory = directory.Parent)
            if (directory.Exists && (directory.Attributes & FileAttributes.ReparsePoint) != 0)
                throw new InvalidOperationException("Choose a folder that does not use a directory link.");
        if (existingFolder != null && !string.Equals(target, existingFolder, StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("Uninstall first to change the installation folder.");
        bool legacy = string.Equals(target, defaultFolder, StringComparison.OrdinalIgnoreCase)
            && File.Exists(Path.Combine(target, Launcher))
            && File.Exists(Path.Combine(target, "Start Log4OM Analysis.cmd"));
        if (existingFolder == null && !legacy && Directory.Exists(target))
        {
            var retained = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { "data", "output", ".log4om-cache" };
            foreach (var entry in Directory.EnumerateFileSystemEntries(target))
                if (!Directory.Exists(entry) || !retained.Contains(Path.GetFileName(entry)))
                    throw new InvalidOperationException("Choose an empty application folder or the folder from a previous Log4OM uninstall.");
        }
        return target;
    }

    internal static string UninstallArguments(string target)
    {
        var command = "$folder = '" + target.Replace("'", "''") + "'; " +
            "& ([scriptblock]::Create([IO.File]::ReadAllText([IO.Path]::Combine($folder, '" + Uninstaller +
            "')))) -InstallRoot $folder";
        return "-NoProfile -WindowStyle Hidden -EncodedCommand " + Convert.ToBase64String(Encoding.Unicode.GetBytes(command));
    }

    private static void StartUninstall(string target)
    {
        WriteUninstaller(target);
        var start = new ProcessStartInfo(PowerShell, UninstallArguments(target)) {
            UseShellExecute = false, CreateNoWindow = true
        };
        using (Process.Start(start)) { }
    }

    private static void RegisterUninstall(string target, List<string> files)
    {
        using (var registration = Registry.CurrentUser.CreateSubKey(UninstallKey))
        {
            var previous = registration.GetValue("InstalledFiles") as string[];
            if (previous != null)
            {
                var combined = new HashSet<string>(previous, StringComparer.OrdinalIgnoreCase);
                combined.UnionWith(files);
                files = new List<string>(combined);
            }
            registration.SetValue("DisplayName", Product);
            registration.SetValue("InstallLocation", target);
            registration.SetValue("DisplayIcon", "\"" + Path.Combine(target, Launcher) + "\",0");
            registration.SetValue("UninstallString", "\"" + PowerShell + "\" " + UninstallArguments(target));
            registration.SetValue("InstalledFiles", files.ToArray(), RegistryValueKind.MultiString);
            registration.SetValue("NoModify", 1, RegistryValueKind.DWord);
            registration.SetValue("NoRepair", 1, RegistryValueKind.DWord);
        }
    }

    private static bool IsAppShortcut(string path, string executable)
    {
        if (!File.Exists(path)) return false;
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic shortcut = shell.CreateShortcut(path);
        return string.Equals((string)shortcut.TargetPath, executable, StringComparison.OrdinalIgnoreCase);
    }

    internal static void SaveOptions(string shortcut, string executable, string target,
                                     string preference, bool desktopIcon, bool startMcp)
    {
        bool ownedShortcut = IsAppShortcut(shortcut, executable);
        if (desktopIcon && (!File.Exists(shortcut) || ownedShortcut))
            CreateShortcut(Path.GetDirectoryName(shortcut), Product, executable, target);
        else if (!desktopIcon && ownedShortcut)
            File.Delete(shortcut);
        else if (desktopIcon)
            MessageBox.Show("A different shortcut already uses the name Log4OM Analysis on your desktop.",
                Product + " Setup", MessageBoxButtons.OK, MessageBoxIcon.Warning);

        if (startMcp)
        {
            EnsureUnlinked(preference);
            Directory.CreateDirectory(Path.GetDirectoryName(preference));
            File.WriteAllText(preference, "enabled");
        }
        else if (File.Exists(preference))
            File.Delete(preference);
    }

    internal static List<string> InstallFiles(string target)
    {
        Directory.CreateDirectory(target);
        var prefix = Path.GetFullPath(target).TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
        var assembly = Assembly.GetExecutingAssembly();
        var files = new List<string> { Launcher, Uninstaller };
        EnsureUnlinked(Path.Combine(target, Launcher));
        using (var input = assembly.GetManifestResourceStream("desktop.exe"))
        using (var output = File.Create(Path.Combine(target, Launcher)))
            input.CopyTo(output);
        WriteUninstaller(target);

        using (var input = assembly.GetManifestResourceStream("application.zip"))
        using (var zip = new ZipArchive(input, ZipArchiveMode.Read))
        {
            const string zipRoot = "Log4OM-Analysis/";
            foreach (var entry in zip.Entries)
            {
                if (!entry.FullName.StartsWith(zipRoot, StringComparison.Ordinal) || entry.Name.Length == 0)
                    continue;
                var name = entry.FullName.Substring(zipRoot.Length);
                var path = Path.GetFullPath(Path.Combine(target, name));
                if (!path.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Invalid package path: " + name);
                EnsureUnlinked(path);
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                using (var source = entry.Open())
                using (var destination = File.Create(path))
                    source.CopyTo(destination);
                files.Add(name);
            }
        }
        return files;
    }

    private static void WriteUninstaller(string target)
    {
        var file = Path.Combine(target, Uninstaller);
        EnsureUnlinked(file);
        using (var input = Assembly.GetExecutingAssembly().GetManifestResourceStream("uninstall.ps1"))
        using (var output = File.Create(file))
            input.CopyTo(output);
    }

    private static void EnsureUnlinked(string file)
    {
        if (File.Exists(file) && (File.GetAttributes(file) & FileAttributes.ReparsePoint) != 0)
            throw new InvalidOperationException("Cannot overwrite a linked file: " + file);
        for (var directory = new DirectoryInfo(Path.GetDirectoryName(file)); directory != null; directory = directory.Parent)
            if (directory.Exists && (directory.Attributes & FileAttributes.ReparsePoint) != 0)
                throw new InvalidOperationException("Cannot install through a linked folder: " + directory.FullName);
    }

    private static void CreateShortcut(string folder, string name, string target, string workingDirectory)
    {
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic shortcut = shell.CreateShortcut(Path.Combine(folder, name + ".lnk"));
        shortcut.TargetPath = target;
        shortcut.WorkingDirectory = workingDirectory;
        if (string.Equals(Path.GetExtension(target), ".exe", StringComparison.OrdinalIgnoreCase))
            shortcut.IconLocation = target + ",0";
        shortcut.Save();
    }
}
