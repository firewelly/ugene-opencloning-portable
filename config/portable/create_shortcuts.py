#!/usr/bin/env python
"""Create portable, relative-path Windows shortcuts for UGENE + OpenCloning.

Creates in the package root (and on the current user's Desktop):
  - "UGENE + OpenCloning.lnk" -> <root>\\启动UGENE-OpenCloning.bat   (icons\\ugene.ico)
  - "OpenCloning MCP.lnk"     -> <root>\\启动OpenCloningMCP.bat      (icons\\opencloning.ico)
  - "OpenCloning Web.lnk"     -> <root>\\启动OpenCloningWeb.bat      (icons\\opencloning.ico)
  - "流程启动器.lnk"           -> <root>\\UGENE-OpenCloning-Launcher.exe (icons\\ugene.ico)

Each .lnk stores a RELATIVE_PATH (HasRelativePath flag) so it keeps working when the whole
portable folder is moved/copied/extracted elsewhere. The Desktop shortcuts are generated
with the relative path from the Desktop to the current package location; re-run this
script after moving the package to refresh the Desktop links.

Run with the bundled Python (needs pywin32/WScript.Shell):
    UGENE\\opencloning\\runtime\\python\\python.exe create_shortcuts.py [--no-desktop]
"""

from __future__ import annotations

import argparse
import ctypes
import os
import struct
import sys
from pathlib import Path

import win32com.client

SHGFP_TYPE_CURRENT = 0
CSIDL_DESKTOPDIRECTORY = 0x0010


def get_desktop_dir() -> Path:
    buf = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_DESKTOPDIRECTORY, None, SHGFP_TYPE_CURRENT, buf) == 0:
        return Path(buf.value)
    return Path.home() / "Desktop"


def encode_utf16(s: str) -> bytes:
    raw = s.encode("utf-16le")
    return struct.pack("<H", len(s)) + raw


def make_relative_lnk(lnk_path: Path, target_abs: Path, icon_abs: Path, description: str) -> None:
    lnk_path.parent.mkdir(parents=True, exist_ok=True)
    shell = win32com.client.Dispatch("WScript.Shell")
    sc = shell.CreateShortcut(str(lnk_path))
    sc.TargetPath = str(target_abs)
    sc.IconLocation = str(icon_abs) + ",0"
    sc.Description = description
    sc.Save()

    rel_target = os.path.relpath(str(target_abs), str(lnk_path.parent))
    rel_icon = os.path.relpath(str(icon_abs), str(lnk_path.parent))

    b = bytearray(lnk_path.read_bytes())
    flags = struct.unpack_from("<I", b, 0x14)[0]
    off = 0x4C
    if flags & 0x1:  # HasLinkTargetIDList
        idl_size = struct.unpack_from("<H", b, off)[0]
        off += 2 + idl_size
    if flags & 0x2:  # HasLinkInfo
        li_size = struct.unpack_from("<I", b, off)[0]
        off += li_size
    string_start = off
    is_unicode = bool(flags & 0x80)

    vals: dict[str, str] = {}
    cur = off
    for bit, key in ((0x4, "desc"), (0x8, "rel"), (0x10, "wd"), (0x20, "args"), (0x40, "icon")):
        if flags & bit:
            cc = struct.unpack_from("<H", b, cur)[0]
            cur += 2
            nbytes = cc * (2 if is_unicode else 1)
            raw = bytes(b[cur:cur + nbytes])
            cur += nbytes
            vals[key] = raw.decode("utf-16le" if is_unicode else "mbcs", errors="replace")
    string_end = cur

    # Keep description/args/icon; drop WorkingDir (absolute), add RelativePath + Unicode.
    new_flags = (flags | 0x8 | 0x80) & ~0x10
    out = bytearray()
    out += b[:0x14]
    out += struct.pack("<I", new_flags)
    out += b[0x18:string_start]
    if new_flags & 0x4:
        out += encode_utf16(vals.get("desc", description))
    out += encode_utf16(rel_target)
    if new_flags & 0x20:
        out += encode_utf16(vals.get("args", ""))
    if new_flags & 0x40:
        out += encode_utf16(rel_icon)
    out += b[string_end:]
    lnk_path.write_bytes(bytes(out))


def find_launcher(root: Path, suffix: str) -> Path:
    hits = [p for p in root.glob("*.bat") if p.name.endswith(suffix)]
    if not hits:
        raise SystemExit(f"launcher not found: *{suffix} in {root}")
    return hits[0]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-desktop", action="store_true")
    ap.add_argument("--root", default=None, help="Portable root (default: directory containing this script)")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent
    ugene_bat = find_launcher(root, "UGENE-OpenCloning.bat")
    mcp_bat = find_launcher(root, "OpenCloningMCP.bat")
    web_bat = find_launcher(root, "OpenCloningWeb.bat")
    ugene_icon = root / "icons" / "ugene.ico"
    oc_icon = root / "icons" / "opencloning.ico"
    for icon in (ugene_icon, oc_icon):
        if not icon.is_file():
            raise SystemExit(f"missing icon: {icon}")

    specs = [
        ("UGENE + OpenCloning.lnk", ugene_bat, ugene_icon,
         "UGENE 53.1 + OpenCloning portable (Geneious-style theme)"),
        ("OpenCloning MCP.lnk", mcp_bat, oc_icon,
         "OpenCloning MCP server (http://localhost:8002/mcp)"),
        ("OpenCloning Web.lnk", web_bat, oc_icon,
         "OpenCloning local web app (http://127.0.0.1:8000)"),
        ("流程启动器.lnk", root / "UGENE-OpenCloning-Launcher.exe", ugene_icon,
         "UGENE x OpenCloning 流程启动器（选择 Gibson / Golden Gate / PCR / 酶切等）"),
    ]
    destinations = [root]
    if not args.no_desktop:
        desk = get_desktop_dir()
        if desk.is_dir():
            destinations.append(desk)
        else:
            print(f"WARNING: Desktop not found ({desk}); skipped desktop shortcuts", file=sys.stderr)

    for dest in destinations:
        for name, target, icon, desc in specs:
            lnk = dest / name
            make_relative_lnk(lnk, target, icon, desc)
            print(f"Created: {lnk}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
