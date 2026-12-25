#!/usr/bin/env python
"""Smoke test for the UGENE <-> OpenCloning bridge.

Run with the bundled Python:
    runtime/python/python.exe tests/smoke_test.py
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runtime" / "python" / "Lib" / "site-packages"))
BRIDGE = ROOT / "bridge" / "oc-bridge.exe"


def run_bridge(*args: str) -> dict:
    proc = subprocess.run(
        [str(BRIDGE), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise AssertionError(f"bridge failed ({proc.returncode}): {args}\nstdout: {proc.stdout}\nstderr: {proc.stderr}")
    return json.loads(proc.stdout)


def write_gb(ds, name: str, path: Path) -> None:
    from opencloning.dna_functions import format_sequence_genbank

    tfs = format_sequence_genbank(ds, name)
    path.write_text(tfs.file_content, encoding="utf-8")


def main() -> int:
    from pydna.dseqrecord import Dseqrecord

    tmp = Path(tempfile.mkdtemp(prefix="oc-bridge-smoke-"))
    try:
        # doctor
        doc = run_bridge("doctor")
        assert doc["opencloning"] == "3.5.0", doc
        assert doc["bundled"] is True, doc

        # gibson: two fragments with 40 bp terminal homology
        o1 = "ATGCGTACGTTAGCTAGCTAGCTACGATCGATCGTAGCTA"
        o2 = "TTGACCGGTTAACGATCGATCGGCTAGCTAGCATCGATCA"
        f1 = Dseqrecord(o2 + "AAAAAAAAAACCCCCCCCCCGGGGGGGGGG" + o1, name="frag1")
        f2 = Dseqrecord(o1 + "TTTTTTTTTTGGGGGGGGGGAAAAAAAACC" + o2, name="frag2")
        write_gb(f1, "frag1", tmp / "frag1.gb")
        write_gb(f2, "frag2", tmp / "frag2.gb")
        out = run_bridge(
            "gibson",
            "--input", str(tmp / "frag1.gb"),
            "--input", str(tmp / "frag2.gb"),
            "--min-homology", "40",
            "--circular-only", "true",
            "--output", str(tmp / "gibson.gb"),
            "--name", "Gibson_product",
            "--report", str(tmp / "gibson.json"),
        )
        p = out["products"][0]
        assert out["ok"] and p["length"] == 140 and p["circular"] is True and p["name"] == "Gibson_product", out

        # golden gate: 4 fragments (from OpenCloning's test_golden_gate)
        gg = [
            Dseqrecord("GGTCTCAattaAAAAAttaaAGAGACC"),
            Dseqrecord("GGTCTCAttaaCCCCCatatAGAGACC"),
            Dseqrecord("GGTCTCAatatGGGGGccggAGAGACC"),
            Dseqrecord("TTTTattaAGAGACCTTTTTGGTCTCAccggTTTT", circular=True),
        ]
        for i, frag in enumerate(gg, 1):
            write_gb(frag, f"gg{i}", tmp / f"gg{i}.gb")
        out = run_bridge(
            "restriction-ligation",
            *[x for i in range(1, 5) for x in ("--input", str(tmp / f"gg{i}.gb"))],
            "--enzymes", "BsaI",
            "--circular-only", "true",
            "--sort-by-recognition-sites", "true",
            "--output", str(tmp / "gg.gb"),
            "--name", "GG_product",
        )
        p = out["products"][0]
        assert out["ok"] and p["length"] == 39 and p["circular"] is True, out

        # pcr
        write_gb(Dseqrecord("TTTTACGTACGTAAAAAAGCGCGCGCTTTTT"), "pcr_template", tmp / "pcr_template.gb")
        out = run_bridge(
            "pcr",
            "--template", str(tmp / "pcr_template.gb"),
            "--forward", "ACGTACGT",
            "--reverse", "GCGCGCGC",
            "--min-annealing", "8",
            "--output", str(tmp / "pcr.gb"),
            "--name", "PCR_product",
        )
        p = out["products"][0]
        assert out["ok"] and p["length"] == 22 and p["name"] == "PCR_product", out

        # digest
        write_gb(Dseqrecord("AAAAAAGAATTCTTTTTT"), "digest_template", tmp / "digest_template.gb")
        out = run_bridge(
            "digest",
            "--input", str(tmp / "digest_template.gb"),
            "--enzymes", "EcoRI",
            "--out-dir", str(tmp / "digest"),
        )
        assert out["ok"] and len(out["products"]) == 2, out
        assert any(Path(p["file"]).name.startswith("digest_template_digest_1") for p in out["products"]), out

        # info
        info = run_bridge("info", str(tmp / "gibson.gb"))
        assert info["length"] == 140 and info["circular"] is True, info

        print("ALL SMOKE TESTS PASSED")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
