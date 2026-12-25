# UGENE 53.1 + OpenCloning + Geneious-style Portable — Release Notes v1.0.0

发布日期：2026-12-25
基线：UGENE 53.1 official Windows portable（GPL-2.0）+ OpenCloning 3.5.0（MIT）

## 这个包是什么

面向载体设计（vector design / plasmid construction）的 UGENE 便携增强版：
UGENE 53.1 + OpenCloning 3.5.0（桥接 + 本地网页版）+ 独立的 in-silico 克隆桥接层 + 6 个向导式工作流
+ Geneious Prime 风格配色与陌生化设置 + `vector-design` / `plasmid-map` 技能 + 可选 MCP server
+ 8 语言图形启动器。

针对的问题：UGENE 在序列分析、比对、NGS、系统发育和共享库方面很强，但**载体设计/克隆模拟
功能薄弱**（缺少 Gibson、Golden Gate、Gateway、克隆引物设计、克隆谱系等）；同时 Geneious
用户迁移到 UGENE 时，默认注释配色和标签页布局不熟悉。本包把这两块补齐：

1. **整合 OpenCloning 3.5.0**（MIT，开源 in-silico 克隆后端）作为 UGENE Workflow Designer
   外部工具，支持 Gibson 组装、Golden Gate / 酶切连接、PCR、限制性酶切；
   输入输出均为 GenBank，保留注释。
2. **加入 Geneious Prime 配色主题**（由 Geneious 默认色表整理为 78 组/84 类型双拼写）
   及适合 Geneious 迁移用户的窗口设置（多文档非标签页、96 DPI 小字体启动器）。

## 包内组成

```
UGENE-53.1-OpenCloning-Geneious-Portable-v1.0.0/
├── UGENE-OpenCloning-Launcher.exe   图形启动器（6 流程 / 本地网页 / 工具 / 手册；8 种界面语言）
├── 启动UGENE-OpenCloning.bat        启动 UGENE（QT_FONT_DPI=96，多文档窗口模式，自动设置 workflow_output）
├── 启动OpenCloningWeb.bat          启动本地 OpenCloning 网页版（FastAPI + 内置 React 前端，自动开浏览器）
├── 启动OpenCloningMCP.bat          启动 OpenCloning MCP server (http://localhost:8002/mcp)
├── 安装vector-design技能.bat       安装 vector-design + plasmid-map 技能到用户目录
├── 配置ZCode-MCP.bat              把 OpenCloning MCP 写入 ZCode 用户配置（先备份）
├── 配置VSCode-MCP.bat             把 OpenCloning MCP 写入 VS Code 用户 mcp.json（先备份）
├── 创建快捷方式.bat                生成相对路径快捷方式：UGENE + OpenCloning / OpenCloning MCP / OpenCloning Web / 流程启动器
├── workflow_output/                工作流默认输出目录（启动器/bat 自动创建；每次运行一个子目录）
├── manual/                        离线手册（UGENE 用户手册 740 页 + OpenCloning 文档 + 修改说明 + 技能）
├── README-Portable.md              使用说明
├── RELEASE_NOTES.md                本文件
├── THIRD_PARTY_LICENSES/           OpenCloning MIT 许可证等
├── icons/                           ugene.ico、opencloning.ico（快捷方式图标）
└── UGENE/                          UGENE 53.1 portable（已换肤）
    ├── UGENE.ini                   Geneious 配色 + 非标签页窗口 + 其它便携定制
    ├── CustomExternalToolConfig/opencloning_bridge.xml
    ├── ExternalToolConfig/oc_*.etc 6 个 OpenCloning 外部工具元素
    ├── data/workflow_samples/OpenCloning/*.uwl  6 个向导式工作流模板
    └── opencloning/
        ├── bridge/                 oc-bridge.exe + opencloning_bridge.py
        ├── runtime/python/         独立 Python 3.12.16 + 完整内置 opencloning 3.5.0（非 editable）+ opencloning-mcp
        ├── web/                    本地 OpenCloning 网页版（opencloning_web.py + frontend/ 构建产物）
        ├── workflows/              模板副本
        ├── examples/               frag1.gb, frag2.gb, pcr_template.gb, demo_vector.gb
        ├── skill/
        │   ├── vector-design/      载体设计技能（SKILL.md + scripts/vd.py）
        │   └── plasmid-map/        Geneious 风格载体图渲染器技能
        └── mcp/                    MCP 配置示例、注册脚本、说明
```

