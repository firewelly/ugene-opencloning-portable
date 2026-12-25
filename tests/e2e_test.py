#!/usr/bin/env python
"""End-to-end tests for the UGENE x OpenCloning portable package.

Run with the bundled Python:
    runtime/python/python.exe tests/e2e_test.py

Covers:
  1. oc-bridge CLI: doctor / info / digest / gibson(2,3) / restriction-ligation(2,3) / ligation / pcr + errors
  2. External-tool .etc command lines -> bridge -> output files (same commands UGENE runs)
  3. Workflow templates: generator reproducibility, actor/attribute/wizard consistency
  4. Portable package integrity: required files, launcher flow paths, config copies, ini sanitizing
  5. Portable runtime: relocation-safe doctor/vd.py, zip integrity
  6. OpenCloning MCP server: POST /mcp initialize returns HTTP 200
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "bridge" / "oc-bridge.exe"
DIST = ROOT / "dist" / "UGENE-OpenCloning-Portable"
ZIP_PATH = ROOT / "dist" / "UGENE-53.1-OpenCloning-Geneious-Portable-v1.0.0.zip"
FIXTURES = ROOT / "tests" / "fixtures"

sys.path.insert(0, str(ROOT / "runtime" / "python" / "Lib" / "site-packages"))
from opencloning.dna_functions import format_sequence_genbank  # noqa: E402
from pydna.dseqrecord import Dseqrecord  # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def write_gb(ds, name: str, path: Path) -> None:
    tfs = format_sequence_genbank(ds, name)
    path.write_text(tfs.file_content, encoding="utf-8")


def run_bridge(*args, exe: Path = BRIDGE) -> tuple[int, dict | None, dict | None, str]:
    proc = subprocess.run(
        [str(exe), *[str(a) for a in args]],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    out = None
    err = None
    if proc.stdout.strip():
        try:
            out = json.loads(proc.stdout)
        except json.JSONDecodeError:
            out = {"_raw": proc.stdout}
    if proc.stderr.strip():
        try:
            err = json.loads(proc.stderr.strip().splitlines()[-1])
        except json.JSONDecodeError:
            err = {"_raw": proc.stderr}
    return proc.returncode, out, err, proc.stderr


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def check(name: str, cond: bool, detail: str = "") -> None:
    RESULTS.append((name, bool(cond), detail))
    mark = "PASS" if cond else "FAIL"
    print(f"[{mark}] {name}" + (f" -- {detail}" if detail and not cond else ""))


def block_after(text: str, marker: str) -> str:
    """Return the balanced-brace block following marker (first '{')."""
    i = text.find(marker)
    if i < 0:
        return ""
    j = text.find("{", i + len(marker))
    if j < 0:
        return ""
    depth = 0
    for k in range(j, len(text)):
        if text[k] == "{":
            depth += 1
        elif text[k] == "}":
            depth -= 1
            if depth == 0:
                return text[j : k + 1]
    return ""


# ---------------------------------------------------------------------------
# 1. bridge CLI
# ---------------------------------------------------------------------------
def build_fixtures(tmp: Path) -> dict:
    files = {}
    # Gibson 2 fragments (40 bp terminal homology) -> 140 bp circular
    files["frag1"] = FIXTURES / "frag1.gb"
    files["frag2"] = FIXTURES / "frag2.gb"
    # Gibson 3 fragments (40 bp homology each boundary) -> 150 bp circular
    x = "ATGCGTACGTTAGCTAGCTAGCTACGATCGATCGTAGCTA"  # 40 bp
    y = "TTGACCGGTTAACGATCGATCGGCTAGCTAGCATCGATCA"  # 40 bp
    z = "GCTACGATCGTAGCTAGCTAACGTTGGCTAGCTAGCATCG"  # 40 bp
    a, b, c = "AAAAAAAAAA", "CCCCCCCCCC", "GGGGGGGGGG"
    g3 = [x + a + y, y + b + z, z + c + x]
    files["g3"] = []
    for i, seq in enumerate(g3, 1):
        p = tmp / f"g3_{i}.gb"
        write_gb(Dseqrecord(seq), f"g3_{i}", p)
        files["g3"].append(p)
    # Golden Gate 2 fragments (from OpenCloning tests) -> 2 circular products (48/44 bp)
    gg2 = [
        "AAggtctcaACGTagagtcacacaggactactaCGTAagagaccAA",
        "AAggtctcaCGTAagagtcacacaggactactaACGTagagaccAA",
    ]
    files["gg2"] = []
    for i, seq in enumerate(gg2, 1):
        p = tmp / f"gg2_{i}.gb"
        write_gb(Dseqrecord(seq, circular=True), f"gg2_{i}", p)
        files["gg2"].append(p)
    # Golden Gate 3 fragments (designed from OpenCloning 4-fragment test) -> 27 bp circular
    gg3 = [
        "GGTCTCAattaAAAAAttaaAGAGACC",
        "GGTCTCAttaaCCCCCatatAGAGACC",
        "GGTCTCAatatGGGGGattaAGAGACC",
    ]
    files["gg3"] = []
    for i, seq in enumerate(gg3, 1):
        p = tmp / f"gg3_{i}.gb"
        write_gb(Dseqrecord(seq), f"gg3_{i}", p)
        files["gg3"].append(p)
    # ligation fragments
    for i, seq in enumerate(["ATCGATCG", "GCTAGCTA"], 1):
        p = tmp / f"lig_{i}.gb"
        write_gb(Dseqrecord(seq), f"lig_{i}", p)
        files[f"lig{i}"] = p
    files["pcr_template"] = FIXTURES / "pcr_template.gb"
    files["demo_vector"] = FIXTURES / "demo_vector.gb"
    return files


def test_bridge(tmp: Path, fx: dict) -> None:
    section("bridge CLI")
    rc, out, err, _ = run_bridge("doctor")
    check("bridge doctor", rc == 0 and out and out.get("opencloning") == "3.5.0" and out.get("bundled") is True, str(out or err))

    rc, out, err, _ = run_bridge("info", fx["frag1"])
    check("bridge info frag1", rc == 0 and out and out.get("length") == 110 and out.get("circular") is False, str(out or err))

    # digest: EcoRI+BamHI on circular demo_vector -> 30 + 51 bp linear fragments
    dig_dir = tmp / "digest_out"
    rc, out, err, _ = run_bridge("digest", "--input", fx["demo_vector"], "--enzymes", "EcoRI,BamHI", "--out-dir", dig_dir)
    sizes = sorted(p["length"] for p in (out or {}).get("products", []))
    names = sorted(p.name for p in dig_dir.glob("*.gb")) if dig_dir.is_dir() else []
    check("bridge digest EcoRI,BamHI", rc == 0 and out and out.get("ok") and sizes == [30, 51] and len(names) == 2, f"{sizes} {names} {err}")

    # digest: EcoRI -> 1 linear 77 bp fragment
    dig1 = tmp / "digest1_out"
    rc, out, err, _ = run_bridge("digest", "--input", fx["demo_vector"], "--enzymes", "EcoRI", "--out-dir", dig1)
    sizes = [p["length"] for p in (out or {}).get("products", [])]
    check("bridge digest EcoRI", rc == 0 and out and out.get("ok") and sizes == [77], f"{sizes} {err}")

    # gibson 2 fragments -> 140 bp circular
    g2 = tmp / "gibson2.gb"
    rc, out, err, _ = run_bridge(
        "gibson", "--input", fx["frag1"], "--input", fx["frag2"],
        "--min-homology", "40", "--circular-only", "true", "--name", "Gibson_2", "--output", g2,
    )
    prods = (out or {}).get("products", [])
    check(
        "bridge gibson 2 fragments",
        rc == 0 and out and out.get("ok") and len(prods) == 1 and prods[0]["length"] == 140
        and prods[0]["circular"] is True and prods[0]["name"] == "Gibson_2" and g2.is_file(),
        str(out or err),
    )

    # gibson 3 fragments -> 150 bp circular
    g3 = tmp / "gibson3.gb"
    rc, out, err, _ = run_bridge(
        "gibson", "--input", fx["g3"][0], "--input", fx["g3"][1], "--input", fx["g3"][2],
        "--min-homology", "40", "--circular-only", "true", "--name", "Gibson_3", "--output", g3,
    )
    prods = (out or {}).get("products", [])
    check(
        "bridge gibson 3 fragments",
        rc == 0 and out and out.get("ok") and len(prods) == 1 and prods[0]["length"] == 150 and prods[0]["circular"] is True,
        str(out or err),
    )

    # golden gate 2 fragments
    gg2 = tmp / "gg2.gb"
    rc, out, err, _ = run_bridge(
        "restriction-ligation", "--input", fx["gg2"][0], "--input", fx["gg2"][1],
        "--enzymes", "BsaI", "--circular-only", "true", "--sort-by-recognition-sites", "true",
        "--name", "GG2", "--output", gg2,
    )
    prods = (out or {}).get("products", [])
    check(
        "bridge golden gate 2 fragments",
        rc == 0 and out and out.get("ok") and len(prods) >= 1 and all(p["circular"] for p in prods) and gg2.is_file(),
        str(out or err),
    )

    # golden gate 3 fragments -> 27 bp circular
    gg3 = tmp / "gg3.gb"
    rc, out, err, _ = run_bridge(
        "restriction-ligation", "--input", fx["gg3"][0], "--input", fx["gg3"][1], "--input", fx["gg3"][2],
        "--enzymes", "BsaI", "--circular-only", "true", "--sort-by-recognition-sites", "true",
        "--name", "GG3", "--output", gg3,
    )
    prods = (out or {}).get("products", [])
    check(
        "bridge golden gate 3 fragments",
        rc == 0 and out and out.get("ok") and len(prods) == 1 and prods[0]["length"] == 27 and prods[0]["circular"] is True,
        str(out or err),
    )

    # pcr
    pcr = tmp / "pcr.gb"
    rc, out, err, _ = run_bridge(
        "pcr", "--template", fx["pcr_template"], "--forward", "ACGTACGT", "--reverse", "GCGCGCGC",
        "--min-annealing", "8", "--name", "PCR_product", "--output", pcr,
    )
    prods = (out or {}).get("products", [])
    check(
        "bridge pcr",
        rc == 0 and out and out.get("ok") and len(prods) == 1 and prods[0]["length"] == 22 and prods[0]["name"] == "PCR_product",
        str(out or err),
    )

    # ligation (blunt) -> two 16 bp circular products
    lig = tmp / "lig.gb"
    rc, out, err, _ = run_bridge(
        "ligation", "--input", fx["lig1"], "--input", fx["lig2"], "--blunt", "true", "--output", lig,
    )
    prods = (out or {}).get("products", [])
    check(
        "bridge ligation blunt",
        rc == 0 and out and out.get("ok") and len(prods) == 2 and all(p["length"] == 16 for p in prods),
        str(out or err),
    )

    # error handling
    rc, out, err, _ = run_bridge("info", tmp / "does_not_exist.gb")
    check("bridge error: missing input", rc != 0 and err and err.get("ok") is False and "not found" in err.get("error", ""), str(err))

    rc, out, err, _ = run_bridge("digest", "--input", fx["demo_vector"], "--enzymes", "NotAnEnzyme", "--out-dir", tmp / "bad")
    check("bridge error: invalid enzyme", rc != 0 and err and err.get("ok") is False and "NotAnEnzyme" in err.get("error", ""), str(err))

    rc, out, err, _ = run_bridge(
        "pcr", "--template", fx["pcr_template"], "--forward", "AAAAAAAA", "--reverse", "CCCCCCCC",
        "--min-annealing", "8", "--output", tmp / "badpcr.gb",
    )
    check("bridge error: no primer binding", rc != 0 and err and err.get("ok") is False, str(err))


# ---------------------------------------------------------------------------
# 2. external tool .etc cmdlines + workflow config consistency
# ---------------------------------------------------------------------------
def load_generator():
    spec = importlib.util.spec_from_file_location("oc_generate_workflows", ROOT / "scripts" / "generate_workflows.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_etc(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    attrs_block = block_after(text, ".attributes")
    inputs_block = block_after(text, ".inputs")
    outputs_block = block_after(text, ".outputs")
    attrs = set(re.findall(r"^\s{8}([A-Za-z0-9_-]+)\s*\{", attrs_block, re.M))
    inputs = set(re.findall(r"^\s{8}([A-Za-z0-9_-]+)\s*\{", inputs_block, re.M))
    outputs = set(re.findall(r"^\s{8}([A-Za-z0-9_-]+)\s*\{", outputs_block, re.M))
    cmd = re.search(r'cmdline:\s*"([^"]+)"', text)
    cmdline = cmd.group(1) if cmd else ""
    return {"text": text, "attrs": attrs, "inputs": inputs, "outputs": outputs, "cmdline": cmdline}


def expand_etc_cmdline(cmdline: str, values: dict[str, str], bridge_exe: Path) -> list[str]:
    # Replace %UCUST_OPENCLONING_BRIDGE% and $var tokens. Tokens are space separated in our .etc files.
    cmd = cmdline.replace("%UCUST_OPENCLONING_BRIDGE%", str(bridge_exe))
    args: list[str] = []
    for tok in cmd.split():
        if tok.startswith("$"):
            key = tok[1:]
            if key not in values:
                raise KeyError(f"unresolved {tok}")
            args.append(values[key])
        else:
            args.append(tok)
    return args


def test_etc_e2e(tmp: Path, fx: dict) -> None:
    section("external tool .etc end-to-end")
    etc_dir = ROOT / "config" / "ExternalToolConfig"
    configs = {p.stem: parse_etc(p) for p in sorted(etc_dir.glob("*.etc"))}
    check("six .etc external tool configs", set(configs) == {
        "oc_gibson", "oc_gibson3", "oc_golden_gate", "oc_golden_gate3", "oc_pcr", "oc_digest",
    }, str(sorted(configs)))

    for name, cfg in configs.items():
        vars_used = set(re.findall(r"\$([A-Za-z0-9_-]+)", cfg["cmdline"]))
        unknown = vars_used - cfg["attrs"] - cfg["inputs"] - cfg["outputs"]
        check(f".etc {name} cmdline vars declared", cfg["cmdline"] and not unknown, f"unknown={unknown}")

    # Run the actual cmdline declared in each .etc, substituting concrete test files.
    def run_etc(name: str, values: dict[str, str]) -> tuple[int, dict | None, dict | None, str]:
        argv = expand_etc_cmdline(configs[name]["cmdline"], values, BRIDGE)
        proc = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        out = json.loads(proc.stdout) if proc.stdout.strip() else None
        err = json.loads(proc.stderr.strip().splitlines()[-1]) if proc.stderr.strip() else None
        return proc.returncode, out, err, proc.stderr

    rc, out, err, _ = run_etc("oc_gibson", {
        "in1": str(fx["frag1"]), "in2": str(fx["frag2"]), "out": str(tmp / "etc_gibson.gb"),
        "min-homology": "40", "circular-only": "true", "product-name": "ETC_Gibson",
    })
    check(".etc oc_gibson cmdline runs", rc == 0 and out and out.get("ok") and (out["products"][0]["length"] == 140), str(out or err))

    rc, out, err, _ = run_etc("oc_gibson3", {
        "in1": str(fx["g3"][0]), "in2": str(fx["g3"][1]), "in3": str(fx["g3"][2]), "out": str(tmp / "etc_gibson3.gb"),
        "min-homology": "40", "circular-only": "true", "product-name": "ETC_Gibson3",
    })
    check(".etc oc_gibson3 cmdline runs", rc == 0 and out and out.get("ok") and (out["products"][0]["length"] == 150), str(out or err))

    rc, out, err, _ = run_etc("oc_golden_gate", {
        "in1": str(fx["gg2"][0]), "in2": str(fx["gg2"][1]), "enzymes": "BsaI",
        "circular-only": "true", "sort-by-recognition-sites": "true", "product-name": "ETC_GG2",
        "out": str(tmp / "etc_gg2.gb"),
    })
    check(".etc oc_golden_gate cmdline runs", rc == 0 and out and out.get("ok") and len(out.get("products", [])) >= 1, str(out or err))

    rc, out, err, _ = run_etc("oc_golden_gate3", {
        "in1": str(fx["gg3"][0]), "in2": str(fx["gg3"][1]), "in3": str(fx["gg3"][2]), "enzymes": "BsaI",
        "circular-only": "true", "sort-by-recognition-sites": "true", "product-name": "ETC_GG3",
        "out": str(tmp / "etc_gg3.gb"),
    })
    check(".etc oc_golden_gate3 cmdline runs", rc == 0 and out and out.get("ok") and out["products"][0]["length"] == 27, str(out or err))

    rc, out, err, _ = run_etc("oc_pcr", {
        "in1": str(fx["pcr_template"]), "forward": "ACGTACGT", "reverse": "GCGCGCGC",
        "min-annealing": "8", "product-name": "ETC_PCR", "out": str(tmp / "etc_pcr.gb"),
    })
    check(".etc oc_pcr cmdline runs", rc == 0 and out and out.get("ok") and out["products"][0]["length"] == 22, str(out or err))

    outdir = tmp / "etc_digest"
    rc, out, err, _ = run_etc("oc_digest", {
        "in1": str(fx["demo_vector"]), "enzymes": "EcoRI,BamHI", "out-dir": str(outdir),
    })
    check(".etc oc_digest cmdline runs", rc == 0 and out and out.get("ok") and len(list(outdir.glob("*.gb"))) == 2, str(out or err))


# ---------------------------------------------------------------------------
# 3. workflow templates
# ---------------------------------------------------------------------------
def test_workflows() -> None:
    section("workflow templates")
    gen = load_generator()
    wf_dir = ROOT / "config" / "workflows"
    expected = {s["filename"] for s in gen.SPECS}
    actual = {p.name for p in wf_dir.glob("*.uwl")}
    check("six workflow templates exist", actual == expected, f"actual={sorted(actual)}")

    for spec in gen.SPECS:
        path = wf_dir / spec["filename"]
        if not path.is_file():
            check(f"workflow {spec['filename']} generated content matches", False, "missing")
            continue
        rendered = gen.render_workflow(spec)
        current = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        check(f"workflow {spec['filename']} reproducible by generator", current == rendered)
        text = current
        etc_path = ROOT / "config" / "ExternalToolConfig" / f"{spec['worker_type']}.etc"
        check(f"workflow {spec['filename']} worker .etc exists", etc_path.is_file())
        check(
            f"workflow {spec['filename']} declares wizard",
            f'type:{spec["worker_type"]};' in text and ".meta" in text and "wizard {" in text,
        )
        check(f"workflow {spec['filename']} title", f'workflow "{spec["title"]}"' in text)
        # every wizard element/param reference must match an actor / actor attribute
        refs = set(re.findall(r"^\s+([a-z0-9-]+)\.([a-z0-9-]+)\s*\{", text, re.M))
        actor_ids = {"read-frag1", "read-frag2", "read-frag3", spec["actor_id"], "write-product"}
        bad = [f"{a}.{b}" for a, b in refs if a not in actor_ids]
        check(f"workflow {spec['filename']} wizard refs actors", not bad, str(bad))
        if etc_path.is_file():
            etc = parse_etc(etc_path)
            attrs = etc["attrs"]
            param_refs = {b for a, b in refs if a == spec["actor_id"]}
            check(
                f"workflow {spec['filename']} wizard params declared in .etc",
                param_refs <= (attrs | {"url-out"}),
                f"missing={param_refs - attrs}",
            )

    # XML config + relative path
    xml_path = ROOT / "config" / "CustomExternalToolConfig" / "opencloning_bridge.xml"
    root = ET.parse(xml_path).getroot()
    check("external tool XML id/name", root.findtext("id") == "opencloning_bridge" and root.findtext("executableName") == "oc-bridge.exe")
    rel = root.findtext("executableFullPath") or ""
    check("external tool XML uses relative path", rel.startswith("../"), rel)
    target = (DIST / "UGENE" / "CustomExternalToolConfig" / rel).resolve()
    check("external tool XML path resolves in portable", target.is_file(), str(target))


# ---------------------------------------------------------------------------
# 4. portable package integrity
# ---------------------------------------------------------------------------
def test_portable() -> None:
    section("portable package integrity")
    required = [
        DIST / "UGENE-OpenCloning-Launcher.exe",
        DIST / "启动UGENE-OpenCloning.bat",
        DIST / "启动OpenCloningWeb.bat",
        DIST / "启动OpenCloningMCP.bat",
        DIST / "安装vector-design技能.bat",
        DIST / "配置ZCode-MCP.bat",
        DIST / "配置VSCode-MCP.bat",
        DIST / "创建快捷方式.bat",
        DIST / "README-Portable.md",
        DIST / "RELEASE_NOTES.md",
        DIST / "create_shortcuts.py",
        DIST / "流程启动器.lnk",
        DIST / "OpenCloning Web.lnk",
        DIST / "UGENE + OpenCloning.lnk",
        DIST / "OpenCloning MCP.lnk",
        DIST / "icons" / "ugene.ico",
        DIST / "icons" / "opencloning.ico",
        DIST / "manual" / "index.html",
        DIST / "UGENE" / "ugeneui.exe",
        DIST / "UGENE" / "UGENE.ini",
        DIST / "UGENE" / "CustomExternalToolConfig" / "opencloning_bridge.xml",
        DIST / "UGENE" / "opencloning" / "bridge" / "oc-bridge.exe",
        DIST / "UGENE" / "opencloning" / "bridge" / "opencloning_bridge.py",
        DIST / "UGENE" / "opencloning" / "runtime" / "python" / "python.exe",
        DIST / "UGENE" / "opencloning" / "runtime" / "python" / "Lib" / "site-packages" / "opencloning" / "main.py",
        DIST / "UGENE" / "opencloning" / "web" / "opencloning_web.py",
        DIST / "UGENE" / "opencloning" / "web" / "frontend" / "index.html",
        DIST / "UGENE" / "opencloning" / "web" / "frontend" / "assets",
        DIST / "UGENE" / "opencloning" / "skill" / "vector-design" / "SKILL.md",
        DIST / "UGENE" / "opencloning" / "skill" / "plasmid-map" / "SKILL.md",
        DIST / "UGENE" / "opencloning" / "mcp" / "register_zcode_mcp.py",
    ]
    missing = [str(p.relative_to(DIST)) for p in required if not p.exists()]
    check("portable required files", not missing, f"missing={missing}")

    # copies match source
    cfg_pairs = []
    for p in sorted((ROOT / "config" / "ExternalToolConfig").glob("*.etc")):
        cfg_pairs.append((p, DIST / "UGENE" / "ExternalToolConfig" / p.name))
    for p in sorted((ROOT / "config" / "workflows").glob("*.uwl")):
        cfg_pairs.append((p, DIST / "UGENE" / "opencloning" / "workflows" / p.name))
        cfg_pairs.append((p, DIST / "UGENE" / "data" / "workflow_samples" / "OpenCloning" / p.name))
    cfg_pairs.append((ROOT / "config" / "CustomExternalToolConfig" / "opencloning_bridge.xml",
                      DIST / "UGENE" / "CustomExternalToolConfig" / "opencloning_bridge.xml"))
    cfg_pairs.append((ROOT / "bridge" / "oc-bridge.exe", DIST / "UGENE" / "opencloning" / "bridge" / "oc-bridge.exe"))
    cfg_pairs.append((ROOT / "bridge" / "opencloning_bridge.py", DIST / "UGENE" / "opencloning" / "bridge" / "opencloning_bridge.py"))
    for src, dst in cfg_pairs:
        ok = dst.is_file() and src.read_bytes() == dst.read_bytes()
        check(f"portable copy matches {src.name}", ok, str(dst))

    # examples match fixtures
    for p in sorted(FIXTURES.glob("*.gb")):
        dst = DIST / "UGENE" / "opencloning" / "examples" / p.name
        check(f"example {p.name} present", dst.is_file() and dst.read_bytes() == p.read_bytes())

    # launcher flow paths
    launcher_cs = (ROOT / "launcher" / "Launcher.cs").read_text(encoding="utf-8")
    flow_paths = re.findall(r'@"([^"]+\.uwl)"', launcher_cs)
    check("launcher declares 6 flow templates", len(flow_paths) == 6, str(flow_paths))
    bad_paths = []
    for rel in flow_paths:
        p = DIST / rel.replace("\\", "/")
        if not p.is_file():
            bad_paths.append(rel)
    check("launcher flow templates resolve inside portable root", not bad_paths, f"broken={bad_paths}")

    exe = (DIST / "UGENE-OpenCloning-Launcher.exe").read_bytes() if (DIST / "UGENE-OpenCloning-Launcher.exe").is_file() else b""
    missing_in_exe = [rel for rel in flow_paths if rel.encode("utf-16le") not in exe]
    check("launcher exe embeds valid flow paths", bool(exe) and not missing_in_exe, f"stale exe paths={missing_in_exe}")
    exe_utf16 = exe.decode("utf-16le", errors="ignore")
    languages = ["English", "简体中文", "繁體中文", "Русский", "日本語", "Français", "한국어", "Deutsch"]
    missing_langs = [lang for lang in languages if lang not in exe_utf16]
    check("launcher exe embeds all 8 UI languages", bool(exe) and not missing_langs, f"missing={missing_langs}")
    check("launcher exe passes -workflow-output-dir", "workflow-output-dir" in exe_utf16 and "UGENE_WORKFLOW_OUTPUT_DIR" in exe_utf16)
    sp = DIST / "UGENE" / "opencloning" / "runtime" / "python" / "Lib" / "site-packages"
    editable = [p.name for p in sp.glob("*.pth") if "opencloning" in p.name.lower()]
    check("runtime has no editable opencloning .pth pointing at sources", not editable, str(editable))
    py_rt = DIST / "UGENE" / "opencloning" / "runtime" / "python" / "python.exe"
    proc = subprocess.run([str(py_rt), "-c", "import opencloning.main as m; print(m.__file__)"], cwd=str(sp), capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    check("bundled runtime imports opencloning from inside dist", proc.returncode == 0 and str(DIST).lower() in proc.stdout.lower(),
          (proc.stdout + proc.stderr)[-300:])

    # UGENE.ini sanitized (no absolute drive paths)
    ini = (DIST / "UGENE" / "UGENE.ini").read_text(encoding="utf-8", errors="replace")
    abs_lines = [ln for ln in ini.splitlines() if re.search(r"[A-Za-z]:[\\/]", ln) or "/Users/" in ln or "/home/" in ln]
    check("UGENE.ini has no machine-specific absolute paths", not abs_lines, str(abs_lines[:3]))
    check("UGENE.ini keeps Geneious theme + non-tabbed windows", "tabbed_windows=false" in ini and "[annotation_settings]" in ini, "")


# ---------------------------------------------------------------------------
# 5. portable runtime + relocation + zip
# ---------------------------------------------------------------------------
def test_runtime() -> None:
    section("portable runtime")
    dist_bridge = DIST / "UGENE" / "opencloning" / "bridge" / "oc-bridge.exe"
    rc, out, err, stderr = run_bridge("doctor", exe=dist_bridge)
    exe_path = (out or {}).get("executable", "")
    check(
        "dist oc-bridge doctor uses bundled runtime",
        rc == 0 and out and out.get("bundled") is True and out.get("opencloning") == "3.5.0"
        and str(DIST).lower() in exe_path.lower(),
        f"{out or err or stderr}",
    )

    py = DIST / "UGENE" / "opencloning" / "runtime" / "python" / "python.exe"
    vd = DIST / "UGENE" / "opencloning" / "skill" / "vector-design" / "scripts" / "vd.py"
    proc = subprocess.run([str(py), str(vd), "doctor"], cwd=str(DIST.parent), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=120)
    vd_out = proc.stdout.replace(chr(92) * 2, chr(92))
    check(
        "dist vd.py doctor resolves portable",
        proc.returncode == 0 and str(DIST).lower() in vd_out.lower() and "workflows" in proc.stdout,
        (proc.stdout + proc.stderr)[-400:],
    )
    proc = subprocess.run([str(py), str(vd), "templates"], cwd=str(DIST.parent), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=120)
    check("dist vd.py templates lists 6", proc.returncode == 0 and proc.stdout.count(".uwl") == 6, proc.stdout[-300:])

    # relocation: rename dist temporarily, verify relative paths still work, rename back
    moved = DIST.with_name(DIST.name + "-moved-e2e")
    if moved.exists():
        shutil.rmtree(moved)
    ok = False
    detail = ""
    try:
        DIST.rename(moved)
        moved_bridge = moved / "UGENE" / "opencloning" / "bridge" / "oc-bridge.exe"
        rc, out, err, stderr = run_bridge("doctor", exe=moved_bridge)
        moved_py = moved / "UGENE" / "opencloning" / "runtime" / "python" / "python.exe"
        moved_vd = moved / "UGENE" / "opencloning" / "skill" / "vector-design" / "scripts" / "vd.py"
        proc = subprocess.run([str(moved_py), str(moved_vd), "doctor"], cwd=str(moved.parent),
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        moved_out = proc.stdout.replace(chr(92) * 2, chr(92))
        ok = (
            rc == 0 and out and out.get("bundled") is True
            and str(moved).lower() in (out.get("executable", "")).lower()
            and proc.returncode == 0 and str(moved).lower() in moved_out.lower()
        )
        detail = proc.stdout[-300:] or stderr
    except Exception as exc:  # noqa: BLE001
        detail = f"{type(exc).__name__}: {exc}"
    finally:
        if moved.exists() and not DIST.exists():
            moved.rename(DIST)
        elif moved.exists() and DIST.exists():
            shutil.rmtree(moved)
    check("portable relocation (rename folder) keeps bridge/vd working", ok, detail)

    check("release zip exists", ZIP_PATH.is_file() and ZIP_PATH.stat().st_size > 100 * 1024 * 1024, str(ZIP_PATH))
    if ZIP_PATH.is_file():
        with zipfile.ZipFile(ZIP_PATH) as zf:
            bad = zf.testzip()
            names = set(zf.namelist())
            prefix = "UGENE-53.1-OpenCloning-Geneious-Portable-v1.0.0/"
            must = [
                prefix + "UGENE-OpenCloning-Launcher.exe",
                prefix + "UGENE/opencloning/workflows/06_restriction_digest.uwl",
                prefix + "UGENE/CustomExternalToolConfig/opencloning_bridge.xml",
                prefix + "UGENE/opencloning/bridge/oc-bridge.exe",
            ]
            has_lnk = any(n.lower().endswith(".lnk") for n in names)
        check("release zip CRC test", bad is None, f"bad={bad}")
        check("release zip contains key files", all(m in names for m in must), str([m for m in must if m not in names]))
        check("release zip excludes .lnk", not has_lnk)


# ---------------------------------------------------------------------------
# 5b. local OpenCloning web app
# ---------------------------------------------------------------------------
def test_web(tmp: Path) -> None:
    section("local OpenCloning web app")
    py = DIST / "UGENE" / "opencloning" / "runtime" / "python" / "python.exe"
    script = DIST / "UGENE" / "opencloning" / "web" / "opencloning_web.py"
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = os.environ.copy()
    env.update({"OPENCLONING_WEB_PORT": str(port), "OPENCLONING_NO_BROWSER": "1"})
    log_path = tmp / "opencloning_web.log"
    log = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen([str(py), str(script)], cwd=str(tmp), env=env, stdout=log, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    ok = False
    detail = ""
    try:
        deadline = time.time() + 90
        status = None
        body = ""
        while time.time() < deadline:
            if proc.poll() is not None:
                break
            try:
                with urllib.request.urlopen(base + "/", timeout=3) as r:
                    status = r.status
                    body = r.read().decode("utf-8", errors="replace")
                if status == 200:
                    break
            except Exception:
                time.sleep(0.5)
        detail = f"status={status} logtail={log_path.read_text(encoding='utf-8', errors='replace')[-300:]}"
        if status == 200:
            import re
            asset_match = re.search(r'src="(/assets/[^"]+\.js)"', body)
            cfg = json.loads(urllib.request.urlopen(base + "/config.json", timeout=5).read().decode("utf-8"))
            enzymes = urllib.request.urlopen(base + "/restriction_enzyme_list", timeout=15).read().decode("utf-8")
            ver = json.loads(urllib.request.urlopen(base + "/version", timeout=5).read().decode("utf-8"))
            asset_bytes = urllib.request.urlopen(base + asset_match.group(1), timeout=15).read() if asset_match else b""
            ok = (
                '<div id="root">' in body and asset_match and len(asset_bytes) > 1_000_000
                and cfg.get("backendUrl") == "/" and cfg.get("enablePlannotate") is False
                and "BsaI" in enzymes and ver.get("backend_version") == "3.5.0"
            )
            detail = f"asset={asset_match.group(1) if asset_match else None} cfg={cfg} enzymes_has_BsaI={'BsaI' in enzymes} ver={ver}"
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        log.close()
    check("local OpenCloning web serves frontend + API", ok, detail)


# ---------------------------------------------------------------------------
# 6. MCP server
# ---------------------------------------------------------------------------
def test_mcp(tmp: Path) -> None:
    section("OpenCloning MCP server")
    py = DIST / "UGENE" / "opencloning" / "runtime" / "python" / "python.exe"
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = os.environ.copy()
    env["OPENCLONING_MCP_PORT"] = str(port)
    env["OPENCLONING_MCP_BASE_URL"] = f"http://localhost:{port}"
    env["OPENCLONING_MCP_DB_URL"] = f"sqlite:///{(tmp / 'mcp.sqlite').as_posix()}"
    log = open(tmp / "mcp.log", "w", encoding="utf-8")
    proc = subprocess.Popen(
        [str(py), "-m", "opencloning_mcp.server"], cwd=str(tmp), env=env,
        stdout=log, stderr=subprocess.STDOUT,
    )
    ok = False
    detail = ""
    try:
        url = f"http://127.0.0.1:{port}/mcp"
        body = json.dumps({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                       "clientInfo": {"name": "e2e-test", "version": "1.0"}},
        }).encode("utf-8")
        deadline = time.time() + 40
        status = None
        while time.time() < deadline:
            if proc.poll() is not None:
                break
            try:
                req = urllib.request.Request(
                    url, data=body, method="POST",
                    headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    status = resp.status
                    resp.read()
                break
            except Exception:
                time.sleep(0.5)
        detail = f"status={status}"
        ok = status == 200
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        log.close()
        if not ok and (tmp / "mcp.log").is_file():
            detail += " log=" + (tmp / "mcp.log").read_text(encoding="utf-8", errors="replace")[-400:]
    check("MCP initialize returns HTTP 200", ok, detail)


# ---------------------------------------------------------------------------
def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="oc-e2e-"))
    try:
        fx = build_fixtures(tmp)
        test_bridge(tmp, fx)
        test_etc_e2e(tmp, fx)
        test_workflows()
        test_portable()
        test_runtime()
        test_web(tmp)
        test_mcp(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    failed = [(n, d) for n, ok, d in RESULTS if not ok]
    print(f"\n{'=' * 60}\n{len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
    if failed:
        print("FAILED:")
        for n, d in failed:
            print(f" - {n}: {d}")
        return 1
    print("ALL E2E TESTS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
