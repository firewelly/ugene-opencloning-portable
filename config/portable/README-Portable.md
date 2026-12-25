# UGENE + OpenCloning Portable — 使用说明

这是一个可整体拷贝/移动的 Windows 便携包：**UGENE 53.1**（序列分析 / Workflow Designer）+
**OpenCloning 3.5.0**（in-silico 载体设计：Gibson / Golden Gate / PCR / 酶切连接等；含本地网页版）+
`vector-design` / `plasmid-map` 技能 + 可选 OpenCloning MCP server；附带 Geneious 风格配色主题。

## 目录里有什么

```
UGENE-OpenCloning-Portable\
├── UGENE-OpenCloning-Launcher.exe   ← 图形启动器（流程/本地网页/工具/手册，8 种界面语言）
├── 启动UGENE-OpenCloning.bat        ← 启动 UGENE 便携版
├── 启动OpenCloningWeb.bat           ← 启动本地 OpenCloning 网页版（自动打开浏览器）
├── 启动OpenCloningMCP.bat           ← 启动 OpenCloning MCP server (http://localhost:8002/mcp)
├── 安装vector-design技能.bat        ← 安装 vector-design + plasmid-map 到 %USERPROFILE%\.agents\skills
├── 配置ZCode-MCP.bat                ← 把 OpenCloning MCP 注册进当前用户的 ZCode 配置
├── 配置VSCode-MCP.bat               ← 把 OpenCloning MCP 注册进当前用户的 VS Code mcp.json
├── 创建快捷方式.bat                 ← 在根目录和桌面创建相对路径快捷方式（UGENE + OpenCloning / OpenCloning MCP / OpenCloning Web / 流程启动器）
├── workflow_output\                 ← 工作流默认输出目录（首次启动时自动创建，每次运行一个子目录）
├── manual\                           ← 离线手册（UGENE 官方手册 + OpenCloning 文档 + 修改说明 + 技能）
├── README-Portable.md               ← 本文件
├── RELEASE_NOTES.md                 ← 版本说明与修改清单
├── create_shortcuts.py              ← 相对路径快捷方式生成脚本（由 创建快捷方式.bat 调用）
├── icons\                           ← ugene.ico / opencloning.ico（快捷方式图标）
├── THIRD_PARTY_LICENSES\            ← OpenCloning MIT 等许可证
└── UGENE\
    ├── ugeneui.exe                  ← UGENE 便携版（已带 Geneious 配色）
    ├── CustomExternalToolConfig\opencloning_bridge.xml
    ├── ExternalToolConfig\oc_*.etc  ← 6 个 OpenCloning 外部工具元素
    ├── data\workflow_samples\OpenCloning\*.uwl  ← 6 个向导式工作流模板
    └── opencloning\
        ├── bridge\oc-bridge.exe + opencloning_bridge.py   ← CLI 桥接（no server）
        ├── runtime\python\          ← 独立 Python 3.12 + 内置完整 opencloning 3.5.0 + opencloning-mcp
        ├── web\                     ← 本地 OpenCloning 网页版（FastAPI 后端 + 构建好的 React 前端）
        ├── workflows\*.uwl          ← 模板副本
        ├── examples\                ← 示例片段 frag1/frag2/pcr_template/demo_vector
        ├── skill\vector-design\     ← vector-design 技能（SKILL.md + scripts\vd.py）
        ├── skill\plasmid-map\       ← Geneious 风格载体图渲染器技能
        └── mcp\                     ← MCP 配置示例、注册脚本、说明
```

## 0. 启动器与界面语言

双击 `UGENE-OpenCloning-Launcher.exe`（或根目录 `流程启动器.lnk`）。右上角有语言下拉框，
按以下顺序提供 8 种界面语言：

`English`、`简体中文`、`繁體中文`、`Русский`、`日本語`、`Français`、`한국어`、`Deutsch`

