// Minimal Windows launcher for the bundled OpenCloning bridge.
// Resolves python.exe and opencloning_bridge.py relative to this exe so the
// whole portable folder can be moved without changing any path.
using System;
using System.Diagnostics;
using System.IO;
using System.Text;

class OcBridgeLauncher
{
    static string Quote(string arg)
    {
        if (arg.Length == 0) return "\"\"";
        bool needQuotes = false;
        foreach (char c in arg)
        {
            if (c == ' ' || c == '\t' || c == '"') { needQuotes = true; break; }
        }
        if (!needQuotes) return arg;

        StringBuilder sb = new StringBuilder();
        sb.Append('"');
        int backslashes = 0;
        foreach (char c in arg)
        {
            if (c == '\\')
            {
                backslashes++;
            }
            else if (c == '"')
            {
                sb.Append('\\', backslashes * 2 + 1);
                backslashes = 0;
                sb.Append('"');
            }
            else
            {
                if (backslashes > 0) { sb.Append('\\', backslashes); backslashes = 0; }
                sb.Append(c);
            }
        }
        if (backslashes > 0) sb.Append('\\', backslashes * 2);
        sb.Append('"');
        return sb.ToString();
    }

    static int Main(string[] args)
    {
        string exeDir = Path.GetDirectoryName(Process.GetCurrentProcess().MainModule.FileName);
        string python = Path.GetFullPath(Path.Combine(exeDir, "..", "runtime", "python", "python.exe"));
        string script = Path.Combine(exeDir, "opencloning_bridge.py");
        if (!File.Exists(python))
        {
            Console.Error.WriteLine("[oc-bridge] bundled python not found: " + python);
            return 9009;
        }
        if (!File.Exists(script))
        {
            Console.Error.WriteLine("[oc-bridge] bridge script not found: " + script);
            return 9009;
        }

        StringBuilder argLine = new StringBuilder();
        argLine.Append(Quote(script));
        foreach (string a in args)
        {
            argLine.Append(' ');
            argLine.Append(Quote(a));
        }

        ProcessStartInfo psi = new ProcessStartInfo();
        psi.FileName = python;
        psi.Arguments = argLine.ToString();
        psi.UseShellExecute = false;
        psi.WorkingDirectory = Environment.CurrentDirectory;

        try
        {
            using (Process p = Process.Start(psi))
            {
                p.WaitForExit();
                return p.ExitCode;
            }
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("[oc-bridge] failed to start python: " + ex.Message);
            return 9009;
        }
    }
}
