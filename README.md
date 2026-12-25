# UGENE × OpenCloning Portable (with Geneious-style theme)

An unofficial portable integration that extends **UGENE 53.1** with **OpenCloning 3.5.0**
in-silico cloning capabilities (bridge + local web app) and a **Geneious-style annotation color
theme**, aimed at vector/plasmid design and at helping Geneious users migrate to UGENE.

> Why: UGENE is strong at sequence analysis, alignments, NGS, phylogenetics and workflow
> automation, but it has limited vector-design support (no built-in Gibson / Golden Gate /
> Gateway assembly, cloning-primer design or cloning lineage). OpenCloning (MIT) fills this gap
> through UGENE's existing Workflow Designer external-tool mechanism — without modifying UGENE's
> C++ source code.

## Release

- **Release ZIP (Windows x64, no install required):**
  https://github.com/firewelly/ugene-opencloning-portable/releases/tag/v1.0.0
- Unzip and run `UGENE-OpenCloning-Launcher.exe` or `启动UGENE-OpenCloning.bat` (Windows).
  See `README-Portable.md` and `RELEASE_NOTES.md` inside the package for details.

## Upstream forks & provenance

Most code comes from two open-source projects. GitHub cannot create a fork with two parents, so
each upstream is forked separately under this account and labelled with its source, while the
combined integration is maintained here:

| Project | Upstream | Fork (source provenance) | Version / License |
|---|---|---|---|
| UGENE | https://github.com/ugeneunipro/ugene | https://github.com/firewelly/ugene (forked from `ugeneunipro/ugene`) | 53.1 / GPL-2.0 |
| OpenCloning | https://github.com/OpenCloning/OpenCloning | https://github.com/firewelly/OpenCloning (forked from `OpenCloning/OpenCloning`) | 3.5.0 / MIT |

See [`PROVENANCE.md`](PROVENANCE.md) for details. Each fork carries an added
`PORTABLE_FORK.md` provenance marker; this repository combines both forks' deliverables into
one portable package. Upstream feature proposal: https://github.com/ugeneunipro/ugene/issues/2054.

## What is in the portable package

- UGENE 53.1 official Windows portable (GPL-2.0), with:
  - Geneious Prime-style annotation color theme: 78 groups / 84 feature types written for both
    raw GenBank keys and UGENE visual names; `source` visible by default.
  - Multi-document (non-tabbed) window mode and a 96-DPI small-font launcher.
- OpenCloning 3.5.0 backend + standalone Python 3.12 runtime (no Python install needed):
  - Full `opencloning` package vendored inside `runtime/Lib/site-packages/opencloning`
    (not an editable install pointing at source directories); runtime is relocatable.
  - `oc-bridge.exe` + `opencloning_bridge.py`: in-process calls to the OpenCloning FastAPI
    endpoints (`fastapi.testclient.TestClient`, no server/port for workflows).
  - 6 Workflow Designer external-tool elements and 6 wizard-driven workflows:
    Gibson Assembly (2 / 3 fragments), Golden Gate / restriction-ligation (2 / 3 fragments),
    PCR, Restriction Digest. Input/output is GenBank with annotations preserved.
  - 4 demo GenBank files under `UGENE/opencloning/examples/`.
- **Local OpenCloning web app (offline-capable):**
  - Full OpenCloning React frontend (built from the 3.5.0 monorepo) served by the bundled FastAPI
    backend: `启动OpenCloningWeb.bat`, `OpenCloning Web.lnk` or the launcher's
    "Open local OpenCloning" button. Default `http://127.0.0.1:8000/` (next free port if busy),
    opens the browser automatically; pLannotate/Assembler disabled by default.
- **8-language launcher UI** (`UGENE-OpenCloning-Launcher.exe`):
  - Order: `English`, `简体中文`, `繁體中文`, `Русский`, `日本語`, `Français`, `한국어`, `Deutsch`.
  - Top-right language selector; defaults to the Windows display language; persists the user's
    choice in `launcher_language.txt` next to the exe and restores it on the next launch.
  - Buttons for the 6 workflows, blank UGENE, local OpenCloning, MCP, skills, ZCode/VS Code MCP
    configuration, examples, manuals and notes.
