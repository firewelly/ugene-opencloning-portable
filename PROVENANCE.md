# Upstream Sources & Fork Provenance

This repository is a combined portable integration of two open-source projects.
GitHub does not support a fork with multiple parents, so each upstream project is forked
separately under `firewelly`, clearly labelled with its upstream source, and the integration
work is maintained together in this repository:

| Component | Upstream source | Fork in this account | Version / License | Role in this project |
|---|---|---|---|---|
| UGENE | [ugeneunipro/ugene](https://github.com/ugeneunipro/ugene) | [firewelly/ugene](https://github.com/firewelly/ugene) (fork of `ugeneunipro/ugene`) | 53.1 / GPL-2.0 | Base desktop application, Workflow Designer runtime, external-tool execution |
| OpenCloning | [OpenCloning/OpenCloning](https://github.com/OpenCloning/OpenCloning) | [firewelly/OpenCloning](https://github.com/firewelly/OpenCloning) (fork of `OpenCloning/OpenCloning`) | 3.5.0 / MIT | Cloning backend/API, React web frontend (built), MCP server package |
| Unified project | — | [firewelly/ugene-opencloning-portable](https://github.com/firewelly/ugene-opencloning-portable) | GPL-2.0 + MIT components | Combined portable package, bridge, workflows, launcher, web host, docs, release |

## What lives where

- `firewelly/ugene` — GitHub fork of UGENE (`master`), with an added `PORTABLE_FORK.md`
  provenance marker. No UGENE C++ source changes are needed for the integration.
- `firewelly/OpenCloning` — GitHub fork of OpenCloning (`master`), with an added
  `PORTABLE_FORK.md` provenance marker. The integration consumes the upstream
  `opencloning` Python package (vendored into the portable runtime) and the built frontend.
- `firewelly/ugene-opencloning-portable` (this repository) — all integration artifacts:
  - `bridge/`: `oc-bridge.exe` + `opencloning_bridge.py` (in-process OpenCloning API bridge)
  - `config/`: UGENE external tool XML/`.etc`, 6 workflow templates, portable docs, MCP scripts,
    `config/web/`: local OpenCloning web server + built frontend
  - `launcher/`: WinForms launcher source and compiled exe (6 workflows, local web app, tools, 8 UI languages)
  - `skill/`: `vector-design` and `plasmid-map` skills
  - `scripts/`, `tests/`: generators, portable/zip builders, smoke + E2E + GUI tests
  - `manual/` (inside the release package): merged offline manuals (UGENE 740 pages + OpenCloning docs +
    customization manual, release notes and skills)

## Provenance notes

- Forks were created from the upstream default branches (`master`) and are linked by GitHub's
  "forked from" relation; each fork additionally contains `PORTABLE_FORK.md` pointing back to its
  upstream and to this unified repository.
- Upstream issue/feature proposal: [ugeneunipro/ugene#2054](https://github.com/ugeneunipro/ugene/issues/2054).
- License texts: UGENE GPL-2.0, OpenCloning MIT (see `THIRD_PARTY_LICENSES/`).