- 首次启动按 Windows 显示语言自动选择（简体/繁体中文、俄语、日语、法语、韩语、德语，其它回退 English）；
- 切换后立即生效并写入 `launcher_language.txt`，下次启动沿用上次选择（删除该文件即恢复按系统语言选择）。
- 主界面三按钮：
  - **打开所选流程（UGENE）**：启动 UGENE 并直接打开所选向导（Gibson / Golden Gate / PCR / 酶切）；
  - **启动空白 UGENE 工作台**；**打开本地 OpenCloning 网页**：启动本地 OpenCloning 并在浏览器打开。
- 下方工具按钮：启动 OpenCloning MCP、安装/更新技能、配置 ZCode/VS Code MCP、示例片段、离线手册、
  使用说明、Release Notes、修改说明。

## 1. UGENE 图形界面

双击 `启动UGENE-OpenCloning.bat`（或启动器里的流程按钮）→ **Run or Create Workflow** → **Samples** →
过滤 `OpenCloning` → 6 个向导式模板（Gibson 2/3 片段、Golden Gate 2/3 片段、PCR、酶切）：

- 前面几页选输入片段（`UGENE\opencloning\examples\` 有示例）；
- 最后一页填参数（同源长度 / 酶 / 引物 / 输出路径等）→ **Run**；
- 工作流输出默认写到便携包根目录 `workflow_output\<时间戳>\`（启动器/`启动UGENE-OpenCloning.bat`
  会自动传入 `-workflow-output-dir`，因此**不会再弹出阻塞向导的 "Choose Output Directory" 对话框**）；
- 如果手动直接运行 `ugeneui.exe`（不经启动器/bat），可在弹窗里任选一个可写目录，或在
  Settings → Preferences → Workflow Designer 设置默认输出目录。

注意：向导里 URL 类字段（如酶切的 Output folder）输入后建议按 Tab 或点击别处再点 Run；
点右侧 "..." 选文件夹最稳妥。UGENE 图形界面运行时不要同时跑 `ugenecl.exe`。

## 2. 本地 OpenCloning 网页版（离线可用）

启动方式（任选）：

- 启动器主界面点击 **打开本地 OpenCloning 网页**；
- 双击根目录 `启动OpenCloningWeb.bat`（或 `OpenCloning Web.lnk`）。

行为说明：

- 用包内独立 Python 启动 OpenCloning FastAPI 后端，并托管内置的 OpenCloning React 前端；
- 默认地址 `http://127.0.0.1:8000/`（8000 被占用时自动尝试后续端口），启动后自动打开默认浏览器；
- 保持弹出的命令行窗口打开即可使用；关闭窗口或 Ctrl+C 即停止服务；
- pLannotate 自动注释与实验性 Assembler 默认关闭（离线包无外部服务）；Addgene/NCBI 等外部导入需要联网；
- 可与 UGENE 同时运行（与 `oc-bridge.exe` 的进程内桥接互不影响）；
- 可用环境变量：`OPENCLONING_WEB_PORT`（起始端口）、`OPENCLONING_NO_BROWSER=1`（不自动开浏览器）。

## 3. vector-design / plasmid-map 技能（AI 助手用）

技能已经把便携包路径、bridge 命令、参数约定、错误处理和 `plasmid-map` 封装好：

