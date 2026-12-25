#!/usr/bin/env python
"""Helper for the vector-design skill: locate the UGENE+OpenCloning portable package
and run its bridge / plasmid-map renderer.

Usage:
    python vd.py doctor
    python vd.py bridge <oc-bridge args...>
    python vd.py info <file.gb>
    python vd.py map <file.gb> [-o out.svg] [--no-png]
    python vd.py templates
    python vd.py examples
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def _candidates():
    env = os.environ.get("UGENE_OPENCLONING_PORTABLE")
    if env:
        yield Path(env)
    # When vd.py sits inside the portable package:
    #   <portable>/UGENE/opencloning/skill/vector-design/scripts/vd.py
    here = Path(__file__).resolve()
    if len(here.parents) > 5:
        yield here.parents[5]
    yield Path(r"D:\bin\ugene\ugene-opencloning\dist\UGENE-OpenCloning-Portable")
    cwd = Path.cwd()
    for parent in [cwd, *cwd.parents]:
        yield parent / "ugene-opencloning" / "dist" / "UGENE-OpenCloning-Portable"
        yield parent / "dist" / "UGENE-OpenCloning-Portable"


def find_portable() -> Path:
    for cand in _candidates():
        try:
            if (cand / "UGENE" / "opencloning" / "bridge" / "oc-bridge.exe").is_file():
                return cand.resolve()
        except OSError:
            continue
    raise SystemExit(
        "Portable UGENE+OpenCloning package not found. Set UGENE_OPENCLONING_PORTABLE to the "
        "UGENE-OpenCloning-Portable directory."
    )


def bridge_path(root: Path) -> Path:
    return root / "UGENE" / "opencloning" / "bridge" / "oc-bridge.exe"


def run(cmd: list[str]) -> int:
    proc = subprocess.run(cmd)
    return proc.returncode


def find_plasmid_map() -> Path:
    here = Path(__file__).resolve()
    candidates = []
    # bundled sibling skill inside the portable package: <skill>/plasmid-map/scripts/...
    if len(here.parents) > 2:
        candidates.append(here.parents[2] / "plasmid-map" / "scripts" / "draw_plasmid_map.py")
    candidates += [
        Path.home() / ".agents" / "skills" / "plasmid-map" / "scripts" / "draw_plasmid_map.py",
        Path(r"D:\bin\ugene\geneious-compat\research\scripts\draw_plasmid_map.py"),
    ]
    for c in candidates:
        if c.is_file():
            return c
    raise SystemExit("plasmid-map renderer not found (expected ~/.agents/skills/plasmid-map/scripts/draw_plasmid_map.py)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="vd.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor")
    p = sub.add_parser("bridge")
    p.add_argument("args", nargs=argparse.REMAINDER)
    p = sub.add_parser("info")
    p.add_argument("file")
    p = sub.add_parser("map")
    p.add_argument("file")
    p.add_argument("-o", "--out", default=None)
    p.add_argument("--no-png", action="store_true")
    p.add_argument("--enzymes", default=None)
    sub.add_parser("templates")
    sub.add_parser("examples")

    args = ap.parse_args(argv)
    root = find_portable()
    oc = root / "UGENE" / "opencloning"

    if args.cmd == "doctor":
        rc = run([str(bridge_path(root)), "doctor"])
        if rc == 0:
            print(json.dumps({
                "portable": str(root),
                "workflows": str(oc / "workflows"),
                "examples": str(oc / "examples"),
                "externalToolConfig": str(root / "UGENE" / "ExternalToolConfig"),
            }, indent=2, ensure_ascii=False))
        return rc

    if args.cmd == "bridge":
        if not args.args:
            ap.error("bridge requires arguments, e.g. 'vd.py bridge gibson --help'")
        return run([str(bridge_path(root)), *args.args])

    if args.cmd == "info":
        return run([str(bridge_path(root)), "info", args.file])

    if args.cmd == "map":
        script = find_plasmid_map()
        cmd = [sys.executable, str(script), args.file]
        if args.out:
            cmd += ["-o", args.out]
        if args.no_png:
            cmd += ["--no-png"]
        if args.enzymes:
            cmd += ["--enzymes", args.enzymes]
        return run(cmd)

    if args.cmd == "templates":
        d = oc / "workflows"
        print(f"workflow templates ({d}):")
        for f in sorted(d.glob("*.uwl")):
            print(" -", f.name)
        print("\nOpen UGENE (启动UGENE-OpenCloning.bat) -> Workflow Designer -> Samples -> OpenCloning")
        return 0

    if args.cmd == "examples":
        d = oc / "examples"
        print(f"example fragments ({d}):")
        for f in sorted(d.glob("*")):
            if f.is_file():
                print(" -", f.name)
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
