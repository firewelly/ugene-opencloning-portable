#!/usr/bin/env python
"""Make a copied UGENE.ini relocatable for the portable package.

UGENE stores many absolute paths in UGENE.ini (external tool paths, last-used
folders, recent files, workflow dirs). When the portable folder is moved to
another disk or machine those stale paths can break tool discovery and file
dialogs, so we remove the machine-specific entries and let UGENE regenerate
defaults relative to the app directory on next start.

Keeps theme/color settings intact.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

# Keys whose values are machine-specific paths or history.
SECTION_KEY_PATTERNS = {
    "[ExternalToolSupport]": re.compile(r"^(exTool|numberExternalTools)"),
    "[workflowview]": re.compile(r"^(externalToolWorkerPath|includedWorkerPath|workflowOutputPath|lasting)"),
    "[workflow_settings]": re.compile(r"^path"),
    "[color_schema_settings]": re.compile(r"^colors_scheme_dir"),
    "[user_apps]": re.compile(r"^(recently_downloaded|download_file|temporary_dir|file_storage_dir|data_dir)"),
    "[project_loader]": re.compile(r"^recentItems"),
    "[back_translation]": re.compile(r"^lastFile"),
    "[plugin_enzymes]": re.compile(r"^lastFile"),
    "[gui]": re.compile(r"^(lastDir|lastFile|[^=]*\\lastDir)"),
}


def sanitize(text: str) -> tuple[str, list[str]]:
    out: list[str] = []
    removed: list[str] = []
    section = ""
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            section = s
            out.append(line)
            continue
        if s and not s.startswith(";") and "=" in s:
            key = s.split("=", 1)[0].strip()
            pat = SECTION_KEY_PATTERNS.get(section)
            if pat and pat.match(key):
                removed.append(f"{section} {s[:120]}")
                continue
            if section.startswith("[snpEffDatabaseList") and ("/" in s.split("=", 1)[1] or "\\" in s.split("=", 1)[1]):
                removed.append(f"{section} {s[:120]}")
                continue
        out.append(line)
    return "\n".join(out) + "\n", removed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ini", help="Path to UGENE.ini (in the portable UGENE dir)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    p = Path(args.ini)
    text = p.read_text(encoding="utf-8", errors="replace")
    new_text, removed = sanitize(text)
    print(f"removed {len(removed)} machine-specific entries from {p}")
    for r in removed:
        print("  -", r)
    if not args.dry_run:
        p.write_text(new_text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
