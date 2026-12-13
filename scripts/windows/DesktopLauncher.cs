using System;
using System.Diagnostics;
using System.Drawing;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;

internal static class DesktopLauncher
{
    [STAThread]
    private static void Main()
    {
        try
        {
            var folder = AppDomain.CurrentDomain.BaseDirectory;
            bool first;
            using (var instance = new Mutex(true, InstanceName(folder), out first))
            {
                if (!first) return;
                try
                {
                    Application.EnableVisualStyles();
                    Application.SetCompatibleTextRenderingDefault(false);
                    Launch(folder);
                }
                finally { instance.ReleaseMutex(); }
            }
        }
        catch (Exception error)
        {
            MessageBox.Show("Could not start Log4OM Analysis.\r\n\r\n" + error.Message,
                "Log4OM Analysis", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    internal static string InstanceName(string folder)
    {
        using (var hash = SHA256.Create())
            return @"Local\Log4OM-Analysis-" + Convert.ToBase64String(
                hash.ComputeHash(Encoding.UTF8.GetBytes(folder.ToUpperInvariant()))).Replace('/', '_');
    }

    private static void Launch(string folder)
    {
        var start = new ProcessStartInfo(Environment.SystemDirectory + "\\cmd.exe",
            "/d /c \"\"Start Log4OM Analysis.cmd\" --desktop\"") {
            WorkingDirectory = folder,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8,
        };
        start.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
        start.EnvironmentVariables["LOG4OM_DESKTOP"] = "1";
        var log = new StringBuilder();
        bool ready = false;
        string stage = "Starting Log4OM Analysis…";
        DataReceivedEventHandler collect = (sender, eventArgs) =>
        {
            if (eventArgs.Data == null) return;
            lock (log)
            {
                log.AppendLine(eventArgs.Data);
                if (log.Length > 4000) log.Remove(0, log.Length - 4000);
                if (eventArgs.Data == "Log4OM desktop report ready.")
                    ready = true;
                else if (eventArgs.Data.StartsWith("Preparing the local Python environment", StringComparison.Ordinal)
                      || eventArgs.Data.StartsWith("Installing report dependencies", StringComparison.Ordinal)
                      || eventArgs.Data.StartsWith("Installing the optional MCP dependency", StringComparison.Ordinal)
                      || eventArgs.Data.StartsWith("Creating a verified snapshot", StringComparison.Ordinal)
                      || eventArgs.Data.StartsWith("Select a Log4OM logbook", StringComparison.Ordinal))
                    stage = eventArgs.Data;
            }
        };
        Label status;
        using (var popup = StartupDialog(out status))
        using (var process = new Process { StartInfo = start })
        using (var timer = new System.Windows.Forms.Timer { Interval = 125 })
        {
            process.OutputDataReceived += collect;
            process.ErrorDataReceived += collect;
            process.Start();
            process.BeginOutputReadLine();
            process.BeginErrorReadLine();
            timer.Tick += (sender, args) =>
            {
                if (process.HasExited)
                {
                    popup.Close();
                    return;
                }
                lock (log)
                {
                    if (ready && popup.Visible)
                        popup.Hide();
                    else
                        status.Text = stage;
                }
            };
            popup.FormClosing += (sender, args) =>
            {
                if (args.CloseReason == CloseReason.UserClosing && !process.HasExited)
                    args.Cancel = true;
            };
            timer.Start();
            Application.Run(popup);
            process.WaitForExit();
            if (process.ExitCode != 0)
                throw new InvalidOperationException(log.ToString().Trim());
        }
    }

    internal static Form StartupDialog(out Label status)
    {
        var popup = new Form {
            Text = "Log4OM Analysis",
            Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath),
            Font = SystemFonts.MessageBoxFont,
            StartPosition = FormStartPosition.CenterScreen,
            FormBorderStyle = FormBorderStyle.FixedDialog,
            AutoSize = true,
            AutoSizeMode = AutoSizeMode.GrowAndShrink,
            ControlBox = false,
        };
        var layout = new FlowLayoutPanel {
            AutoSize = true, FlowDirection = FlowDirection.TopDown, WrapContents = false, Padding = new Padding(18),
        };
        status = new Label { AutoSize = true, MaximumSize = new Size(384, 0), Text = "Starting Log4OM Analysis…" };
        var progress = new ProgressBar {
            Size = new Size(384, 15), Margin = new Padding(3, 10, 3, 10),
            Style = ProgressBarStyle.Marquee, MarqueeAnimationSpeed = 30,
        };
        var hint = new Label {
            AutoSize = true, MaximumSize = new Size(384, 0),
            Text = "The first launch may take a few minutes while dependencies install.",
        };
        layout.Controls.Add(status);
        layout.Controls.Add(progress);
        layout.Controls.Add(hint);
        popup.Controls.Add(layout);
        return popup;
    }
}
