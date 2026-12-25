---
name: plasmid-map
description: >
  Quickly render a Geneious-Prime-style circular plasmid map (载体图) from a
  GenBank file: colored feature blocks on a backbone ring, feature labels,
  restriction-site chips "Name (position)". Outputs vector SVG + PNG preview in
  seconds, fully headless, no GUI needed. Use whenever the user asks to draw,
  render or export a plasmid/vector map, or to visualize GenBank annotations
  with restriction sites.
license: GPL-2 (UGENE project scripts); skill text free to reuse
metadata:
  skill-author: compiled from the ugene-geneious-compat project, 2026-12-11
---

# Plasmid Map Renderer (Geneious style, headless)

## Overview

Turns a GenBank file into a publication-style circular plasmid map:

- thin dark-blue backbone circle; features as chunky rounded blocks stacked on it
  (overlapping features shift outward), direction arrowheads for complement;
- **Geneious Prime official colors** for every standard feature type
  (CDS yellow, promoter yellow-green, terminator orange-red, rep_origin blue, …);
- restriction sites annotated as `Name (position)` chips inside the ring
  (31 common Type II enzymes built in, both strands, circular wraparound);
- feature name labels outside with leader lines; center shows name / length / topology.

Zero third-party Python deps (stdlib SVG writer). PNG preview rendered via
headless Edge/Chrome. Safe to run anytime — it never touches UGENE or its settings.

## Usage

```bash
python <skill_dir>/scripts/draw_plasmid_map.py input.gb [-o out.svg] [options]
```

| Option | Meaning |
|---|---|
| `-o, --out FILE.svg` | output path (default: `<input>_map.svg`; PNG next to it) |
| `--enzymes LIST\|FILE` | comma-separated names **or** a txt file, one enzyme per line (`#` comments ok, case-insensitive). Default: 26 common cloning enzymes |
| `--max-cuts N` | hide enzymes cutting more than N times (default 6, keeps maps clean) |
| `--coords` | append `(start..end)` to feature labels |
| `--no-png` | skip PNG preview |

Examples:

```bash
# one-liner with defaults (26 enzymes, ≤6 cuts each)
python scripts/draw_plasmid_map.py pUC19.gb

# only the MCS enzymes, from a list file
python scripts/draw_plasmid_map.py vector.gb --enzymes my_enzymes.txt -o map.svg
```

Editable template of the default enzyme set:
[scripts/common_cloning.txt](scripts/common_cloning.txt) — any txt list works,
one enzyme name per line.

Supported enzyme names (31): EcoRI, BamHI, HindIII, XhoI, SalI, PstI, SmaI, KpnI,
XbaI, SpeI, NheI, SacI, SbfI, BglII, NcoI, NdeI, NotI, EagI, MluI, AatII, AgeI,
SphI, AscI, PacI, SwaI, EcoRV, ClaI, PvuII, StuI, BssHII, AfeI, MscI, FseI.
Unknown names are warned on stderr and skipped.

## Outputs

- `*.svg` — vector, opens in any browser/Office, infinitely scalable;
- `*.png` — 1240×1240 preview (headless Edge; auto-falls back to Chrome; if both
  missing, SVG is still produced and the PNG step is skipped with a stderr note).

## Behavior notes

- GenBank parsing is built in: LOCUS name/length/topology, features with
  `complement()/join()`, `/label=` `/gene=` `/product=` naming.
- Colors come from `scripts/apply_geneious_theme.py` (MAPPING) — the same table
  used to re-skin UGENE, so maps match the UGENE/Geneious look exactly.
  Unknown types fall back to gray `#AAAAAA`.
- Enzyme cut positions use REBASE offsets on the top strand; sites are merged
  when within 2 bp (`AatII·Xbal (6,547)` style).
- Full-span features (e.g. `source`) draw as a thin outer ring, not a block.
- Known limit: in very dense maps (>60 short features) some inside chips or
  outside labels may slightly overlap; real plasmids render cleanly.

## Canonical source

The maintained copy lives in the project repo:
`D:\bin\ugene\geneious-compat\research\scripts\draw_plasmid_map.py`
(git history documents style evolution). The copy under this skill's `scripts/`
is synced from it — update both together.
