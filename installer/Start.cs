// Manim-Claw.exe: opens the app. A small program instead of a command file, so it has an icon and no black window.
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text.RegularExpressions;
using System.Windows.Forms;

#if START
[assembly: AssemblyTitle("Manim-Claw")]
[assembly: AssemblyProduct("Manim-Claw")]
#endif

static class Start
{
    /// <summary>The first start is done if there is a file with the name of the engine pack.</summary>
    public static bool IsReady(string home)
    {
        string file = Path.Combine(home, @"engine\engine.lock.json");
        if (!File.Exists(file)) return false;
        Match pack = Regex.Match(File.ReadAllText(file), "\"engine_pack\"\\s*:\\s*\"([^\"]+)\"");
        return pack.Success && File.Exists(Path.Combine(home, @".runtime\ready-" + pack.Groups[1].Value));
    }

#if START
    [STAThread]
    static void Main()
    {
        string home = AppDomain.CurrentDomain.BaseDirectory;
        try
        {
            var start = IsReady(home)
                ? new ProcessStartInfo(Path.Combine(home, @".runtime\python\pythonw.exe"), "\"engine\\app.py\"")
                : new ProcessStartInfo(Path.Combine(home, "Manim-Claw.cmd"));  // it gets what is missing first
            start.WorkingDirectory = home;
            start.UseShellExecute = false;
            Process.Start(start);
        }
        catch (Exception error)
        {
            MessageBox.Show("Manim-Claw couldn't start.\n\n" + error.Message + "\n\nInstall it again. Your videos and the AI stay.", "Manim-Claw", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
#endif
}