## 较官方 UGENE 53.1 的修改

### A. Geneious 风格配色与界面适配（源自 geneious-compat 项目）
- `UGENE.ini [annotation_settings]`：84 类型注释配色（78 个显示组），同时写入
  GenBank 原始 key（`promoter`、`terminator`、`TATA_signal` 等）和 UGENE 内部 visual name
  （`Promoter Eukaryotic`、`TATA Signal` 等），文件名导入和 UGENE 内新建注释都能命中；
  `source` 默认可见并显示 Geneious 蓝。
- 已知借用色：`RBS`/`oriT` 使用 `rep_origin` 蓝 `#50B3FF`；`-10/-35 Signal` 使用
  `misc_signal` 粉 `#FF7396`；`insertion_seq`/`mobile_element` 使用琥珀 `#E7960A`；
  6 个仅大小写不同的 visual name 组因 Windows QSettings 大小写不敏感而有意省略
  （文件导入走 lowercase key 组，完整覆盖）。
- 多文档窗口：`tabbed_windows=false`，每个视图独立 MDI 窗口，便于「环形图 + 序列」并排；
  恢复标签页：Window → Window layout → Tabbed documents。
- 小字体启动器：根目录 `启动UGENE-OpenCloning.bat`（及 `UGENE/launcher_smallfont.bat`）
  设置 `QT_FONT_DPI=96`，适配 150% Windows 缩放。
- `UGENE/README-CHANGES.txt` 保留了此前的修改说明。

### B. OpenCloning 3.5.0 整合（新增）
- `oc-bridge.exe`（C# launcher）+ `opencloning_bridge.py`：进程内调用 OpenCloning FastAPI
  端点（`fastapi.testclient.TestClient`），无需常驻服务与端口；含 GenBank LOCUS 行归一化
  回退解析（兼容 UGENE/ApE 非标准 LOCUS）。
- 6 个 UGENE 外部工具元素（Elements → Custom Elements with External Tools）：
  OpenCloning Gibson Assembly、Gibson Assembly (3 fragments)、Golden Gate、Golden Gate
  (3 fragments)、PCR、Restriction Digest。
- 6 个向导式工作流（Samples → OpenCloning）：2/3 片段 Gibson、2/3 片段 Golden Gate、PCR、
  酶切；向导里可选片段文件、参数和输出，运行结果写 GenBank 回 UGENE。
- 打包独立 Python 3.12.16 运行时（python-build-standalone）与 OpenCloning 3.5.0 依赖
  （pydna、primer3-py、biopython 等），不依赖目标机器预装 Python。
- **可移植性修复**：runtime 中 `opencloning` 改为完整内置包（复制到 `Lib/site-packages/opencloning`，
  移除指向源码目录的 editable `.pth`），换机器/移动目录不再依赖 `sources/OpenCloning`。

### C. 本地 OpenCloning 网页版、多语言启动器与界面修复（本次更新）
- **本地 OpenCloning 网页版**：从源码构建 React 前端（约 13 MB）并打包后端；启动器新增
  “打开本地 OpenCloning 网页”按钮，根目录新增 `启动OpenCloningWeb.bat` 与 `OpenCloning Web.lnk`。
  默认 `http://127.0.0.1:8000/`（端口占用自动顺延），自动打开浏览器；pLannotate/Assembler 默认关闭。
- **启动器 8 种界面语言**：右上角下拉框，顺序为 `English`、`简体中文`、`繁體中文`、`Русский`、
  `日本語`、`Français`、`한국어`、`Deutsch`（标题/流程/说明/按钮/状态/错误全部本地化）；
  首次按 Windows 界面语言自动选择，切换后写入 `launcher_language.txt`，下次启动沿用。