- 安装到用户目录（一次即可）：双击 `安装vector-design技能.bat`（会同时安装 `vector-design` 与 `plasmid-map` 到 `%USERPROFILE%\.agents\skills\`），或手动复制 `UGENE\opencloning\skill\` 下的两个目录。
- 安装后 Agent 可直接使用 `vector-design` 技能，示例：
  - "把 `examples\frag1.gb` 和 `frag2.gb` 用 Gibson 组装成环状质粒"
  - "用 BsaI 做 Golden Gate，检查产物是否丢失酶切位点"
  - "用引物 ACGTACGT / GCGCGCGC 对 pcr_template.gb 做电子 PCR"
  - "检查 demo_vector.gb 的 EcoRI/BamHI 酶切片段并画载体图"
- 技能内部脚本：`UGENE\opencloning\skill\vector-design\scripts\vd.py`
  - `vd.py doctor` / `templates` / `examples`
  - `vd.py bridge gibson --input ...`（透传 `oc-bridge.exe`）
  - `vd.py info FILE.gb`
  - `vd.py map FILE.gb -o out.svg`（调用 plasmid-map 渲染）

## 4. OpenCloning MCP server（可选，AI 多步策略设计）

比技能更强的对话式能力：30+ MCP 工具（导入序列、设计克隆引物、Gateway、CRISPR HDR、
特征注释、逐步搭策略并导出 OpenCloning 策略 JSON）。

### 启动

双击 `启动OpenCloningMCP.bat`（保持窗口开着），服务地址：

```
http://localhost:8002/mcp     ← MCP endpoint（请用 localhost，不要用 127.0.0.1）
```

可用环境变量：`OPENCLONING_MCP_PORT`（默认 8002）、`OPENCLONING_MCP_DB_URL`
（默认 sqlite:///opencloning_mcp.sqlite，存放在 `UGENE\opencloning\mcp\` 下）。
策略在闲置 30 分钟后自动清理。

### 在 ZCode 中配置

方式 A：双击 `配置ZCode-MCP.bat`（自动合并写入 `%USERPROFILE%\.zcode\cli\config.json`，
先备份原文件）。完成后重启 ZCode，在 **Settings → MCP** 中应看到 `opencloning` 已连接。

方式 B：手动在 `%USERPROFILE%\.zcode\cli\config.json` 的 `mcp.servers` 下加入：

```json
{
  "mcp": {
    "servers": {
      "opencloning": {
        "type": "http",
        "url": "http://localhost:8002/mcp",
        "timeoutMs": 60000
      }
    }
  }
}
```

### 在 VS Code 中配置

方式 A：双击根目录 `配置VSCode-MCP.bat`（合并写入 `%APPDATA%\Code\User\mcp.json`，先备份；
保留已有的其它 MCP server 与 inputs）。

方式 B：手动在 VS Code 命令面板执行 `MCP: Open User Configuration`，写入：

```json
{
  "servers": {
    "opencloning": { "type": "http", "url": "http://localhost:8002/mcp" }
  }
}
```

方式 C（仅当前项目）：在项目里创建 `.vscode/mcp.json`，内容同上。

配置前先双击 `启动OpenCloningMCP.bat` 让服务在 `localhost:8002` 运行；VS Code 会显示连接状态，
可在命令面板 `MCP: List Servers` 查看/重启（本机已通过 `code --add-mcp` 注册到用户配置）。

### 在别的客户端中配置

- Claude Code：`claude mcp add --transport http -s user opencloning http://localhost:8002/mcp`
- Claude Desktop：用 `npx mcp-remote http://localhost:8002/mcp` 桥接

### 与技能的分工

- 一次性/脚本化的组装、PCR、酶切、报告、出图 → **技能 + `oc-bridge.exe`**（无需启动服务）。
- 对话式多步克隆策略（"先导入骨架 → 设计引物 → PCR → 酶切连接 → 加注释 → 导出策略 JSON"）→ **MCP**。
- 两者共用同一份便携运行时与 OpenCloning 3.5.0；MCP 未启动不影响 UGENE 和技能。
- 当前 MCP 是官方实验包 `opencloning-mcp 0.1.0`（Proof-of-concept），接口可能变化。

## 5. 便携性与排错

- 整个文件夹可改名/换盘/换机器；UGENE 配置在 `UGENE\UGENE.ini`，路径按相对目录解析。
- 包内 `runtime\python\Lib\site-packages\opencloning` 是完整内置副本（不是指向源码目录的 editable 安装），
  换机器无需原始源码路径。
- 若手工改过 UGENE 外部工具设置导致找不到工具，可运行：
  `UGENE\opencloning\runtime\python\python.exe UGENE\opencloning\bridge\sanitize_ugene_ini.py UGENE\UGENE.ini`
  然后重启 UGENE。
- `oc-bridge.exe doctor` 应输出 OpenCloning 3.5.0 / pydna 版本 / bundled: true。
- 本地 OpenCloning 网页打不开时：确认 `启动OpenCloningWeb.bat` 的命令行窗口未关闭，查看其端口号并访问
  `http://127.0.0.1:<端口>/`；端口冲突会自动顺延（8000→8001…）。
- 更多设计说明见项目仓库 `docs\design.md` 与 `docs\enhancement-skill-design.md`。
