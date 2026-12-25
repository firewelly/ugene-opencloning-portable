# UGENE × OpenCloning + Geneious 配色 — 全部修改说明（Customization Manual）

版本：v1.0.0（2026-12-25）  
基线：UGENE 53.1 官方 Windows portable（GPL-2.0） + OpenCloning 3.5.0（MIT）  
性质：非官方社区增强便携包，不修改 UGENE C++ 源代码，全部通过配置、外部工具、
独立桥接程序、脚本与文档实现。

---

## 1. 修改总览

本发布包把此前两个项目的成果合并在一起：

| 来源 | 内容 | 在本包中的位置 |
|---|---|---|
| `geneious-compat` 项目 | Geneious Prime 配色主题、多文档窗口、小字体启动器、载体图渲染器、限制性内切酶分析 | `UGENE/UGENE.ini`、`UGENE/launcher_smallfont.bat`、`skill/plasmid-map/` |
| `ugene-opencloning` 项目 | OpenCloning 3.5.0 整合、桥接 CLI、6 个向导式工作流、独立 Python runtime、vector-design 技能、OpenCloning MCP、启动器与快捷方式 | `UGENE/opencloning/`、`UGENE/ExternalToolConfig/`、`UGENE/data/workflow_samples/OpenCloning/`、`skill/vector-design/`、`UGENE-OpenCloning-Launcher.exe` |
| 官方上游 | UGENE 53.1 portable、OpenCloning 3.5.0、UGENE 用户手册（ugeneunipro/docs）、OpenCloning 文档 | `UGENE/`、`manual/UGENE/`、`manual/OpenCloning/` |

所有路径均为相对路径：整个文件夹可以改名、换盘或拷贝到其它 Windows 机器使用
（重命名为便携包中的 `UGENE.ini` 已清理机器相关路径/history，外部工具路径走相对解析）。

---

## 2. Geneious 兼容定制（配置级，不改源码）

### 2.1 注释配色主题
- 颜色依据 Geneious Prime 2027.0.2 默认色表（127 个类型）整理为 **84 个类型 / 78 个显示组**；
  同时写入 `UGENE/UGENE.ini` 的 `[annotation_settings]`，每类型两条：
  `color`（浅色背景）与 `color_dark`（深色背景，按 UGENE 的 HSV 公式自动推导）。
- **双拼写**：UGENE 按注释 name 字符串（大小写敏感）查找颜色：
  - 从 GenBank 文件载入的注释使用原始 key（`promoter`、`terminator`、`TATA_signal`、
    `-10_signal`、`insertion_seq`、`CAAT_singal` 等）；
  - 在 UGENE 内新建的注释使用 visual name（`Promoter Eukaryotic`、`TATA Signal`、
    `-10 Signal` 等）。
  两组都写入，所以文件载入和新建注释都能配色。
- 共 156 行有效 `color/color_dark` 设置；与源 `D:\bin\ugene\app\UGENE.ini` 逐行一致。
- **借用色**（Geneious 无专用色或色表未列出）：
  - `RBS` / `oriT` → `rep_origin` 蓝 `#50B3FF`
  - `-10_signal` / `-35_signal` → `misc_signal` 粉 `#FF7396`
  - `insertion_seq` / `mobile_element` → 琥珀 `#E7960A`
- **大小写折叠**：Windows QSettings 的 ini 键大小写不敏感，6 个仅大小写不同的 visual name
  （Promoter/Terminator/Enhancer/Primer/Attenuator/Conflict）在 UGENE 退出时会合并丢失，
  故有意省略；文件载入走 lowercase GenBank key 组（完整保留）。
- `source` 注释默认可见（UGENE 默认隐藏），颜色 Geneious 蓝 `#0000FF`。

### 2.2 界面与窗口
- `[user_apps] tabbed_windows=false`：多文档窗口模式（每个视图独立 MDI 窗口）；
  配合 Window → Tile windows 可并排「环形图 + 序列」。恢复默认：Window → Window layout → Tabbed documents。
- **96 DPI 小字体**：`启动UGENE-OpenCloning.bat` 与 `UGENE/launcher_smallfont.bat` 设置
  `QT_FONT_DPI=96`，适配 Windows 150% 缩放（UGENE 无单独字体大小设置）。
- 其它保留项：`UGENE/README-CHANGES.txt` 记录此前修改；`UGENE.ini` 中其余
  便携设置（历史记录、路径等已在打包时清理）。