- **工作流“找不到界面”修复（两处）**：
  1. 修正启动器 `flowFiles` 路径缺少 `UGENE\` 前缀（`opencloning\workflows\...` →
     `UGENE\opencloning\workflows\...`），之前点击按钮报“工作流模板不存在”；
  2. 启动器/`启动UGENE-OpenCloning.bat` 传入 `-workflow-output-dir <包>\workflow_output` 并设置
     `UGENE_WORKFLOW_OUTPUT_DIR`，消除打开流程时阻塞向导的 `Choose Output Directory` 模态框。
- 快捷方式新增 `OpenCloning Web.lnk`；全部仍为相对路径（整包移动仍可解析）。
- 启动器主按钮重新排布，新增本地 OpenCloning 按钮并缩短全部语言按钮文字避免截断。

### D. 自动化与 AI 辅助（新增）
- `vector-design` 技能（项目源 `skill/vector-design/`）：SOP、命令速查、错误处理，
  `scripts/vd.py` 自动定位便携包并调用 bridge / `plasmid-map`。
- `plasmid-map` 技能（Geneious 风格载体图 SVG+PNG 渲染，纯 Python 标准库）随包附带。
- 可选 OpenCloning MCP server（`opencloning-mcp 0.1.0` + `mcp 2.3.0`，SQLite 存策略）：
  `启动OpenCloningMCP.bat` 起 `http://localhost:8002/mcp`；含 `register_zcode_mcp.py`
  与 `register_vscode_mcp.py` 一键注册脚本；已内置本地补丁修复 mcp 2.3/2.4 下
  `POST /mcp` 421 Invalid Host header 的问题。
- 已实测：MCP initialize 返回 200；`vector-design`/`vd.py doctor` 正常；ZIP 解压到新目录后
  bridge 与 vd.py 正常。

## 验证摘要

- `tests/smoke_test.py`：doctor / info / digest / Gibson / golden gate / PCR 全部通过。
- UGENE GUI 端到端：Gibson 2 片段（140 bp circular，~4 s）、PCR（22 bp，引物参数生效）、
  Restriction Digest（EcoRI+BamHI → 2 片段写入输出文件夹）。
- Samples 面板列出 6 个 OpenCloning 模板；Elements 面板列出 6 个外部工具元素；整包改名后
  重启仍识别（相对路径与 UGENE.ini 清理）。
- `tests/e2e_gui_test.py`：8 语言顺序/切换/保存/重启保持/恢复默认全部通过；6 个流程按钮均在
  3.7–4.5 秒内直接打开对应向导窗口（无 Choose Output Directory 阻塞、无缺失弹窗）；本地 OpenCloning
  按钮可启动网页服务并返回 200。
- `tests/e2e_test.py`：新增验证 runtime 从 dist 内导入 opencloning、启动器 exe 内嵌 8 语言与
  `-workflow-output-dir`、本地网页前端/`config.json`/酶列表/version API，全部通过。
- 本地 OpenCloning 网页用 Playwright(Edge) 实测渲染完整界面，无控制台错误。
- Release ZIP：CRC 校验通过；解压到全新目录后 `oc-bridge.exe doctor` 与 `vd.py doctor` 正常。

## 已知限制

- 节点间以 GenBank 传递序列，OpenCloning 的粘性末端 overhang 元数据不写入 GenBank；
  酶切连接组装请用 Golden Gate 工作流（输入未切片段+酶），不要把 Digest 输出直接串到
  sticky-end Ligation。
- MCP server 为官方实验包（proof-of-concept），接口可能变化；使用前须先启动
  `启动OpenCloningMCP.bat`，地址用 `http://localhost:8002/mcp`。
- pLannotate 自动注释需要外部服务，离线包不包含；本地 OpenCloning 网页中的 pLannotate 与实验性
  Assembler 默认关闭；Addgene/NCBI 外部导入需要联网。CRISPR 目前仅有 OpenCloning HDR 模拟
  （需给定 guide），无 guide 设计/评分；不支持 AutoBuild、云协作/审计。
- 本包为 in-silico 设计辅助，不替代湿实验验证。
- 后续计划（P1）：bridge 增加克隆引物设计、Gateway、同源重组等命令及对应向导模板。

## 许可证与致谢

- UGENE 53.1：GPL-2.0（见 `UGENE/LICENSE.txt`、`UGENE/LICENSE.3rd_party.txt`）；本包是
  基于官方 UGENE 53.1 Windows portable 的社区修改版，非 UniPro 官方发布。
- OpenCloning 3.5.0：MIT（见 `THIRD_PARTY_LICENSES/OpenCloning-LICENSE.txt`）。
- Python 3.12.16 运行时：PSF License；其余依赖（pydna、biopython、primer3-py、fastapi、
  mcp 等）各自遵循其开源许可证。
- Geneious Prime 商标归其权利人所有；配色表依据公开资料与日常使用观感整理，仅为便于迁移的
  近似主题，与 Geneious 官方无关联。
