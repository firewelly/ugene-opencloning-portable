# UGENE × OpenCloning Portable (with Geneious-style theme)

An unofficial portable integration that extends **UGENE 53.1** with **OpenCloning 3.5.0**
in-silico cloning capabilities and a **Geneious-style annotation color theme**, aimed at
vector/plasmid design and at helping Geneious users migrate to UGENE.

> Why: UGENE is strong at sequence analysis, alignments, NGS, phylogenetics and workflow
> automation, but it has limited vector-design support (no built-in Gibson / Golden Gate /
> Gateway assembly, cloning-primer design or cloning lineage). OpenCloning (MIT) fills this gap
> through UGENE's existing Workflow Designer external-tool mechanism — without modifying UGENE's
> C++ source code.

## Release

- **Release ZIP (~490 MB, Windows x64, no install required):**
  https://github.com/firewelly/ugene-opencloning-portable/releases/tag/v1.0.0
- Unzip and run `启动UGENE-OpenCloning.bat` (Windows). See `README-Portable.md` and
  `RELEASE_NOTES.md` inside the package for details.

## What is in the portable package

- UGENE 53.1 official Windows portable (GPL-2.0), with:
  - Geneious Prime-style annotation color theme: 78 groups / 84 feature types written for both
    raw GenBank keys and UGENE visual names; `source` visible by default.
  - Multi-document (non-tabbed) window mode and a 96-DPI small-font launcher.
- OpenCloning 3.5.0 backend + standalone Python 3.12 runtime (no Python install needed):
  - `oc-bridge.exe` + `opencloning_bridge.py`: in-process calls to the OpenCloning FastAPI
    endpoints (`fastapi.testclient.TestClient`, no server/port).
  - 6 Workflow Designer external-tool elements and 6 wizard-driven workflows:
    Gibson Assembly (2 / 3 fragments), Golden Gate / restriction-ligation (2 / 3 fragments),
    PCR, Restriction Digest. Input/output is GenBank with annotations preserved.
  - 4 demo GenBank files under `UGENE/opencloning/examples/`.
- AI helpers (optional):
  - `vector-design` skill (SOP + `scripts/vd.py`) and `plasmid-map` skill (Geneious-style
    SVG/PNG plasmid maps).
  - Bundled `opencloning-mcp 0.1.0` server + one-click registration helpers for ZCode and VS Code.
- Extra utilities: `sanitize_ugene_ini.py` for making `UGENE.ini` relocatable, `vd.py doctor`,
  workflow generators and smoke tests.
- Launcher & manual: `UGENE-OpenCloning-Launcher.exe` (WinForms flow selector for the 6 workflows,
  tools, config and offline manual) and `manual/` (offline UGENE User Manual 740 pages +
  OpenCloning docs 32 pages + customization/release/skill docs, unified index with title search).
- Windows shortcuts + icons: `icons/ugene.ico`, `icons/opencloning.ico`, `create_shortcuts.py`
  and `创建快捷方式.bat` (relative-path shortcuts: `UGENE + OpenCloning.lnk`, `OpenCloning MCP.lnk`,
  `流程启动器.lnk` in the package root and on the Desktop).

## Verified

- `tests/smoke_test.py`: doctor / info / digest / Gibson / restriction-ligation / PCR — all pass.
- UGENE GUI end-to-end: Gibson (140 bp circular plasmid), PCR (22 bp product with wizard
  primers), Restriction Digest (EcoRI + BamHI -> 2 fragment files in output folder).
- Workflows appear under Samples -> OpenCloning; external-tool elements under Elements ->
  Custom Elements with External Tools; package still works after renaming/moving the folder.
- MCP server: `POST http://localhost:8002/mcp` initialize returns HTTP 200 (local patch for
  mcp 2.3/2.4 `allowed_hosts`).
- Release ZIP: valid ZIP/CRC; extracted to a new path and bridge + skill helper tested.

## Source layout in this repository

```
bridge/      oc-bridge launcher (C#) + opencloning_bridge.py + ini sanitizer
config/      UGENE external-tool XML / .etc workers, workflow templates, portable docs + MCP scripts
skill/       vector-design and plasmid-map skills (SKILL.md + scripts)
scripts/     workflow generator, portable builder, release ZIP builder
tests/       smoke_test.py + example fixtures
```

Typical rebuild steps on Windows (paths in `scripts/build_portable.py` can be adjusted):

```text
runtime\python\python.exe scripts\generate_workflows.py
runtime\python\python.exe scripts\build_portable.py --force
runtime\python\python.exe scripts\make_portable_zip.py
runtime\python\python.exe tests\smoke_test.py
```

## Known limitations

- Sequences are passed between workflow nodes as GenBank files; OpenCloning's sticky-end
  overhang metadata is not stored in GenBank. Use the Golden Gate workflow (uncut fragments +
  enzyme) for restriction-based assembly instead of digest-then-ligate.
- MCP server is the upstream proof-of-concept `opencloning-mcp` (experimental interface).
- pLannotate annotation requires an external service (not offline); CRISPR is limited to
  OpenCloning HDR simulation with user-provided guides.
- This is an in-silico design aid; not a substitute for wet-lab verification.
- Unofficial community build, not affiliated with or endorsed by UniPro/UGENE or Geneious.

## Licenses

- UGENE 53.1 — GPL-2.0 (see UGENE's `LICENSE.txt` and `LICENSE.3rd_party.txt` in the release package).
- OpenCloning 3.5.0 — MIT (see `THIRD_PARTY_LICENSES/OpenCloning-LICENSE.txt`).
- Python runtime and dependencies — respective open-source licenses (Python PSF, pydna, biopython,
  primer3-py, fastapi, mcp, etc.).