---

## 3. OpenCloning 3.5.0 整合（本次新增）

### 3.1 架构
```
UGENE Workflow Designer 外部工具（.etc）
  → %UCUST_OPENCLONING_BRIDGE%  →  oc-bridge.exe
  → 内置 Python 3.12（runtime\python）
  →  opencloning_bridge.py
  →  fastapi.testclient.TestClient(opencloning.main:app)  ← 进程内调用，无端口/无服务
  → 写 GenBank + 可选 JSON 报告
```
- `oc-bridge.exe`：C#（.NET Framework 4）小型启动器，相对自身位置定位 bundled Python 与脚本，
  透传参数与退出码。
- 独立 Python 3.12.16（python-build-standalone）+ opencloning 3.5.0（pydna、primer3-py、
  biopython、fastapi 等预装）。无需目标机器 Python。
- 支持命令：`doctor`、`info`、`digest`、`gibson`、`restriction-ligation`、`ligation`、`pcr`。
- 关键修复：UGENE 节点间临时 GenBank 的 LOCUS 行格式为
  `LOCUS name 31 bp    template linear  DNA ...`，Biopython/pydna 会报
  `Could not determine molecule_type for seq_type template`；bridge 先归一化 LOCUS 行
  （`_normalize_genbank_locus`）再回退 Biopython 解析。

### 3.2 UGENE 外部工具与向导式工作流
- `UGENE/CustomExternalToolConfig/opencloning_bridge.xml`：自定义外部工具 `opencloning_bridge`
  （`executableFullPath` 相对 XML 目录 `../opencloning/bridge/oc-bridge.exe`）。
- 6 个 `.etc`（`UGENE/ExternalToolConfig/`）→ Elements → Custom Elements with External Tools：
  - `oc_gibson`、`oc_gibson3`：Gibson 组装（2/3 片段）
  - `oc_golden_gate`、`oc_golden_gate3`：Golden Gate / 酶切连接（2/3 片段）
  - `oc_pcr`：电子 PCR
  - `oc_digest`：限制性酶切（`Output_dir_URL` 输出文件夹，Dashboard 显示文件夹入口）
- 6 个向导式 `.uwl`（`UGENE/data/workflow_samples/OpenCloning/`，Samples → OpenCloning）：
  01_gibson_2frag、02_gibson_3frag、03_golden_gate_2frag、04_golden_gate_3frag、
  05_pcr、06_restriction_digest。向导页依次选片段文件、填参数、设输出。
- 示例片段：`UGENE/opencloning/examples/`（frag1/frag2 用于 Gibson，pcr_template 用于 PCR，
  demo_vector 用于酶切）。

### 3.3 已知限制
- 节点间用 GenBank 传序列，OpenCloning 的粘性末端 overhang 元数据不保存到 GenBank：
  酶切连接组装请用 Golden Gate 模板（输入未切片段+酶），不要把 Digest 输出直接串到
  sticky-end Ligation；`ligation` 命令仅保留 CLI/脚本级用法。
- pLannotate 自动注释需外网服务；CRISPR 仅 OpenCloning HDR 模拟（需用户给 guide），
  无 guide 设计/评分；不支持 AutoBuild、交互式图谱编辑、云协作/审计。
- 后续 P1 计划（未实现）：bridge 增加引物设计（simple_pair/gibson/hr/ebic）、Gateway BP/LR、
  同源重组/In-Fusion/In-Vivo、统一策略 JSON 输出及对应向导模板。

---

## 4. 技能、MCP 与 AI 辅助

- `skill/vector-design/`：载体设计技能 SOP + `scripts/vd.py`（自动定位便携包、bridge 透传、
  info、调用 plasmid-map 渲染、templates/examples）。安装后技能名 `vector-design`。
- `skill/plasmid-map/`：Geneious 风格载体图 SVG/PNG 渲染器（无第三方依赖，stdlib）。
  `vd.py map` 会优先使用便携包内的这份副本。
- `UGENE/opencloning/mcp/`：内置 `opencloning-mcp 0.1.0` + `mcp 2.3.0`（SQLite 存策略）；
  `启动OpenCloningMCP.bat` 前台运行于 `http://localhost:8002/mcp`；已本地修复 mcp 2.3/2.4
  因 `allowed_hosts` 为空导致 `POST /mcp` 返回 421 Invalid Host header 的问题。
  `配置ZCode-MCP.bat` / `配置VSCode-MCP.bat` 分别合并写入 ZCode（先备份）与 VS Code 用户配置。
