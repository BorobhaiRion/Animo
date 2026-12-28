// Manim-Claw-Setup.exe: copies the app, gets Python and Manim, and makes shortcuts. The same program removes the app again.
// It is compiled by the C# compiler that is part of Windows (tools/build_installer.py), so nobody has to install anything to build it.
// No administrator rights: everything goes into the user's own folders and the user's own part of the registry.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Manim-Claw Setup")]
[assembly: AssemblyProduct("Manim-Claw")]

static class Work
{
    public const string Name = "Manim-Claw", Remover = "Uninstall Manim-Claw.exe", List = "installed-files.txt";
    const string Key = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\Manim-Claw";
    const long Needed = 6L * 1000 * 1000 * 1000;

    public static string UsualPlace { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Programs\" + Name); } }

    public static string InstalledPlace()
    {
        using (RegistryKey key = Registry.CurrentUser.OpenSubKey(Key)) { return key == null ? null : key.GetValue("InstallLocation") as string; }
    }

    /// <summary>A folder with other things in it is never used itself. The app then gets its own folder in there.</summary>
    public static string OwnFolder(string chosen)
    {
        chosen = Path.GetFullPath(chosen);
        bool mine = File.Exists(Path.Combine(chosen, List)), empty = !Directory.Exists(chosen) || !Directory.EnumerateFileSystemEntries(chosen).Any();
        return mine || (empty && Path.GetFileName(chosen).Length > 0) ? chosen : Path.Combine(chosen, Name);
    }

    /// <summary>Null if everything is fine, or what the user has to do.</summary>
    public static string Problem(string home)
    {
        if (home.Length > 95) return "This folder is too deep inside other folders. Choose a shorter one.";
        if (Directory.Exists(home) && Directory.EnumerateFileSystemEntries(home).Any() && !File.Exists(Path.Combine(home, List))) return "There is already something else in " + home + ". Choose another folder.";
        if (IsOpen(home)) return "Manim-Claw is open. Close it first, then press the button again.";
        var drive = new DriveInfo(Path.GetPathRoot(home));
        if (!Directory.Exists(Path.Combine(home, ".runtime")) && drive.AvailableFreeSpace < Needed) return "There is too little space on " + drive.Name + " Manim-Claw needs 6 GB with the AI.";
        return null;
    }

    public static bool IsOpen(string home)
    {
        string python = Path.Combine(home, @".runtime\python\pythonw.exe");
        if (!File.Exists(python)) return false;
        try { using (File.Open(python, FileMode.Open, FileAccess.ReadWrite, FileShare.None)) { } return false; }  // a program that runs cannot be opened for writing
        catch (IOException) { return true; }
        catch (UnauthorizedAccessException) { return true; }
    }

    static bool Inside(string home, string file)
    {
        return Path.GetFullPath(file).StartsWith(Path.GetFullPath(home).TrimEnd('\\') + "\\", StringComparison.OrdinalIgnoreCase);
    }

    static void RemoveListed(string home)
    {
        string list = Path.Combine(home, List);
        if (!File.Exists(list)) return;
        string[] files = File.ReadAllLines(list);
        foreach (string file in files.Select(f => Path.Combine(home, f)).Where(f => Inside(home, f) && File.Exists(f))) File.Delete(file);
        var folders = files.Select(f => Path.GetDirectoryName(f)).Where(f => !string.IsNullOrEmpty(f)).ToList();
        foreach (string folder in folders.SelectMany(Above).Distinct().OrderByDescending(f => f.Length).Select(f => Path.Combine(home, f)))
        {
            string cache = Path.Combine(folder, "__pycache__");
            if (Directory.Exists(cache)) Directory.Delete(cache, true);
            if (Directory.Exists(folder) && !Directory.EnumerateFileSystemEntries(folder).Any()) Directory.Delete(folder);
        }
    }

    static IEnumerable<string> Above(string folder)
    {
        for (; !string.IsNullOrEmpty(folder); folder = Path.GetDirectoryName(folder)) yield return folder;
    }

    /// <summary>Copies the app. An older version is replaced, and the AI, the settings and what the app has learned stay.</summary>
    public static void Copy(string home)
    {
        Directory.CreateDirectory(home);
        RemoveListed(home);
        var written = new List<string> { Remover, List };
        using (Stream packed = Assembly.GetExecutingAssembly().GetManifestResourceStream("app.zip"))
        using (var zip = new ZipArchive(packed, ZipArchiveMode.Read))
            foreach (ZipArchiveEntry entry in zip.Entries.Where(e => !e.FullName.EndsWith("/")))
            {
                string name = entry.FullName.Replace('/', '\\'), target = Path.Combine(home, name);
                if (!Inside(home, target)) throw new InvalidDataException("A file in the setup has a wrong name.");
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                entry.ExtractToFile(target, true);
                written.Add(name);
            }
        string self = Assembly.GetExecutingAssembly().Location;
        File.Copy(self, Path.Combine(home, Remover), true);
        File.WriteAllLines(Path.Combine(home, List), written);
    }

    /// <summary>Python, Manim and the program that runs the AI. What it says is shown in the window.</summary>
    public static bool GetParts(string home, Action<string> say)
    {
        if (Start.IsReady(home)) return true;
        var start = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, "cmd.exe"), "/d /c tools\\first-start.cmd") { WorkingDirectory = home, UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true };
        start.EnvironmentVariables["CLAW_TEST"] = "1";  // it does not wait for a key
        using (var process = new Process { StartInfo = start })
        {
            process.OutputDataReceived += (s, e) => { if (e.Data != null && e.Data.Trim().StartsWith("Step ")) say(e.Data.Trim()); };
            process.ErrorDataReceived += (s, e) => { };
            process.Start();
            process.BeginOutputReadLine();
            process.BeginErrorReadLine();
            process.WaitForExit();
        }
        return Start.IsReady(home);
    }

    static string Link(Environment.SpecialFolder folder) { return Path.Combine(Environment.GetFolderPath(folder), Name + ".lnk"); }

    public static void Register(string home, bool desktop)
    {
        foreach (var folder in new[] { Environment.SpecialFolder.Programs, Environment.SpecialFolder.DesktopDirectory })
        {
            if (folder == Environment.SpecialFolder.DesktopDirectory && !desktop) continue;
            dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            dynamic link = shell.CreateShortcut(Link(folder));
            link.TargetPath = Path.Combine(home, Name + ".exe");
            link.WorkingDirectory = home;
            link.Description = "Make animations from your ideas";
            link.Save();
        }
        using (RegistryKey key = Registry.CurrentUser.CreateSubKey(Key))
        {
            string remover = "\"" + Path.Combine(home, Remover) + "\" /remove";
            key.SetValue("DisplayName", Name);
            key.SetValue("DisplayVersion", FileVersionInfo.GetVersionInfo(Assembly.GetExecutingAssembly().Location).ProductVersion);
            key.SetValue("DisplayIcon", Path.Combine(home, Name + ".exe"));
            key.SetValue("Publisher", "Manim-Claw, open source");
            key.SetValue("InstallLocation", home);
            key.SetValue("UninstallString", remover);
            key.SetValue("NoModify", 1, RegistryValueKind.DWord);
            key.SetValue("NoRepair", 1, RegistryValueKind.DWord);
        }
    }

    /// <summary>Only what the setup and the app made. Something else in the folder stays, and so do the videos.</summary>
    public static void Remove(string home)
    {
        RemoveListed(home);
        string runtime = Path.Combine(home, ".runtime");
        if (Directory.Exists(runtime)) Directory.Delete(runtime, true);
        foreach (var folder in new[] { Environment.SpecialFolder.Programs, Environment.SpecialFolder.DesktopDirectory })
            if (File.Exists(Link(folder)) && PointsTo(Link(folder), home)) File.Delete(Link(folder));
        if (string.Equals(InstalledPlace(), home, StringComparison.OrdinalIgnoreCase)) Registry.CurrentUser.DeleteSubKeyTree(Key, false);
        if (Directory.Exists(home) && !Directory.EnumerateFileSystemEntries(home).Any()) Directory.Delete(home);
    }

    static bool PointsTo(string link, string home)
    {
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        return Inside(home, (string)shell.CreateShortcut(link).TargetPath);
    }
}

