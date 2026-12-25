#!/usr/bin/env python
"""Register (or remove) the OpenCloning MCP server in VS Code's user mcp.json.

Default target (Windows): %APPDATA%/Code/User/mcp.json
Writes:  { "servers": { "opencloning": { "type": "http", "url": "http://localhost:8002/mcp" } } }
Preserves other servers/inputs already in the file and creates a backup before editing.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path


def default_vscode_mcp_path() -> Path:
    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "Code" / "User" / "mcp.json"
        return Path.home() / "AppData" / "Roaming" / "Code" / "User" / "mcp.json"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Code" / "User" / "mcp.json"
    return Path.home() / ".config" / "Code" / "User" / "mcp.json"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(default_vscode_mcp_path()))
    ap.add_argument("--url", default="http://localhost:8002/mcp")
    ap.add_argument("--name", default="opencloning")
    ap.add_argument("--remove", action="store_true", help="Remove the server entry instead of adding it")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg_path = Path(args.config).expanduser()
    data = {}
    if cfg_path.exists():
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"ERROR: cannot parse {cfg_path}: {e}", file=sys.stderr)
            return 2
        if not isinstance(data, dict):
            print(f"ERROR: {cfg_path} is not a JSON object", file=sys.stderr)
            return 2

    servers = data.setdefault("servers", {})
    if not isinstance(servers, dict):
        print("ERROR: 'servers' in VS Code mcp.json is not an object", file=sys.stderr)
        return 2

    if args.remove:
        if args.name in servers:
            del servers[args.name]
            print(f"Removed VS Code MCP server '{args.name}'")
        else:
            print(f"VS Code MCP server '{args.name}' not present; nothing to remove")
    else:
        servers[args.name] = {"type": "http", "url": args.url}
        data.setdefault("inputs", [])
        print(f"Registered VS Code MCP server '{args.name}' -> {args.url}")

    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if args.dry_run:
        print("--- dry run; resulting mcp.json ---")
        print(text)
        return 0

    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    if cfg_path.exists():
        backup = cfg_path.with_name(cfg_path.name + ".bak-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(cfg_path, backup)
        print(f"Backup: {backup}")
    cfg_path.write_text(text, encoding="utf-8")
    print(f"Wrote {cfg_path}")
    print("Start 启动OpenCloningMCP.bat first, then in VS Code reload the window and check")
    print("Command Palette -> 'MCP: List Servers' (server name: opencloning).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
