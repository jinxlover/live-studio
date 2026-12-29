// Live Studio, the desktop program: its own window, icon and taskbar button. It starts the studio's engine out of sight and stops it on the way out.
// Build: program\build.cmd
using System; using System.Diagnostics; using System.Drawing; using System.IO; using System.Net; using System.Runtime.InteropServices; using System.Threading; using System.Windows.Forms;
using Microsoft.Web.WebView2.Core; using Microsoft.Web.WebView2.WinForms;
class LiveStudio : Form {
    const string Title = "Live Studio"; static string Home; static int Port = 8791; static string Url { get { return "http://127.0.0.1:" + Port + "/"; } }
    static Process server; readonly WebView2 view = new WebView2(); readonly Label wait = new Label(); bool full; FormWindowState before; Rectangle spot;
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int n); [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h); [DllImport("user32.dll")] static extern bool SetProcessDPIAware(); [DllImport("shell32.dll", CharSet = CharSet.Unicode)] static extern int SetCurrentProcessExplicitAppUserModelID(string id);
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int s);
    static bool Up() { try { var r = (HttpWebRequest)WebRequest.Create(Url + "hello"); r.Timeout = 900; r.Proxy = null; using (var a = r.GetResponse()) using (var s = new StreamReader(a.GetResponseStream())) return s.ReadToEnd() == "live-studio"; } catch (WebException) { return false; } }
    static void Say(string t) { MessageBox.Show(t, Title, MessageBoxButtons.OK, MessageBoxIcon.Information); }
    static string Setting { get { return Path.Combine(Home, "program", "window.txt"); } }
    LiveStudio() {
        Text = Title; BackColor = Color.FromArgb(12, 14, 14); MinimumSize = new Size(800, 480); StartPosition = FormStartPosition.Manual; KeyPreview = true; try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
        var area = Screen.PrimaryScreen.WorkingArea; var b = new Rectangle(area.X + area.Width / 10, area.Y + area.Height / 10, area.Width * 8 / 10, area.Height * 8 / 10); bool max = false;
        try { var p = File.ReadAllText(Setting).Split(','); var r = new Rectangle(int.Parse(p[0]), int.Parse(p[1]), int.Parse(p[2]), int.Parse(p[3])); foreach (var s in Screen.AllScreens) if (s.WorkingArea.IntersectsWith(Rectangle.Inflate(r, -120, -120))) b = r; max = p[4] == "1"; } catch { }
        Bounds = b; if (max) WindowState = FormWindowState.Maximized;
        wait.Text = "Opening the studio\u2026"; wait.ForeColor = Color.FromArgb(243, 233, 216); wait.Font = new Font("Bahnschrift", 20); wait.TextAlign = ContentAlignment.MiddleCenter; wait.Dock = DockStyle.Fill; view.Dock = DockStyle.Fill; view.DefaultBackgroundColor = BackColor; view.Visible = false; Controls.Add(view); Controls.Add(wait);
        Load += async (o, e) => {
            int dark = 1; DwmSetWindowAttribute(Handle, 19, ref dark, 4); DwmSetWindowAttribute(Handle, 20, ref dark, 4);
            string bad = await System.Threading.Tasks.Task.Run(() => Start()); if (bad != null) { Say(bad); Close(); return; }
            try {
                var opt = new CoreWebView2EnvironmentOptions("--autoplay-policy=no-user-gesture-required --force_high_performance_gpu --disable-features=msSmartScreenProtection");
                var env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(Home, "window"), opt); await view.EnsureCoreWebView2Async(env); var c = view.CoreWebView2;
                c.Settings.AreDefaultContextMenusEnabled = false; c.Settings.IsStatusBarEnabled = false; c.Settings.IsZoomControlEnabled = false; c.Settings.AreDevToolsEnabled = false;
                c.NavigationStarting += (q, a) => { if (!a.Uri.StartsWith(Url)) a.Cancel = true; }; c.NewWindowRequested += (q, a) => a.Handled = true; c.PermissionRequested += (q, a) => { a.State = a.PermissionKind == CoreWebView2PermissionKind.Microphone && a.Uri.StartsWith(Url) ? CoreWebView2PermissionState.Allow : CoreWebView2PermissionState.Deny; }; /* talking to the workers, on this page only */ c.WebMessageReceived += (q, a) => { if (a.TryGetWebMessageAsString() == "full") Full(); };
                c.NavigationCompleted += (q, a) => { view.Visible = true; wait.Visible = false; view.Focus(); }; c.Navigate(Url + "?program=1");
            } catch (Exception x) { Say("The studio's window couldn't open.\n\n" + x.Message); Close(); }
        };
        Activated += (o, e) => { Tell("front", true); if (view.Visible) view.Focus(); }; Deactivate += (o, e) => Tell("front", false); Resize += (o, e) => Tell("shown", WindowState != FormWindowState.Minimized);
        FormClosing += (o, e) => { try { var r = full ? spot : WindowState == FormWindowState.Normal ? Bounds : RestoreBounds; File.WriteAllText(Setting, string.Join(",", r.X, r.Y, r.Width, r.Height, (full ? before : WindowState) == FormWindowState.Maximized ? 1 : 0)); } catch { } };
        var pulse = new System.Windows.Forms.Timer { Interval = 1500 }; bool busy = false; pulse.Tick += async (o, e) => { if (busy || !view.Visible || (server != null && !server.HasExited)) return; busy = true; await System.Threading.Tasks.Task.Run(() => { if (!Up()) { Thread.Sleep(500); if (!Up()) Start(); } }); busy = false; }; pulse.Start(); // the engine stopped, or was updated: start it again
        FormClosed += (o, e) => { pulse.Stop(); try { if (server != null && !server.HasExited) server.Kill(); } catch { } };
    }
    void Tell(string what, bool on) { try { if (view.CoreWebView2 != null) view.CoreWebView2.ExecuteScriptAsync("window.app&&(app." + what + "=" + (on ? "true" : "false") + ")"); } catch { } }
    void Full() { if (!full) { before = WindowState; spot = WindowState == FormWindowState.Normal ? Bounds : RestoreBounds; full = true; WindowState = FormWindowState.Normal; FormBorderStyle = FormBorderStyle.None; Bounds = Screen.FromControl(this).Bounds; } else { full = false; FormBorderStyle = FormBorderStyle.Sizable; Bounds = spot; WindowState = before; } }
    static string Start() {
        if (Up()) return null; string said = ""; var p = new ProcessStartInfo("pythonw", "server.py") { WorkingDirectory = Home, UseShellExecute = false, CreateNoWindow = true }; p.EnvironmentVariables["PORT"] = Port.ToString();
        try { server = Process.Start(p); } catch (System.ComponentModel.Win32Exception) { return "Python wasn't found, and the studio needs it."; }
        var t = Stopwatch.StartNew(); while (!Up()) { if (server.HasExited || t.Elapsed.TotalSeconds > 30) { try { said = File.ReadAllText(Path.Combine(Home, "studio.log")); } catch { } return "The studio couldn't start.\n\n" + said; } Thread.Sleep(120); } return null;
    }
    [STAThread] static int Main(string[] args) {
        SetProcessDPIAware(); SetCurrentProcessExplicitAppUserModelID("LiveStudio.App"); Home = Path.GetDirectoryName(Path.GetDirectoryName(Application.ExecutablePath)); if (!File.Exists(Path.Combine(Home, "server.py"))) Home = Path.GetDirectoryName(Application.ExecutablePath);
        if (!File.Exists(Path.Combine(Home, "server.py"))) { Say("The studio's own files are missing. This program has to stay inside its LiveStudio folder."); return 1; }
        bool first; using (var one = new Mutex(true, "LiveStudio-window", out first)) {
            if (!first) { foreach (var q in Process.GetProcessesByName(Process.GetCurrentProcess().ProcessName)) if (q.Id != Process.GetCurrentProcess().Id && q.MainWindowHandle != IntPtr.Zero) { if (IsIconic(q.MainWindowHandle)) ShowWindow(q.MainWindowHandle, 9); SetForegroundWindow(q.MainWindowHandle); } return 0; }
            Application.EnableVisualStyles(); Application.Run(new LiveStudio());
        } return 0;
    }
}