- **Workflow launch fixes:**
  - Corrected launcher workflow paths to `UGENE\opencloning\workflows\*.uwl` (previous missing
    `UGENE\` prefix caused "workflow template not found").
  - Launcher and `启动UGENE-OpenCloning.bat` pass `-workflow-output-dir <package>\workflow_output`,
    which removes the blocking "Choose Output Directory" startup modal and lets all 6 wizards
    open directly (~3.7–4.5 s).
- AI helpers (optional):
  - `vector-design` skill (SOP + `scripts/vd.py`) and `plasmid-map` skill (Geneious-style
    SVG/PNG plasmid maps).
  - Bundled `opencloning-mcp 0.1.0` server + one-click registration helpers for ZCode and VS Code.
- Extra utilities: `sanitize_ugene_ini.py`, `vd.py doctor`, workflow generators, smoke/E2E/GUI tests.
- Offline manual: `manual/` (UGENE User Manual 740 pages + OpenCloning docs 32 pages +
  customization manual, release notes, portable guide and skills) with unified index and title search.
- Windows shortcuts + icons: `icons/ugene.ico`, `icons/opencloning.ico`, `create_shortcuts.py`
  and `创建快捷方式.bat` create relative-path shortcuts (`UGENE + OpenCloning.lnk`,
  `OpenCloning MCP.lnk`, `OpenCloning Web.lnk`, `流程启动器.lnk`) in the package root and Desktop.

## Verified

- `tests/e2e_test.py`: bridge CLI (`doctor/info/digest/gibson(2,3)/restriction-ligation(2,3)/ligation/pcr`),
  `.etc` cmdlines, workflow/template consistency, portable integrity, bundled runtime imports,
  local OpenCloning web endpoints (`/`, `/config.json`, `/restriction_enzyme_list`, `/version`),
  relocation, MCP initialize HTTP 200 — all checks pass.
- `tests/e2e_gui_test.py`: 8-language combo order/default/switch/persistence; 6 workflow buttons
  open all 6 UGENE wizards directly (no Choose Output Directory, no missing-template error);
  launcher local OpenCloning button starts the web server and returns HTTP 200.
- Local OpenCloning page rendered in Playwright (Edge) with full UI and no console errors.
- Previous GUI full-run checks: Gibson (140 bp circular plasmid), PCR (22 bp product with wizard
  primers), Restriction Digest (EcoRI + BamHI -> 2 fragment files in output folder).
- Workflows appear under Samples -> OpenCloning; external-tool elements under Elements ->
  Custom Elements with External Tools; package still works after renaming/moving the folder.
- Release ZIP CRC validated; extraction to a new path works with bridge and skill helper.

## Source layout in this repository

```
bridge/      oc-bridge launcher (C#) + opencloning_bridge.py + ini sanitizer
config/      UGENE external-tool XML / .etc workers, workflow templates, portable docs,
             MCP scripts, web/opencloning_web.py + web/frontend (built React app)
launcher/    Launcher.cs + compiled UGENE-OpenCloning-Launcher.exe (WinForms)
skill/       vector-design and plasmid-map skills (SKILL.md + scripts)
scripts/     workflow generator, manual builder, portable builder, release ZIP builder
tests/       smoke_test.py, e2e_test.py, e2e_gui_test.py + example fixtures
```

Typical rebuild steps on Windows (paths in `scripts/build_portable.py` can be adjusted):

```text
# Frontend build assets are committed under config/web/frontend (rebuilt from OpenCloning 3.5.0
# with Yarn 4 / Vite 8: corepack yarn install --immutable && yarn workspace opencloning build).
runtime\python\python.exe scripts\generate_workflows.py
runtime\python\python.exe scripts\build_manual.py
runtime\python\python.exe scripts\build_portable.py --force
runtime\python\python.exe scripts\make_portable_zip.py
runtime\python\python.exe tests\e2e_test.py
runtime\python\python.exe tests\e2e_gui_test.py
```

## Known limitations

- Sequences are passed between workflow nodes as GenBank files; OpenCloning's sticky-end
  overhang metadata is not stored in GenBank. Use the Golden Gate workflow (uncut fragments +
  enzyme) for restriction-based assembly instead of digest-then-ligate.
- MCP server is the upstream proof-of-concept `opencloning-mcp` (experimental interface).
- pLannotate annotation requires an external service (not offline; disabled by default in the
  local web app); CRISPR is limited to OpenCloning HDR simulation with user-provided guides.
- Local web app's Addgene/NCBI imports require internet access.
- This is an in-silico design aid; not a substitute for wet-lab verification.
- Unofficial community build, not affiliated with or endorsed by UniPro/UGENE, Geneious, or OpenCloning.

## Licenses

- UGENE 53.1 — GPL-2.0 (see UGENE's `LICENSE.txt` and `LICENSE.3rd_party.txt` in the release package).
- OpenCloning 3.5.0 — MIT (see `THIRD_PARTY_LICENSES/OpenCloning-LICENSE.txt`).
- Python runtime and dependencies — respective open-source licenses (Python PSF, pydna, biopython,
  primer3-py, fastapi, uvicorn, mcp, etc.).
