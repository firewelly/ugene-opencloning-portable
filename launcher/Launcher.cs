using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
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

    public class LangPack
    {
        public string AppTitle, HeaderTitle, Subtitle, FlowGroup, OpenFlowBtn, BlankUgeneBtn, BtnWeb, ToolsGroup;
        public string[] FlowTitles;
        public string[] FlowDescs;
        public string BtnMcp, BtnSkills, BtnZcode, BtnVscode, BtnExamples, BtnManual, BtnGuide, BtnRelease, BtnCustom;
        public string StatusReady, StatusWorkflowPrefix, StatusWorkflowSuffix, StatusBlankLaunched;
        public string StatusStartedPrefix, StatusOpenedPrefix;
        public string ErrTitle, ErrUgeneMissing, ErrWorkflowMissing, ErrUgeneFailed, ErrScriptMissing;
        public string ErrStartFailed, ErrPathMissing, ErrOpenFailed, LangTip;
    }

    public class MainForm : Form
    {
        private readonly string root;
        private ListBox flowList;
        private Label flowDesc;
        private Label status;
        private Label headerTitle;
        private Label subtitle;
        private Label langLabel;
        private GroupBox flowGroup;
        private GroupBox toolsGroup;
        private Button openFlowBtn, blankUgeneBtn, webBtn;
        private readonly List<Button> toolButtons = new List<Button>();
        private ComboBox langBox;
        private ToolTip tips;
        private bool suppressLangEvent;

        private readonly string[] langCodes = { "en", "zh-CN", "zh-TW", "ru", "ja", "fr", "ko", "de" };
        private readonly string[] langNames = { "English", "简体中文", "繁體中文", "Русский", "日本語", "Français", "한국어", "Deutsch" };
        private string currentLang;
        private Dictionary<string, LangPack> packs;

        // Workflow templates live under <root>\UGENE\opencloning\workflows\
        private readonly string[] flowFiles = {
            @"UGENE\opencloning\workflows\01_gibson_2frag.uwl",
            @"UGENE\opencloning\workflows\02_gibson_3frag.uwl",
            @"UGENE\opencloning\workflows\03_golden_gate_2frag.uwl",
            @"UGENE\opencloning\workflows\04_golden_gate_3frag.uwl",
            @"UGENE\opencloning\workflows\05_pcr.uwl",
            @"UGENE\opencloning\workflows\06_restriction_digest.uwl"
        };

        public MainForm()
        {
            root = AppDomain.CurrentDomain.BaseDirectory;
            packs = BuildPacks();
            currentLang = DetectLanguage();

            Text = "UGENE 53.1 × OpenCloning";
            Size = new Size(700, 590);
            MinimumSize = new Size(700, 590);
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

            var header = new Panel { Dock = DockStyle.Top, Height = 80, BackColor = Color.FromArgb(30, 58, 95) };
            headerTitle = new Label
            {
                ForeColor = Color.White,
                Font = new Font("Microsoft YaHei UI", 13F, FontStyle.Bold),
                AutoSize = true,
                Location = new Point(16, 10)
            };
            subtitle = new Label
            {
                ForeColor = Color.FromArgb(219, 234, 254),
                Font = new Font("Microsoft YaHei UI", 8.5F),
                AutoSize = false,
                Location = new Point(18, 44),
                Height = 24,
                AutoEllipsis = true
            };
            langLabel = new Label
            {
                ForeColor = Color.FromArgb(219, 234, 254),
                Font = new Font("Microsoft YaHei UI", 8.5F),
                AutoSize = false,
                TextAlign = ContentAlignment.MiddleRight,
                Location = new Point(506, 11),
                Size = new Size(58, 26)
            };
            langBox = new ComboBox
            {
                DropDownStyle = ComboBoxStyle.DropDownList,
                Font = new Font("Microsoft YaHei UI", 9F),
                Location = new Point(568, 11),
                Size = new Size(104, 26)
            };
            langBox.Items.AddRange(langNames);
            langBox.SelectedIndexChanged += LangBox_SelectedIndexChanged;
            tips = new ToolTip();
            header.Controls.Add(headerTitle);
            header.Controls.Add(subtitle);
            header.Controls.Add(langLabel);
            header.Controls.Add(langBox);
            header.Resize += (s, e) =>
            {
                subtitle.Width = Math.Max(80, header.ClientSize.Width - 36);
                langBox.Left = header.ClientSize.Width - langBox.Width - 12;
                langLabel.Left = langBox.Left - langLabel.Width - 4;
            };
            Controls.Add(header);

            flowGroup = new GroupBox
            {
                Location = new Point(14, 88),
                Size = new Size(670, 232),
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right
            };
            flowList = new ListBox
            {
                Location = new Point(12, 24),
                Size = new Size(646, 126),
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right,
                Font = new Font("Microsoft YaHei UI", 9.5F),
                ItemHeight = 21,
                IntegralHeight = false
            };
            flowList.SelectedIndexChanged += (s, e) => UpdateFlowDesc();
            flowList.DoubleClick += (s, e) => OpenSelectedFlow();
            flowGroup.Controls.Add(flowList);

            flowDesc = new Label
            {
                Location = new Point(12, 154),
                Size = new Size(646, 22),
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right,
                ForeColor = Color.FromArgb(55, 65, 81),
                AutoEllipsis = true
            };
            flowGroup.Controls.Add(flowDesc);

            openFlowBtn = new Button
            {
                Location = new Point(12, 184),
                Size = new Size(195, 30),
                BackColor = Color.FromArgb(37, 99, 235),
                ForeColor = Color.White,
                FlatStyle = FlatStyle.Flat
            };
            openFlowBtn.Click += (s, e) => OpenSelectedFlow();
            flowGroup.Controls.Add(openFlowBtn);

            blankUgeneBtn = new Button
            {
                Location = new Point(215, 184),
                Size = new Size(195, 30)
            };
            blankUgeneBtn.Click += (s, e) => LaunchUgene(null);
            flowGroup.Controls.Add(blankUgeneBtn);

            webBtn = new Button
            {
                Location = new Point(418, 184),
                Size = new Size(232, 30),
                BackColor = Color.FromArgb(13, 148, 136),
                ForeColor = Color.White,
                FlatStyle = FlatStyle.Flat
            };
            webBtn.Click += (s, e) => LaunchBat("启动OpenCloningWeb.bat");
            flowGroup.Controls.Add(webBtn);
            Controls.Add(flowGroup);

            toolsGroup = new GroupBox
            {
                Location = new Point(14, 326),
                Size = new Size(670, 194),
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right | AnchorStyles.Bottom
            };
            var panel = new FlowLayoutPanel
            {
                Location = new Point(10, 22),
                Size = new Size(650, 164),
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right | AnchorStyles.Bottom,
                WrapContents = true,
                AutoScroll = true
            };
            AddToolButton(panel, "BtnMcp", (s, e) => LaunchBat("OpenCloningMCP.bat"));
            AddToolButton(panel, "BtnSkills", (s, e) => LaunchBat("安装vector-design技能.bat"));
            AddToolButton(panel, "BtnZcode", (s, e) => LaunchBat("配置ZCode-MCP.bat"));
            AddToolButton(panel, "BtnVscode", (s, e) => LaunchBat("配置VSCode-MCP.bat"));
            AddToolButton(panel, "BtnExamples", (s, e) => OpenPath(Path.Combine(root, "UGENE", "opencloning", "examples")));
            AddToolButton(panel, "BtnManual", (s, e) => OpenPath(Path.Combine(root, "manual", "index.html")));
            AddToolButton(panel, "BtnGuide", (s, e) => OpenPath(Path.Combine(root, "manual", "portable-guide", "index.html")));
            AddToolButton(panel, "BtnRelease", (s, e) => OpenPath(Path.Combine(root, "manual", "release-notes", "index.html")));
            AddToolButton(panel, "BtnCustom", (s, e) => OpenPath(Path.Combine(root, "manual", "customizations", "index.html")));
            toolsGroup.Controls.Add(panel);
            Controls.Add(toolsGroup);

            status = new Label
            {
                Dock = DockStyle.Bottom,
                Height = 26,
                ForeColor = Color.FromArgb(75, 85, 99),
                BackColor = Color.FromArgb(229, 231, 235),
                TextAlign = ContentAlignment.MiddleLeft,
                Padding = new Padding(8, 0, 0, 0),
                AutoEllipsis = true
            };
            Controls.Add(status);

            // Select the saved/OS-default language before wiring up the change handler.
            suppressLangEvent = true;
            int idx = Array.IndexOf(langCodes, currentLang);
            if (idx < 0) idx = 0;
            currentLang = langCodes[idx];
            langBox.SelectedIndex = idx;
            suppressLangEvent = false;
            ApplyLanguage(currentLang);
            header.Resize += (s, e) => { }; // layout already anchored
            subtitle.Width = Math.Max(80, header.ClientSize.Width - 36);
            langBox.Left = header.ClientSize.Width - langBox.Width - 12;
            langLabel.Left = langBox.Left - langLabel.Width - 4;
        }

        private static Dictionary<string, LangPack> BuildPacks()
        {
            var d = new Dictionary<string, LangPack>();
            d["zh-CN"] = new LangPack
            {
                AppTitle = "UGENE 53.1 × OpenCloning — 流程启动器",
                HeaderTitle = "UGENE 53.1 × OpenCloning 流程启动器",
                Subtitle = "选择载体设计流程（Gibson / Golden Gate / PCR / 酶切）或启动工具、配置与离线手册",
                FlowGroup = "① 选择载体设计流程（打开到 UGENE Workflow Designer）",
                FlowTitles = new[] {
                    "Gibson 组装（2 片段） — 两片段末端 40 bp 同源，组装环状质粒",
                    "Gibson 组装（3 片段） — 三片段依次同源组装",
                    "Golden Gate（2 片段） — BsaI 酶切-连接，优先丢失酶切位点的产物",
                    "Golden Gate（3 片段） — 三片段 Type IIS 组装",
                    "电子 PCR — 模板 + 正/反向引物 + 最小退火长度",
                    "限制性酶切 — 酶列表 + 输出文件夹（每片段一个 GenBank）"
                },
                FlowDescs = new[] {
                    "打开后点击 Run workflow，在向导里选择 Fragment 1 / Fragment 2 与同源长度、产物名。",
                    "打开后点击 Run workflow，在向导里选择 3 个片段与参数。",
                    "打开后点击 Run workflow，在向导里选择 2 个片段、酶（默认 BsaI）等参数。",
                    "打开后点击 Run workflow，在向导里选择 3 个片段与酶参数。",
                    "打开后点击 Run workflow，在向导里选择模板并填写 Forward / Reverse primer。",
                    "打开后点击 Run workflow，在向导里选择输入质粒、酶列表和输出文件夹。"
                },
                OpenFlowBtn = "打开所选流程（UGENE）",
                BlankUgeneBtn = "启动空白 UGENE 工作台",
                BtnWeb = "打开本地 OpenCloning 网页",
                ToolsGroup = "② 工具、配置与手册",
                BtnMcp = "启动 OpenCloning MCP 服务",
                BtnSkills = "安装 / 更新技能",
                BtnZcode = "配置 ZCode MCP",
                BtnVscode = "配置 VS Code MCP",
                BtnExamples = "打开示例片段文件夹",
                BtnManual = "打开离线手册",
                BtnGuide = "打开使用说明",
                BtnRelease = "打开 Release Notes",
                BtnCustom = "打开修改说明",
                StatusReady = "就绪 · 便携包：",
                StatusWorkflowPrefix = "已启动 UGENE，打开流程：",
                StatusWorkflowSuffix = "（在 Workflow Designer 中点击 Run workflow）",
                StatusBlankLaunched = "已启动 UGENE 空白工作台",
                StatusStartedPrefix = "已启动：",
                StatusOpenedPrefix = "已打开：",
                ErrTitle = "UGENE × OpenCloning",
                ErrUgeneMissing = "找不到 UGENE：\n",
                ErrWorkflowMissing = "工作流模板不存在：\n",
                ErrUgeneFailed = "启动 UGENE 失败：\n",
                ErrScriptMissing = "找不到脚本：\n",
                ErrStartFailed = "启动失败：\n",
                ErrPathMissing = "路径不存在：\n",
                ErrOpenFailed = "打开失败：\n",
                LangTip = "界面语言"
            };
            d["zh-TW"] = new LangPack
            {
                AppTitle = "UGENE 53.1 × OpenCloning — 流程啟動器",
                HeaderTitle = "UGENE 53.1 × OpenCloning 流程啟動器",
                Subtitle = "選擇載體設計流程（Gibson / Golden Gate / PCR / 酶切）或啟動工具、設定與離線手冊",
                FlowGroup = "① 選擇載體設計流程（開啟於 UGENE Workflow Designer）",
                FlowTitles = new[] {
                    "Gibson 組裝（2 片段） — 兩片段末端 40 bp 同源，組裝環狀質粒",
                    "Gibson 組裝（3 片段） — 三片段依序同源組裝",
                    "Golden Gate（2 片段） — BsaI 酶切-連接，優先失去酶切位點的產物",
                    "Golden Gate（3 片段） — 三片段 Type IIS 組裝",
                    "電子 PCR — 模板 + 正/反向引子 + 最小退火長度",
                    "限制性酶切 — 酶列表 + 輸出資料夾（每片段一個 GenBank）"
                },
                FlowDescs = new[] {
                    "開啟後點擊 Run workflow，在精靈中選擇 Fragment 1 / Fragment 2 與同源長度、產物名稱。",
                    "開啟後點擊 Run workflow，在精靈中選擇 3 個片段與參數。",
                    "開啟後點擊 Run workflow，在精靈中選擇 2 個片段、酶（預設 BsaI）等參數。",
                    "開啟後點擊 Run workflow，在精靈中選擇 3 個片段與酶參數。",
                    "開啟後點擊 Run workflow，在精靈中選擇模板並填寫 Forward / Reverse primer。",
                    "開啟後點擊 Run workflow，在精靈中選擇輸入質粒、酶列表與輸出資料夾。"
                },
                OpenFlowBtn = "開啟所選流程（UGENE）",
                BlankUgeneBtn = "啟動空白 UGENE 工作台",
                BtnWeb = "開啟本地 OpenCloning 網頁",
                ToolsGroup = "② 工具、設定與手冊",
                BtnMcp = "啟動 OpenCloning MCP 服務",
                BtnSkills = "安裝 / 更新技能",
                BtnZcode = "設定 ZCode MCP",
                BtnVscode = "設定 VS Code MCP",
                BtnExamples = "開啟範例片段資料夾",
                BtnManual = "開啟離線手冊",
                BtnGuide = "開啟使用說明",
                BtnRelease = "開啟 Release Notes",
                BtnCustom = "開啟修改說明",
                StatusReady = "就緒 · 可攜包：",
                StatusWorkflowPrefix = "已啟動 UGENE，開啟流程：",
                StatusWorkflowSuffix = "（在 Workflow Designer 中點擊 Run workflow）",
                StatusBlankLaunched = "已啟動 UGENE 空白工作台",
                StatusStartedPrefix = "已啟動：",
                StatusOpenedPrefix = "已開啟：",
                ErrTitle = "UGENE × OpenCloning",
                ErrUgeneMissing = "找不到 UGENE：\n",
                ErrWorkflowMissing = "工作流模板不存在：\n",
                ErrUgeneFailed = "啟動 UGENE 失敗：\n",
                ErrScriptMissing = "找不到腳本：\n",
                ErrStartFailed = "啟動失敗：\n",
                ErrPathMissing = "路徑不存在：\n",
                ErrOpenFailed = "開啟失敗：\n",
                LangTip = "介面語言"
            };
            d["en"] = new LangPack
            {
                AppTitle = "UGENE 53.1 × OpenCloning — Flow Launcher",
                HeaderTitle = "UGENE 53.1 × OpenCloning Flow Launcher",
                Subtitle = "Choose a vector-design workflow (Gibson / Golden Gate / PCR / Digest) or launch tools, settings and offline manuals",
                FlowGroup = "① Choose a vector-design workflow (opens in UGENE Workflow Designer)",
                FlowTitles = new[] {
                    "Gibson Assembly (2 fragments) — two fragments with 40 bp terminal homology, circular plasmid",
                    "Gibson Assembly (3 fragments) — three fragments assembled in order",
                    "Golden Gate (2 fragments) — BsaI digest-ligation, prefers products losing enzyme sites",
                    "Golden Gate (3 fragments) — three-fragment Type IIS assembly",
                    "In-silico PCR — template + forward/reverse primers + minimal annealing length",
                    "Restriction Digest — enzymes + output folder (one GenBank per fragment)"
                },
                FlowDescs = new[] {
                    "After opening, click Run workflow and choose Fragment 1 / Fragment 2, homology length and product name in the wizard.",
                    "After opening, click Run workflow and choose the three fragments and parameters in the wizard.",
                    "After opening, click Run workflow and choose two fragments, enzyme (default BsaI) and other parameters.",
                    "After opening, click Run workflow and choose three fragments and enzyme parameters.",
                    "After opening, click Run workflow, choose the template and enter Forward / Reverse primer.",
                    "After opening, click Run workflow, choose the input plasmid, enzymes and output folder."
                },
                OpenFlowBtn = "Open selected workflow",
                BlankUgeneBtn = "Launch blank UGENE",
                BtnWeb = "Open local OpenCloning",
                ToolsGroup = "② Tools, settings and manuals",
                BtnMcp = "Start OpenCloning MCP service",
                BtnSkills = "Install / update skills",
                BtnZcode = "Configure ZCode MCP",
                BtnVscode = "Configure VS Code MCP",
                BtnExamples = "Open example fragments folder",
                BtnManual = "Open offline manuals",
                BtnGuide = "Open Portable Guide",
                BtnRelease = "Open Release Notes",
                BtnCustom = "Open customization manual",
                StatusReady = "Ready · Portable package: ",
                StatusWorkflowPrefix = "UGENE launched with workflow: ",
                StatusWorkflowSuffix = " (click Run workflow in Workflow Designer)",
                StatusBlankLaunched = "UGENE blank workbench launched",
                StatusStartedPrefix = "Started: ",
                StatusOpenedPrefix = "Opened: ",
                ErrTitle = "UGENE × OpenCloning",
                ErrUgeneMissing = "UGENE not found:\n",
                ErrWorkflowMissing = "Workflow template not found:\n",
                ErrUgeneFailed = "Failed to launch UGENE:\n",
                ErrScriptMissing = "Script not found:\n",
                ErrStartFailed = "Failed to start:\n",
                ErrPathMissing = "Path not found:\n",
                ErrOpenFailed = "Failed to open:\n",
                LangTip = "Interface language"
            };
            d["ru"] = new LangPack
            {
                AppTitle = "UGENE 53.1 × OpenCloning — запуск процессов",
                HeaderTitle = "UGENE 53.1 × OpenCloning — запуск процессов",
                Subtitle = "Выберите сценарий проектирования вектора (Gibson / Golden Gate / ПЦР / рестрикция) или откройте инструменты, настройки и офлайн-руководства",
                FlowGroup = "① Выберите сценарий проектирования вектора (откроется в UGENE Workflow Designer)",
                FlowTitles = new[] {
                    "Сборка Гибсона (2 фрагмента) — два фрагмента с 40 п.н. гомологии, кольцевая плазмида",
                    "Сборка Гибсона (3 фрагмента) — сборка трёх фрагментов по порядку",
                    "Golden Gate (2 фрагмента) — рестрикция-лигирование BsaI, приоритет продуктам без сайтов фермента",
                    "Golden Gate (3 фрагмента) — сборка трёх фрагментов Type IIS",
                    "ПЦР in silico — матрица + прямые/обратные праймеры + минимальная длина отжига",
                    "Рестрикционный гидролиз — ферменты + папка вывода (один GenBank на фрагмент)"
                },
                FlowDescs = new[] {
                    "После открытия нажмите Run workflow и выберите Fragment 1 / Fragment 2, длину гомологии и имя продукта в мастере.",
                    "После открытия нажмите Run workflow и выберите три фрагмента и параметры в мастере.",
                    "После открытия нажмите Run workflow и выберите два фрагмента, фермент (по умолчанию BsaI) и другие параметры.",
                    "После открытия нажмите Run workflow и выберите три фрагмента и параметры ферментов.",
                    "После открытия нажмите Run workflow, выберите матрицу и введите прямой/обратный праймер.",
                    "После открытия нажмите Run workflow, выберите входную плазмиду, ферменты и папку вывода."
                },
                OpenFlowBtn = "Открыть выбранный процесс",
                BlankUgeneBtn = "Запустить пустой UGENE",
                BtnWeb = "Открыть локальный OpenCloning",
                ToolsGroup = "② Инструменты, настройки и руководства",
                BtnMcp = "Запустить сервис OpenCloning MCP",
                BtnSkills = "Установить / обновить навыки",
                BtnZcode = "Настроить ZCode MCP",
                BtnVscode = "Настроить VS Code MCP",
                BtnExamples = "Открыть папку примеров фрагментов",
                BtnManual = "Открыть офлайн-руководства",
                BtnGuide = "Открыть Portable Guide",
                BtnRelease = "Открыть Release Notes",
                BtnCustom = "Открыть описание изменений",
                StatusReady = "Готово · Портативный пакет: ",
                StatusWorkflowPrefix = "UGENE запущена, открыт процесс: ",
                StatusWorkflowSuffix = " (нажмите Run workflow в Workflow Designer)",
                StatusBlankLaunched = "UGENE запущена (пустое рабочее место)",
                StatusStartedPrefix = "Запущено: ",
                StatusOpenedPrefix = "Открыто: ",
                ErrTitle = "UGENE × OpenCloning",
                ErrUgeneMissing = "UGENE не найдена:\n",
                ErrWorkflowMissing = "Шаблон процесса не найден:\n",
                ErrUgeneFailed = "Не удалось запустить UGENE:\n",
                ErrScriptMissing = "Скрипт не найден:\n",
                ErrStartFailed = "Не удалось запустить:\n",
                ErrPathMissing = "Путь не найден:\n",
                ErrOpenFailed = "Не удалось открыть:\n",
                LangTip = "Язык интерфейса"
            };
            d["ja"] = new LangPack
            {
                AppTitle = "UGENE 53.1 × OpenCloning — ワークフローランチャー",
                HeaderTitle = "UGENE 53.1 × OpenCloning ワークフローランチャー",
                Subtitle = "ベクター設計ワークフロー（Gibson / Golden Gate / PCR / 制限酵素消化）を選択するか、ツール・設定・オフラインマニュアルを開きます",
                FlowGroup = "① ベクター設計ワークフローを選択（UGENE Workflow Designer で開きます）",
                FlowTitles = new[] {
                    "Gibson アセンブリ（2 フラグメント） — 両端 40 bp の相同配列で環状プラスミドを構築",
                    "Gibson アセンブリ（3 フラグメント） — 3 フラグメントを順に相同組換えで連結",
                    "Golden Gate（2 フラグメント） — BsaI 消化・ライゲーション、酵素切断部位を失った産物を優先",
                    "Golden Gate（3 フラグメント） — 3 フラグメントの Type IIS アセンブリ",
                    "電子 PCR（in silico PCR） — 鋳型 + フォワード/リバースプライマー + 最小アニーリング長",
                    "制限酵素消化 — 酵素リスト + 出力フォルダ（フラグメントごとに GenBank 1 ファイル）"
                },
                FlowDescs = new[] {
                    "開いたら Run workflow をクリックし、ウィザードで Fragment 1 / Fragment 2、相同配列長、産物名を選択します。",
                    "開いたら Run workflow をクリックし、ウィザードで 3 つのフラグメントとパラメータを選択します。",
                    "開いたら Run workflow をクリックし、ウィザードで 2 つのフラグメント、酵素（既定 BsaI）などを選択します。",
                    "開いたら Run workflow をクリックし、ウィザードで 3 つのフラグメントと酵素パラメータを選択します。",
                    "開いたら Run workflow をクリックし、ウィザードで鋳型を選択して Forward / Reverse primer を入力します。",
                    "開いたら Run workflow をクリックし、ウィザードで入力プラスミド、酵素リスト、出力フォルダを選択します。"
                },
                OpenFlowBtn = "選択したワークフローを開く",
                BlankUgeneBtn = "空の UGENE を起動",
                BtnWeb = "ローカル OpenCloning を開く",
                ToolsGroup = "② ツール・設定・マニュアル",
                BtnMcp = "OpenCloning MCP サービスを開始",
                BtnSkills = "スキルのインストール / 更新",
                BtnZcode = "ZCode MCP を設定",
                BtnVscode = "VS Code MCP を設定",
                BtnExamples = "サンプルフラグメントのフォルダを開く",
                BtnManual = "オフラインマニュアルを開く",
                BtnGuide = "利用ガイドを開く",
                BtnRelease = "リリースノートを開く",
                BtnCustom = "カスタマイズ説明を開く",
                StatusReady = "準備完了 · ポータブルパッケージ：",
                StatusWorkflowPrefix = "UGENE を起動し、ワークフローを開いています：",
                StatusWorkflowSuffix = "（Workflow Designer で Run workflow をクリック）",
                StatusBlankLaunched = "空の UGENE を起動しました",
                StatusStartedPrefix = "起動しました：",
                StatusOpenedPrefix = "開きました：",
                ErrTitle = "UGENE × OpenCloning",
                ErrUgeneMissing = "UGENE が見つかりません：\n",
                ErrWorkflowMissing = "ワークフローテンプレートが見つかりません：\n",
                ErrUgeneFailed = "UGENE の起動に失敗しました：\n",
                ErrScriptMissing = "スクリプトが見つかりません：\n",
                ErrStartFailed = "起動に失敗しました：\n",
                ErrPathMissing = "パスが見つかりません：\n",
                ErrOpenFailed = "開くのに失敗しました：\n",
                LangTip = "表示言語"
            };
            d["fr"] = new LangPack
            {
                AppTitle = "UGENE 53.1 × OpenCloning — lanceur de workflows",
                HeaderTitle = "UGENE 53.1 × OpenCloning — lanceur de workflows",
                Subtitle = "Choisissez un workflow de conception de vecteur (Gibson / Golden Gate / PCR / digestion) ou ouvrez les outils, paramètres et manuels hors ligne",
                FlowGroup = "① Choisissez un workflow de conception de vecteur (s'ouvre dans UGENE Workflow Designer)",
                FlowTitles = new[] {
                    "Assemblage Gibson (2 fragments) — deux fragments avec 40 pb d'homologie terminale, plasmide circulaire",
                    "Assemblage Gibson (3 fragments) — assemblage de trois fragments dans l'ordre",
                    "Golden Gate (2 fragments) — digestion-ligation BsaI, privilégie les produits sans sites de l'enzyme",
                    "Golden Gate (3 fragments) — assemblage Type IIS de trois fragments",
                    "PCR in silico — matrice + amorces directes/inverses + longueur d'appariement minimale",
                    "Digestion par enzymes de restriction — enzymes + dossier de sortie (un GenBank par fragment)"
                },
                FlowDescs = new[] {
                    "Après ouverture, cliquez sur Run workflow et choisissez Fragment 1 / Fragment 2, la longueur d'homologie et le nom du produit dans l'assistant.",
                    "Après ouverture, cliquez sur Run workflow et choisissez les trois fragments et les paramètres dans l'assistant.",
                    "Après ouverture, cliquez sur Run workflow et choisissez deux fragments, l'enzyme (BsaI par défaut) et les autres paramètres.",
                    "Après ouverture, cliquez sur Run workflow et choisissez trois fragments et les paramètres d'enzyme.",
                    "Après ouverture, cliquez sur Run workflow, choisissez la matrice et saisissez les amorces Forward / Reverse.",
                    "Après ouverture, cliquez sur Run workflow, choisissez le plasmide d'entrée, les enzymes et le dossier de sortie."
                },
                OpenFlowBtn = "Ouvrir le workflow choisi",
                BlankUgeneBtn = "Lancer UGENE vide",
                BtnWeb = "Ouvrir OpenCloning local",
                ToolsGroup = "② Outils, paramètres et manuels",
                BtnMcp = "Démarrer le service OpenCloning MCP",
                BtnSkills = "Installer / mettre à jour les compétences",
                BtnZcode = "Configurer ZCode MCP",
                BtnVscode = "Configurer VS Code MCP",
                BtnExamples = "Ouvrir le dossier d'exemples",
                BtnManual = "Ouvrir les manuels hors ligne",
                BtnGuide = "Ouvrir le guide portable",
                BtnRelease = "Ouvrir les notes de version",
                BtnCustom = "Ouvrir le manuel des modifications",
                StatusReady = "Prêt · Package portable : ",
                StatusWorkflowPrefix = "UGENE lancé, ouverture du workflow : ",
                StatusWorkflowSuffix = " (cliquez sur Run workflow dans Workflow Designer)",
                StatusBlankLaunched = "UGENE vide lancé",
                StatusStartedPrefix = "Démarré : ",
                StatusOpenedPrefix = "Ouvert : ",
                ErrTitle = "UGENE × OpenCloning",
                ErrUgeneMissing = "UGENE introuvable :\n",
                ErrWorkflowMissing = "Modèle de workflow introuvable :\n",
                ErrUgeneFailed = "Échec du lancement d'UGENE :\n",
                ErrScriptMissing = "Script introuvable :\n",
                ErrStartFailed = "Échec du démarrage :\n",
                ErrPathMissing = "Chemin introuvable :\n",
                ErrOpenFailed = "Échec de l'ouverture :\n",
                LangTip = "Langue de l'interface"
            };
            d["ko"] = new LangPack
            {
                AppTitle = "UGENE 53.1 × OpenCloning — 워크플로 런처",
                HeaderTitle = "UGENE 53.1 × OpenCloning 워크플로 런처",
                Subtitle = "벡터 설계 워크플로(Gibson / Golden Gate / PCR / 제한효소 절단)를 선택하거나 도구, 설정 및 오프라인 매뉴얼을 여세요",
                FlowGroup = "① 벡터 설계 워크플로 선택 (UGENE Workflow Designer에서 열림)",
                FlowTitles = new[] {
                    "Gibson 어셈블리 (2 단편) — 양 끝 40 bp 상동성으로 원형 플라스미드 조립",
                    "Gibson 어셈블리 (3 단편) — 세 단편을 순서대로 상동 조립",
                    "Golden Gate (2 단편) — BsaI 절단-연결, 효소 절단 부위를 잃은 산물 우선",
                    "Golden Gate (3 단편) — 세 단편 Type IIS 어셈블리",
                    "전자 PCR (in silico PCR) — 주형 + 정방향/역방향 프라이머 + 최소 어닐링 길이",
                    "제한효소 절단 — 효소 목록 + 출력 폴더 (단편마다 GenBank 1개)"
                },
                FlowDescs = new[] {
                    "연 후 Run workflow를 클릭하고 마법사에서 Fragment 1 / Fragment 2, 상동성 길이, 산물 이름을 선택하세요.",
                    "연 후 Run workflow를 클릭하고 마법사에서 세 단편과 매개변수를 선택하세요.",
                    "연 후 Run workflow를 클릭하고 마법사에서 두 단편, 효소(기본 BsaI) 등을 선택하세요.",
                    "연 후 Run workflow를 클릭하고 마법사에서 세 단편과 효소 매개변수를 선택하세요.",
                    "연 후 Run workflow를 클릭하고 마법사에서 주형을 선택한 뒤 Forward / Reverse primer를 입력하세요.",
                    "연 후 Run workflow를 클릭하고 마법사에서 입력 플라스미드, 효소 목록, 출력 폴더를 선택하세요."
                },
                OpenFlowBtn = "선택한 워크플로 열기",
                BlankUgeneBtn = "빈 UGENE 실행",
                BtnWeb = "로컬 OpenCloning 열기",
                ToolsGroup = "② 도구, 설정 및 매뉴얼",
                BtnMcp = "OpenCloning MCP 서비스 시작",
                BtnSkills = "스킬 설치 / 업데이트",
                BtnZcode = "ZCode MCP 설정",
                BtnVscode = "VS Code MCP 설정",
                BtnExamples = "예제 단편 폴더 열기",
                BtnManual = "오프라인 매뉴얼 열기",
                BtnGuide = "사용 안내서 열기",
                BtnRelease = "릴리스 노트 열기",
                BtnCustom = "수정 설명 열기",
                StatusReady = "준비 · 포터블 패키지: ",
                StatusWorkflowPrefix = "UGENE 실행 완료, 워크플로 여는 중: ",
                StatusWorkflowSuffix = " (Workflow Designer에서 Run workflow 클릭)",
                StatusBlankLaunched = "빈 UGENE 실행 완료",
                StatusStartedPrefix = "시작됨: ",
                StatusOpenedPrefix = "열림: ",
                ErrTitle = "UGENE × OpenCloning",
                ErrUgeneMissing = "UGENE을 찾을 수 없습니다:\n",
                ErrWorkflowMissing = "워크플로 템플릿을 찾을 수 없습니다:\n",
                ErrUgeneFailed = "UGENE 실행 실패:\n",
                ErrScriptMissing = "스크립트를 찾을 수 없습니다:\n",
                ErrStartFailed = "시작 실패:\n",
                ErrPathMissing = "경로를 찾을 수 없습니다:\n",
                ErrOpenFailed = "열기 실패:\n",
                LangTip = "인터페이스 언어"
            };
            d["de"] = new LangPack
            {
                AppTitle = "UGENE 53.1 × OpenCloning — Workflow-Launcher",
                HeaderTitle = "UGENE 53.1 × OpenCloning Workflow-Launcher",
                Subtitle = "Wählen Sie einen Vektor-Design-Workflow (Gibson / Golden Gate / PCR / Digest) oder öffnen Sie Werkzeuge, Einstellungen und Offline-Handbücher",
                FlowGroup = "① Vektor-Design-Workflow wählen (öffnet im UGENE Workflow Designer)",
                FlowTitles = new[] {
                    "Gibson-Assemblierung (2 Fragmente) — zwei Fragmente mit 40 bp terminaler Homologie, zirkuläres Plasmid",
                    "Gibson-Assemblierung (3 Fragmente) — drei Fragmente nacheinander assemblieren",
                    "Golden Gate (2 Fragmente) — BsaI-Verdau-Ligation, Produkte ohne Enzymschnittstellen bevorzugt",
                    "Golden Gate (3 Fragmente) — Type-IIS-Assemblierung aus drei Fragmenten",
                    "In-silico-PCR — Template + Vorwärts-/Rückwärtsprimer + minimale Annealing-Länge",
                    "Restriktionsverdau — Enzyme + Ausgabeordner (ein GenBank pro Fragment)"
                },
                FlowDescs = new[] {
                    "Nach dem Öffnen auf Run workflow klicken und im Assistenten Fragment 1 / Fragment 2, Homologielänge und Produktnamen wählen.",
                    "Nach dem Öffnen auf Run workflow klicken und im Assistenten die drei Fragmente und Parameter wählen.",
                    "Nach dem Öffnen auf Run workflow klicken und im Assistenten zwei Fragmente, Enzym (Standard BsaI) und weitere Parameter wählen.",
                    "Nach dem Öffnen auf Run workflow klicken und im Assistenten drei Fragmente und Enzymparameter wählen.",
                    "Nach dem Öffnen auf Run workflow klicken, Template wählen und Forward / Reverse Primer eingeben.",
                    "Nach dem Öffnen auf Run workflow klicken, Eingabeplasmid, Enzyme und Ausgabeordner wählen."
                },
                OpenFlowBtn = "Gewählten Workflow öffnen",
                BlankUgeneBtn = "Leeres UGENE starten",
                BtnWeb = "Lokales OpenCloning öffnen",
                ToolsGroup = "② Werkzeuge, Einstellungen und Handbücher",
                BtnMcp = "OpenCloning MCP-Dienst starten",
                BtnSkills = "Skills installieren / aktualisieren",
                BtnZcode = "ZCode MCP konfigurieren",
                BtnVscode = "VS Code MCP konfigurieren",
                BtnExamples = "Beispiel-Fragmentordner öffnen",
                BtnManual = "Offline-Handbücher öffnen",
                BtnGuide = "Portable-Anleitung öffnen",
                BtnRelease = "Release Notes öffnen",
                BtnCustom = "Änderungshandbuch öffnen",
                StatusReady = "Bereit · Portables Paket: ",
                StatusWorkflowPrefix = "UGENE gestartet, Workflow wird geöffnet: ",
                StatusWorkflowSuffix = " (im Workflow Designer auf Run workflow klicken)",
                StatusBlankLaunched = "Leeres UGENE gestartet",
                StatusStartedPrefix = "Gestartet: ",
                StatusOpenedPrefix = "Geöffnet: ",
                ErrTitle = "UGENE × OpenCloning",
                ErrUgeneMissing = "UGENE nicht gefunden:\n",
                ErrWorkflowMissing = "Workflow-Vorlage nicht gefunden:\n",
                ErrUgeneFailed = "UGENE konnte nicht gestartet werden:\n",
                ErrScriptMissing = "Skript nicht gefunden:\n",
                ErrStartFailed = "Start fehlgeschlagen:\n",
                ErrPathMissing = "Pfad nicht gefunden:\n",
                ErrOpenFailed = "Öffnen fehlgeschlagen:\n",
                LangTip = "Oberflächensprache"
            };
            return d;
        }

        private string DetectLanguage()
        {
            try
            {
                string savedPath = Path.Combine(root, "launcher_language.txt");
                if (File.Exists(savedPath))
                {
                    string code = File.ReadAllText(savedPath).Trim();
                    if (packs.ContainsKey(code)) return code;
                }
            }
            catch { }
            try
            {
                string name = CultureInfo.InstalledUICulture.Name;
                if (string.IsNullOrEmpty(name)) name = CultureInfo.CurrentUICulture.Name;
                name = (name ?? "").ToLowerInvariant();
                if (name.StartsWith("zh"))
                {
                    if (name.Contains("tw") || name.Contains("hk") || name.Contains("mo") || name.Contains("hant"))
                        return "zh-TW";
                    return "zh-CN";
                }
                if (name.StartsWith("ru")) return "ru";
                if (name.StartsWith("ja")) return "ja";
                if (name.StartsWith("fr")) return "fr";
                if (name.StartsWith("ko")) return "ko";
                if (name.StartsWith("de")) return "de";
            }
            catch { }
            return "en";
        }

        private void SaveLanguage(string code)
        {
            try
            {
                File.WriteAllText(Path.Combine(root, "launcher_language.txt"), code);
            }
            catch { }
        }

        private void LangBox_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (suppressLangEvent) return;
            int i = langBox.SelectedIndex;
            if (i < 0 || i >= langCodes.Length) return;
            string code = langCodes[i];
            if (code == currentLang) return;
            currentLang = code;
            SaveLanguage(code);
            ApplyLanguage(code);
        }

        private void ApplyLanguage(string code)
        {
            LangPack p = packs[code];
            Text = p.AppTitle;
            headerTitle.Text = p.HeaderTitle;
            subtitle.Text = p.Subtitle;
            langLabel.Text = "Language";
            tips.SetToolTip(langBox, p.LangTip);
            tips.SetToolTip(langLabel, p.LangTip);
            if (code == "zh-CN") langLabel.Text = "界面语言";
            else if (code == "zh-TW") langLabel.Text = "介面語言";
            else if (code == "ru") langLabel.Text = "Язык";
            else if (code == "tr") langLabel.Text = "Dil";
            flowGroup.Text = p.FlowGroup;
            toolsGroup.Text = p.ToolsGroup;
            openFlowBtn.Text = p.OpenFlowBtn;
            blankUgeneBtn.Text = p.BlankUgeneBtn;
            webBtn.Text = p.BtnWeb;
            int sel = flowList.SelectedIndex;
            flowList.BeginUpdate();
            flowList.Items.Clear();
            flowList.Items.AddRange(p.FlowTitles);
            flowList.SelectedIndex = sel >= 0 && sel < p.FlowTitles.Length ? sel : 0;
            flowList.EndUpdate();
            UpdateFlowDesc();
            foreach (var b in toolButtons)
            {
                string key = b.Tag as string;
                if (key == "BtnMcp") b.Text = p.BtnMcp;
                else if (key == "BtnSkills") b.Text = p.BtnSkills;
                else if (key == "BtnZcode") b.Text = p.BtnZcode;
                else if (key == "BtnVscode") b.Text = p.BtnVscode;
                else if (key == "BtnExamples") b.Text = p.BtnExamples;
                else if (key == "BtnManual") b.Text = p.BtnManual;
                else if (key == "BtnGuide") b.Text = p.BtnGuide;
                else if (key == "BtnRelease") b.Text = p.BtnRelease;
                else if (key == "BtnCustom") b.Text = p.BtnCustom;
            }
            status.Text = p.StatusReady + root;
        }

        private void AddToolButton(FlowLayoutPanel panel, string key, EventHandler handler)
        {
            var btn = new Button
            {
                Text = key,
                Tag = key,
                Width = 205,
                Height = 34,
                Margin = new Padding(3)
            };
            btn.Click += handler;
            panel.Controls.Add(btn);
            toolButtons.Add(btn);
        }

        private void UpdateFlowDesc()
        {
            var p = packs[currentLang];
            int i = flowList.SelectedIndex;
            if (i >= 0 && i < p.FlowDescs.Length) flowDesc.Text = p.FlowDescs[i];
        }

        private void OpenSelectedFlow()
        {
            int i = flowList.SelectedIndex;
            if (i < 0 || i >= flowFiles.Length) return;
            LaunchUgene(flowFiles[i]);
        }

        private void LaunchUgene(string uwlRelative)
        {
            var p = packs[currentLang];
            try
            {
                string exe = Path.Combine(root, "UGENE", "ugeneui.exe");
                if (!File.Exists(exe))
                {
                    MessageBox.Show(p.ErrUgeneMissing + exe, p.ErrTitle, MessageBoxButtons.OK, MessageBoxIcon.Error);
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
                string outputDir = Path.Combine(root, "workflow_output");
                try { Directory.CreateDirectory(outputDir); } catch { }
                psi.EnvironmentVariables["UGENE_WORKFLOW_OUTPUT_DIR"] = outputDir;
                if (!string.IsNullOrEmpty(uwlRelative))
                {
                    string uwl = Path.Combine(root, uwlRelative);
                    if (!File.Exists(uwl))
                    {
                        MessageBox.Show(p.ErrWorkflowMissing + uwl, p.ErrTitle, MessageBoxButtons.OK, MessageBoxIcon.Error);
                        return;
                    }
                    // Passing -workflow-output-dir sets workflowOutputPath before the workflow view opens,
                    // which skips UGENE's blocking "Choose Output Directory" startup dialog.
                    psi.Arguments = "\"" + uwl + "\" -workflow-output-dir \"" + outputDir + "\"";
                    status.Text = p.StatusWorkflowPrefix + Path.GetFileName(uwl) + p.StatusWorkflowSuffix;
                }
                else
                {
                    psi.Arguments = "-workflow-output-dir \"" + outputDir + "\"";
                    status.Text = p.StatusBlankLaunched;
                }
                Process.Start(psi);
            }
            catch (Exception ex)
            {
                MessageBox.Show(p.ErrUgeneFailed + ex.Message, p.ErrTitle, MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void LaunchBat(string batName)
        {
            var p = packs[currentLang];
            try
            {
                string bat = Path.Combine(root, batName);
                if (!File.Exists(bat))
                {
                    MessageBox.Show(p.ErrScriptMissing + bat, p.ErrTitle, MessageBoxButtons.OK, MessageBoxIcon.Error);
                    return;
                }
                Process.Start(new ProcessStartInfo { FileName = bat, WorkingDirectory = root, UseShellExecute = true });
                status.Text = p.StatusStartedPrefix + batName;
            }
            catch (Exception ex)
            {
                MessageBox.Show(p.ErrStartFailed + ex.Message, p.ErrTitle, MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void OpenPath(string path)
        {
            var p = packs[currentLang];
            try
            {
                if (!File.Exists(path) && !Directory.Exists(path))
                {
                    MessageBox.Show(p.ErrPathMissing + path, p.ErrTitle, MessageBoxButtons.OK, MessageBoxIcon.Error);
                    return;
                }
                Process.Start(new ProcessStartInfo { FileName = path, UseShellExecute = true });
                status.Text = p.StatusOpenedPrefix + path;
            }
            catch (Exception ex)
            {
                MessageBox.Show(p.ErrOpenFailed + ex.Message, p.ErrTitle, MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }
    }
}