class Window : Form
{
    static readonly Color Ink = Color.FromArgb(0x11, 0x11, 0x13), Soft = Color.FromArgb(0x55, 0x55, 0x5d), Go = Color.FromArgb(0x11, 0x11, 0x13);
    readonly Label title = new Label(), text = new Label();
    readonly TextBox place = new TextBox();
    readonly Button choose = new Button(), go = new Button();
    readonly CheckBox desktop = new CheckBox();
    readonly ProgressBar bar = new ProgressBar();
    readonly bool removing;
    string home;
    bool busy, done;

    public Window(string home, bool removing)
    {
        this.home = home;
        this.removing = removing;
        Text = removing ? "Remove Manim-Claw" : "Manim-Claw Setup";
        Icon = Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location);
        AutoScaleMode = AutoScaleMode.None;  // done below, for all sizes at once
        Font = new Font("Segoe UI", 10);
        BackColor = Color.White;
        ForeColor = Ink;
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size(520, 300);
        title.SetBounds(32, 26, 456, 40);
        title.Font = new Font("Segoe UI Semibold", 18);
        text.SetBounds(34, 72, 452, 70);
        text.ForeColor = Soft;
        place.SetBounds(36, 148, 350, 28);
        place.AccessibleName = "Folder";
        choose.SetBounds(396, 146, 92, 32);
        choose.Text = "Change";
        choose.Click += (s, e) => { using (var box = new FolderBrowserDialog { Description = "Where should Manim-Claw be?" }) if (box.ShowDialog(this) == DialogResult.OK) place.Text = Work.OwnFolder(box.SelectedPath); };
        desktop.SetBounds(36, 188, 400, 28);
        desktop.Text = "Put it on the desktop too";
        desktop.Checked = true;
        bar.SetBounds(36, 154, 452, 12);
        bar.Style = ProgressBarStyle.Marquee;
        bar.Visible = false;
        go.SetBounds(338, 238, 150, 38);
        go.FlatStyle = FlatStyle.Flat;
        go.FlatAppearance.BorderSize = 0;
        go.BackColor = Go;
        go.ForeColor = Color.White;
        go.Font = new Font("Segoe UI Semibold", 10.5f);
        go.Click += (s, e) => Begin();
        AcceptButton = go;
        Controls.AddRange(new Control[] { title, text, place, choose, desktop, bar, go });
        bool update = !removing && File.Exists(Path.Combine(home, Work.List));
        title.Text = removing ? "Remove Manim-Claw?" : update ? "Update Manim-Claw" : "Install Manim-Claw";
        text.Text = removing ? "This removes the app, the AI and what the app has learned from you. Your videos stay in your project folder."
            : update ? "The app is replaced by this version. The AI, your settings and your videos stay."
            : "Animations from your ideas, made on your own PC. The setup gets about 200 MB from the internet and takes a few minutes.";
        go.Text = removing ? "Remove" : update ? "Update" : "Install";
        place.Text = home;
        place.Visible = choose.Visible = !removing;
        place.ReadOnly = update;
        choose.Enabled = !update;
        desktop.Visible = !removing && !update;
        using (Graphics screen = CreateGraphics()) Scale(new SizeF(screen.DpiX / 96, screen.DpiY / 96));  // many people let Windows show everything larger
        ActiveControl = go;
        FormClosing += (s, e) => { if (busy) { e.Cancel = true; MessageBox.Show(this, "Please wait until it is finished.", Text); } };
    }

    void Say(string words) { BeginInvoke((Action)(() => text.Text = words)); }

    readonly DateTime opened = DateTime.Now;

    void Begin()
    {
        if ((DateTime.Now - opened).TotalMilliseconds < 1500) return;  // a key that was meant for another window
        if (done) { if (!removing) OpenApp(); Close(); return; }
        if (!removing)
        {
            string problem;
            try { home = Work.OwnFolder(place.Text); problem = Work.Problem(home); }
            catch (Exception) { problem = "This is not a folder that can be used. Choose another one."; }
            if (problem != null) { MessageBox.Show(this, problem, Text); return; }
        }
        else if (Work.IsOpen(home)) { MessageBox.Show(this, "Manim-Claw is open. Close it first, then press the button again.", Text); return; }
        busy = true;
        go.Visible = place.Visible = choose.Visible = desktop.Visible = false;
        bar.Visible = true;
        title.Text = removing ? "Removing…" : "Installing…";
        text.Text = removing ? "" : "Copying the app";
        bool link = desktop.Checked;
        new Thread(() =>
        {
            string wrong = null;
            try
            {
                if (removing) Work.Remove(home);
                else
                {
                    Work.Copy(home);
                    if (Work.GetParts(home, step => Say(step))) Work.Register(home, link);
                    else wrong = "Not everything could be loaded. Check your internet connection and the free disk space, then press Try again. It continues where it stopped.";
                }
            }
            catch (Exception error) { wrong = "Something went wrong: " + error.Message; }
            BeginInvoke((Action)(() => Finish(wrong)));
        }) { IsBackground = true }.Start();
    }

    void Finish(string wrong)
    {
        busy = bar.Visible = false;
        go.Visible = true;
        done = wrong == null;
        title.Text = wrong != null ? "Not finished yet" : removing ? "Manim-Claw is removed" : "Ready";
        text.Text = wrong ?? (removing ? "Thank you for trying it." : "The app asks you to download the AI next, 3.4 GB. After that, it works without internet.");
        go.Text = wrong != null ? "Try again" : removing ? "Close" : "Open Manim-Claw";
        go.Focus();
    }

    void OpenApp() { Process.Start(new ProcessStartInfo(Path.Combine(home, Work.Name + ".exe")) { WorkingDirectory = home, UseShellExecute = false }); }
}

