using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Windows.Forms;

namespace UGENE_OpenCloning_Launcher
{
    static class Program
    {
        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new MainForm());
        }
    }

    public class MainForm : Form
    {
        private readonly string root;
        private readonly ListBox flowList;
        private readonly Label flowDesc;
        private readonly Label status;

        private readonly string[] flowFiles = {
            @"opencloning\workflows\01_gibson_2frag.uwl",
            @"opencloning\workflows\02_gibson_3frag.uwl",
            @"opencloning\workflows\03_golden_gate_2frag.uwl",
            @"opencloning\workflows\04_golden_gate_3frag.uwl",
            @"opencloning\workflows\05_pcr.uwl",
            @"opencloning\workflows\06_restriction_digest.uwl"
        };

        private readonly string[] flowTitles = {
            "Gibson 组装（2 片段） — 两片段末端 40 bp 同源，组装环状质粒",
            "Gibson 组装（3 片段） — 三片段依次同源组装",
            "Golden Gate（2 片段） — BsaI 酶切-连接，优先丢失酶切位点的产物",
            "Golden Gate（3 片段） — 三片段 Type IIS 组装",
            "电子 PCR — 模板 + 正/反向引物 + 最小退火长度",
            "限制性酶切 — 酶列表 + 输出文件夹（每片段一个 GenBank）"
        };

        private readonly string[] flowDescriptions = {
            "打开后点击 Run workflow，在向导里选择 Fragment 1 / Fragment 2 与同源长度、产物名。",
            "打开后点击 Run workflow，在向导里选择 3 个片段与参数。",
            "打开后点击 Run workflow，在向导里选择 2 个片段、酶（默认 BsaI）等参数。",
            "打开后点击 Run workflow，在向导里选择 3 个片段与酶参数。",
            "打开后点击 Run workflow，在向导里选择模板并填写 Forward / Reverse primer。",
            "打开后点击 Run workflow，在向导里选择输入质粒、酶列表和输出文件夹。"
        };

        public MainForm()
        {
            root = AppDomain.CurrentDomain.BaseDirectory;
            Text = "UGENE 53.1 × OpenCloning — 流程启动器";
            Size = new Size(690, 560);
            MinimumSize = new Size(690, 560);
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            AutoScaleMode = AutoScaleMode.None;
            StartPosition = FormStartPosition.CenterScreen;
            BackColor = Color.FromArgb(245, 247, 250);
            Font = new Font("Microsoft YaHei UI", 9F, FontStyle.Regular, GraphicsUnit.Point);
            try
            {
                string iconPath = Path.Combine(root, "icons", "ugene.ico");
                if (File.Exists(iconPath)) Icon = new Icon(iconPath);
            }
            catch { }

            var header = new Panel { Dock = DockStyle.Top, Height = 64, BackColor = Color.FromArgb(30, 58, 95) };
            var title = new Label
            {
                Text = "UGENE 53.1 × OpenCloning 流程启动器",
                ForeColor = Color.White,
                Font = new Font("Microsoft YaHei UI", 13F, FontStyle.Bold),
                AutoSize = true,
                Location = new Point(16, 8)
            };
            var subtitle = new Label
            {
                Text = "选择载体设计流程（Gibson / Golden Gate / PCR / 酶切）或启动工具、配置与离线手册",
                ForeColor = Color.FromArgb(219, 234, 254),
                Font = new Font("Microsoft YaHei UI", 8.5F),
                AutoSize = true,
                Location = new Point(18, 36)
            };
            header.Controls.Add(title);
            header.Controls.Add(subtitle);
            Controls.Add(header);

            var flowGroup = new GroupBox
            {
                Text = "① 选择载体设计流程（打开到 UGENE Workflow Designer）",
                Location = new Point(14, 78),
                Size = new Size(662, 226),
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right
            };
            flowList = new ListBox
            {
                Location = new Point(12, 24),
                Size = new Size(638, 126),
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right,
                Font = new Font("Microsoft YaHei UI", 9.5F),
                ItemHeight = 21,
                IntegralHeight = false
            };
            flowList.Items.AddRange(flowTitles);
            flowList.SelectedIndex = 0;
            flowList.SelectedIndexChanged += (s, e) => UpdateFlowDesc();
            flowList.DoubleClick += (s, e) => OpenSelectedFlow();
            flowGroup.Controls.Add(flowList);

            flowDesc = new Label
            {
                Location = new Point(12, 156),
                Size = new Size(638, 20),
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right,
                ForeColor = Color.FromArgb(55, 65, 81),
                AutoEllipsis = true
            };
            flowGroup.Controls.Add(flowDesc);

            var openFlowBtn = new Button
            {
                Text = "打开所选流程（在 UGENE 中）",
                Location = new Point(12, 180),
                Size = new Size(230, 28),
                BackColor = Color.FromArgb(37, 99, 235),
                ForeColor = Color.White,
                FlatStyle = FlatStyle.Flat
            };
            openFlowBtn.Click += (s, e) => OpenSelectedFlow();
            flowGroup.Controls.Add(openFlowBtn);

            var blankUgeneBtn = new Button
            {
                Text = "直接启动 UGENE（空白工作台）",
                Location = new Point(250, 180),
                Size = new Size(210, 28)
            };
            blankUgeneBtn.Click += (s, e) => LaunchUgene(null);
            flowGroup.Controls.Add(blankUgeneBtn);
            Controls.Add(flowGroup);

            var toolsGroup = new GroupBox
            {
                Text = "② 工具、配置与手册",
                Location = new Point(14, 312),
                Size = new Size(662, 196),
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right | AnchorStyles.Bottom
            };
            var panel = new FlowLayoutPanel
            {
                Location = new Point(10, 22),
                Size = new Size(644, 166),
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right | AnchorStyles.Bottom,
                WrapContents = true,
                AutoScroll = true
            };
            AddButton(panel, "启动 OpenCloning MCP 服务", (s, e) => LaunchBat("OpenCloningMCP.bat"));
            AddButton(panel, "安装 / 更新技能", (s, e) => LaunchBat("安装vector-design技能.bat"));
            AddButton(panel, "配置 ZCode MCP", (s, e) => LaunchBat("配置ZCode-MCP.bat"));
            AddButton(panel, "配置 VS Code MCP", (s, e) => LaunchBat("配置VSCode-MCP.bat"));
            AddButton(panel, "打开示例片段文件夹", (s, e) => OpenPath(Path.Combine(root, "UGENE", "opencloning", "examples")));
            AddButton(panel, "打开离线手册", (s, e) => OpenPath(Path.Combine(root, "manual", "index.html")));
            AddButton(panel, "打开使用说明", (s, e) => OpenPath(Path.Combine(root, "manual", "portable-guide", "index.html")));
            AddButton(panel, "打开 Release Notes", (s, e) => OpenPath(Path.Combine(root, "manual", "release-notes", "index.html")));
            AddButton(panel, "打开修改说明", (s, e) => OpenPath(Path.Combine(root, "manual", "customizations", "index.html")));
            toolsGroup.Controls.Add(panel);
            Controls.Add(toolsGroup);

            status = new Label
            {
                Dock = DockStyle.Bottom,
                Height = 26,
                Text = "就绪 · 便携包：" + root,
                ForeColor = Color.FromArgb(75, 85, 99),
                BackColor = Color.FromArgb(229, 231, 235),
                TextAlign = ContentAlignment.MiddleLeft,
                Padding = new Padding(8, 0, 0, 0),
                AutoEllipsis = true
            };
            Controls.Add(status);
            UpdateFlowDesc();
        }

        private void AddButton(FlowLayoutPanel panel, string text, EventHandler handler)
        {
            var btn = new Button
            {
                Text = text,
                Width = 202,
                Height = 34,
                Margin = new Padding(3)
            };
            btn.Click += handler;
            panel.Controls.Add(btn);
        }

        private void UpdateFlowDesc()
        {
            int i = flowList.SelectedIndex;
            if (i >= 0 && i < flowDescriptions.Length) flowDesc.Text = flowDescriptions[i];
        }

        private void OpenSelectedFlow()
        {
            int i = flowList.SelectedIndex;
            if (i < 0 || i >= flowFiles.Length) return;
            LaunchUgene(flowFiles[i]);
        }

        private void LaunchUgene(string uwlRelative)
        {
            try
            {
                string exe = Path.Combine(root, "UGENE", "ugeneui.exe");
                if (!File.Exists(exe))
                {
                    MessageBox.Show("找不到 UGENE：" + exe, "UGENE × OpenCloning", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    return;
                }
                string workDir = Path.Combine(root, "UGENE");
                var psi = new ProcessStartInfo
                {
                    FileName = exe,
                    WorkingDirectory = workDir,
                    UseShellExecute = false
                };
                psi.EnvironmentVariables["QT_FONT_DPI"] = "96";
                if (!string.IsNullOrEmpty(uwlRelative))
                {
                    string uwl = Path.Combine(root, uwlRelative);
                    if (!File.Exists(uwl))
                    {
                        MessageBox.Show("工作流模板不存在：\n" + uwl, "UGENE × OpenCloning", MessageBoxButtons.OK, MessageBoxIcon.Error);
                        return;
                    }
                    psi.Arguments = "\"" + uwl + "\"";
                    status.Text = "已启动 UGENE，打开流程：" + Path.GetFileName(uwl) + "（在 Workflow Designer 中点击 Run workflow）";
                }
                else
                {
                    status.Text = "已启动 UGENE 空白工作台";
                }
                Process.Start(psi);
            }
            catch (Exception ex)
            {
                MessageBox.Show("启动 UGENE 失败：\n" + ex.Message, "UGENE × OpenCloning", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void LaunchBat(string batName)
        {
            try
            {
                string bat = Path.Combine(root, batName);
                if (!File.Exists(bat))
                {
                    MessageBox.Show("找不到脚本：\n" + bat, "UGENE × OpenCloning", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    return;
                }
                Process.Start(new ProcessStartInfo { FileName = bat, WorkingDirectory = root, UseShellExecute = true });
                status.Text = "已启动：" + batName;
            }
            catch (Exception ex)
            {
                MessageBox.Show("启动失败：\n" + ex.Message, "UGENE × OpenCloning", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void OpenPath(string path)
        {
            try
            {
                if (!File.Exists(path) && !Directory.Exists(path))
                {
                    MessageBox.Show("路径不存在：\n" + path, "UGENE × OpenCloning", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    return;
                }
                Process.Start(new ProcessStartInfo { FileName = path, UseShellExecute = true });
                status.Text = "已打开：" + path;
            }
            catch (Exception ex)
            {
                MessageBox.Show("打开失败：\n" + ex.Message, "UGENE × OpenCloning", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }
    }
}