- 说明：技能与 CLI 不依赖 MCP；MCP 为可选增强（官方实验包，接口可能变化）。

---

## 5. 启动器、图标与快捷方式

- **流程启动器** `UGENE-OpenCloning-Launcher.exe`（C# WinForms，源码 `launcher/Launcher.cs`）：
  界面可选择：
  - 6 个载体设计流程（在 UGENE Workflow Designer 中打开对应 `.uwl`，点击 Run workflow 跑向导）
  - 直接启动 UGENE 空白工作台
  - 启动 OpenCloning MCP 服务、安装/更新技能、配置 ZCode MCP、配置 VS Code MCP
  - 打开示例文件夹、离线手册、使用说明、Release Notes、全部修改说明
- **图标**：`icons/ugene.ico`（UGENE 官方图标）、`icons/opencloning.ico`（由 OpenCloning
  logo512 转换，256/128/64/48/32/24/16 多尺寸）、`icons/opencloning.png`。
- **相对路径快捷方式**：`create_shortcuts.py` + `创建快捷方式.bat`（由 bundled Python 运行，
  WScript.Shell 生成后写入 `RELATIVE_PATH` 并设置 HasRelativePath 标志）：
  - `UGENE + OpenCloning.lnk` → `启动UGENE-OpenCloning.bat`（UGENE 图标）
  - `OpenCloning MCP.lnk` → `启动OpenCloningMCP.bat`（OpenCloning 图标）
  - `流程启动器.lnk` → `UGENE-OpenCloning-Launcher.exe`（UGENE 图标）
  便携包根目录下的快捷方式纯相对路径，整个包移动后仍可用；桌面快捷方式由脚本按当前
  位置生成（包移动后重跑 `创建快捷方式.bat` 即可刷新）。

---

## 6. 离线手册（`manual/`）

- `manual/index.html`：统一门户 + 标题搜索（`search-index.js`，782 个页面条目）。
- `manual/UGENE/`：UGENE 官方用户手册（ugeneunipro/docs 源，740 页 Markdown 渲染为 HTML，
  配图随包）。
- `manual/OpenCloning/`：OpenCloning 官方文档（32 页 + assets 图片/GIF）以及 6 篇源码包 README
  （opencloning / opencloning-mcp / opencloning-cli / opencloning-db / python backend / 项目 README）。
- `manual/customizations/index.html`：本文件（全部修改说明）。
- `manual/release-notes/index.html`、`manual/portable-guide/index.html`、`manual/skills/`：
  Release Notes、便携使用指南、两个技能说明。
- 构建脚本：`scripts/build_manual.py`（使用 Python-Markdown 渲染，清洗/重写内部链接）。

---

## 7. 验证记录

- `tests/smoke_test.py`：doctor/info/digest/gibson/restriction-ligation/pcr 全部通过。
- UGENE GUI 端到端：
  - Gibson 2 片段 → 140 bp 环状质粒，Dashboard 成功；
  - PCR → 22 bp 产物（向导引物参数生效）；
  - Restriction Digest（EcoRI+BamHI）→ 2 个片段写入输出文件夹，Dashboard 显示文件夹。
- 面板：Samples→OpenCloning 列出 6 个模板；Elements 列出 6 个外部工具元素。
- 便携包改名后重启仍识别；相对路径快捷方式在目录改名后仍可解析（测试验证）。
- MCP server：`POST /mcp` initialize 返回 200；`启动OpenCloningMCP.bat` 可启动。
- Release ZIP：CRC 校验通过；解压到新目录后 bridge / vd.py 正常工作。

---

## 8. 上游提交

- 公开源码仓库：https://github.com/firewelly/ugene-opencloning-portable
- Release v1.0.0：https://github.com/firewelly/ugene-opencloning-portable/releases/tag/v1.0.0
- UGENE 上游 issue（feature proposal，说明载体设计薄弱 → 整合 OpenCloning + Geneious 配色）：
  https://github.com/ugeneunipro/ugene/issues/2054
- 许可证：UGENE GPL-2.0；OpenCloning MIT；Python 及其依赖各自开源许可；Geneious 为其权利人商标，
  配色主题为迁移便利的近似主题，与 Geneious 无关联。