static class Setup
{
    [STAThread]
    static int Main(string[] args)
    {
        // For tests and for people who install many PCs: /quiet "folder", and /remove /quiet "folder"
        bool remove = args.Contains("/remove"), quiet = args.Contains("/quiet");
        string given = args.FirstOrDefault(a => !a.StartsWith("/")), self = Assembly.GetExecutingAssembly().Location;
        if (remove && !args.Contains("/copy"))
        {
            // A program cannot delete itself while it runs, so a copy in the folder for temporary files does it.
            string from = Path.GetDirectoryName(self), copy = Path.Combine(Path.GetTempPath(), "Manim-Claw-remove-" + Guid.NewGuid().ToString("N").Substring(0, 8) + ".exe");
            if (!File.Exists(Path.Combine(from, Work.List))) return 2;  // only from the folder of the app
            File.Copy(self, copy);
            var process = Process.Start(new ProcessStartInfo(copy, "/remove /copy " + (quiet ? "/quiet " : "") + "\"" + from + "\"") { UseShellExecute = false, WorkingDirectory = Path.GetTempPath() });
            return 0;
        }
        foreach (string old in Directory.GetFiles(Path.GetTempPath(), "Manim-Claw-remove-*.exe"))  // from an earlier time
            if (!string.Equals(old, self, StringComparison.OrdinalIgnoreCase)) try { File.Delete(old); } catch (Exception) { }
        string home = given ?? Work.InstalledPlace() ?? Work.UsualPlace;
        if (quiet)
        {
            try
            {
                if (remove)
                {
                    for (int i = 0; ; i++) { try { Work.Remove(home); return 0; } catch (Exception) { if (i > 20) throw; Thread.Sleep(500); } }  // the first program is still closing
                }
                home = Work.OwnFolder(home);
                string problem = Work.Problem(home);
                if (problem != null) { Console.Error.WriteLine(problem); return 3; }
                Work.Copy(home);
                if (args.Contains("/copyonly")) return 0;
                if (!Work.GetParts(home, Console.WriteLine)) return 4;
                Work.Register(home, false);
                return 0;
            }
            catch (Exception error) { Console.Error.WriteLine(error.Message); return 1; }
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Window(home, remove));
        return 0;
    }
}
