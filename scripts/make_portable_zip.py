#!/usr/bin/env python
"""Create the release ZIP of the merged portable package (UTF-8 filenames).

Source folder : dist/UGENE-OpenCloning-Portable
Release root  : UGENE-53.1-OpenCloning-Geneious-Portable-v1.0.0/
Output        : dist/UGENE-53.1-OpenCloning-Geneious-Portable-v1.0.0.zip

Usage: runtime/python/python.exe scripts/make_portable_zip.py
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST_ROOT = ROOT / "dist"
SRC = DIST_ROOT / "UGENE-OpenCloning-Portable"
VERSION = "v1.0.0"
ROOT_NAME = f"UGENE-53.1-OpenCloning-Geneious-Portable-{VERSION}"
OUT = DIST_ROOT / f"{ROOT_NAME}.zip"

EXCLUDE_SUFFIXES = {".pyc", ".log", ".lnk"}
EXCLUDE_NAMES = {"opencloning_mcp.sqlite"}


def main() -> int:
    if not SRC.is_dir():
        print(f"missing {SRC}", file=sys.stderr)
        return 2
    if OUT.exists():
        OUT.unlink()
    count = 0
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
        for p in sorted(SRC.rglob("*")):
            if p.is_dir():
                continue
            if p.name in EXCLUDE_NAMES or p.suffix.lower() in EXCLUDE_SUFFIXES:
                continue
            if "__pycache__" in p.parts:
                continue
            arc = f"{ROOT_NAME}/" + p.relative_to(SRC).as_posix()
            zf.write(p, arc)
            count += 1
    print(f"wrote {OUT} ({OUT.stat().st_size / 1024 / 1024:.1f} MB, {count} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
