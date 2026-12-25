r"""Generate/merge UGENE.ini (portable settings) that re-skins UGENE annotation
colors to the Geneious Prime 2027.0.2 defaults.

Verified against UGENE 53.1 sources (AnnotationSettings.cpp / EMBLGenbankAbstractDocument.cpp):
- colors are looked up by the annotation NAME string, case-sensitively;
- annotations loaded from GenBank get the RAW FILE KEY as name ("promoter",
  "terminator", "TATA_signal", ...), while annotations created inside UGENE get
  the registered visual name ("Promoter", "Terminator", "CAAT Signal", ...);
- therefore BOTH spellings must be present in annotation_settings/.
- ini is read once at startup -> restart UGENE after applying.
- registry save() never deletes unknown groups -> merging is safe.

INI format (proven readable by UGENE 53.1): a single [annotation_settings]
section with composite keys "<escaped-name>\color" / "<escaped-name>\color_dark".
QSettings ini escaping: space -> %20, apostrophe -> %27.

Usage: close UGENE first, then run this script; it rewrites only the
[annotation_settings] block of D:/bin/ugene/app/UGENE.ini and keeps everything else.
"""
import colorsys
import re

INIFILE = r"D:\bin\ugene\app\UGENE.ini"

# --- Geneious base colors (research/geneious_default_colors.txt, authoritative) ---
GEN = {
    "CDS": "#FFFF00",
    "gene": "#00B200",
    "promoter": "#BAFF00",
    "terminator": "#FF5300",
    "regulatory": "#0EA089",
    "enhancer": "#0EA089",
    "operon": "#0EA089",
    "rep_origin": "#50B3FF",
    "oriT": "#50B3FF",          # origin family
    "RBS": "#50B3FF",           # Geneious has no dedicated color; origin-adjacent blue
    "source": "#0000FF",
    "misc_feature": "#AAAAAA",
    "Region": "#AAAAAA",
    "misc_signal": "#FF7396",
    "-10_signal": "#FF7396",    # Geneious renders olive arrows; base = misc_signal family
    "-35_signal": "#FF7396",
    "misc_difference": "#FFB400",
    "unsure": "#FFB400",
    "variation": "#FFB400",
    "misc_RNA": "#FF0064",
    "tRNA": "#FF00A0",
    "rRNA": "#FF0000",
    "mRNA": "#BE3232",
    "tmRNA": "#BE3232",
    "prim_transcript": "#BE3232",
    "ncRNA": "#BE6464",
    "scRNA": "#BE6464",
    "snRNA": "#BE6464",
    "snoRNA": "#BE6464",
    "precursor_RNA": "#FF4600",
    "sig_peptide": "#FF73FF",
    "protein_bind": "#B46400",
    "misc_binding": "#B46400",  # binding-site family
    "primer": "#007C00",
    "primer_bind": "#007C00",
    "intron": "#F5F5F5",
    "5'UTR": "#F5F5F5",
    "3'UTR": "#F5F5F5",
    "5'clip": "#F5F5F5",
    "3'clip": "#F5F5F5",
    "exon": "#646464",
    "polyA_signal": "#00CCCC",
    "polyA_site": "#00FFFF",
    "CAAT_signal": "#00CCCC",
    "TATA_signal": "#00CCCC",
    "GC_signal": "#00CCCC",
    "attenuator": "#FF5300",        # transcription terminator family
    "repeat_region": "#E7960A",
    "repeat_unit": "#AFD3FF",
    "LTR": "#E7960A",
    "mobile_element": "#E7960A",
    "transposon": "#E7960A",
    "modified_base": "#FF6400",
    "conflict": "#FF6400",
    "mat_peptide": "#005A28",
    "propeptide": "#B9E6C8",
    "gap": "#EEEEEE",
    "assembly_gap": "#EEEEEE",
    "Site": "#00468C",
    # extras: keys not in UGENE's FK table but present in real Geneious exports
    "insertion_seq": "#E7960A",     # INSDC predecessor of mobile_element
    "CAAT_singal": "#00CCCC",       # misspelling found in D:/bioinfo/map_cleaner samples
}

# UGENE visual names (annotations created inside UGENE) -> same Geneious color
# NOTE: do NOT add visual names that differ from their GenBank key only by case
# (Promoter/Terminator/Enhancer/Primer/Attenuator/Conflict). Windows QSettings ini
# keys are case-insensitive: every UGENE exit collapses such pairs, dropping the
# Title-Case entry. The lowercase GenBank-key form is the one that survives and it
# covers all file-loaded annotations (the real workflow).
VISUAL = {
    "Promoter Eukaryotic": "promoter",
    "Promoter Prokaryotic": "promoter",
    "Silencer": "enhancer",
    "CAAT Signal": "CAAT_signal",
    "TATA Signal": "TATA_signal",
    "GC-Signal": "GC_signal",
    "PolyA Signal": "polyA_signal",
    "Misc. Signal": "misc_signal",
    "-10 Signal": "-10_signal",
    "-35 Signal": "-35_signal",
    "Restriction Site": "#6464FF",   # Geneious "restriction site"
    "Signal Sequence": "sig_peptide",
    "Repetitive region": "repeat_region",
    "Variant": "variation",
    "Overhang": "#95E2FF",
    "Site: Misc": "Site",
    "Region: Misc": "Region",
}

for vname, target in VISUAL.items():
    VISUAL[vname] = GEN.get(target, target) if target else VISUAL[vname]

MAPPING = {**GEN, **VISUAL}

# annotations named "source" are hidden by UGENE defaults; Geneious shows them
FORCE_VISIBLE = {"source"}


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#%02X%02X%02X" % rgb


def transform_light_to_dark(rgb):
    """UGENE FeatureColors::transformLightToDark: HSV s*0.8, v*0.5 cap 150."""
    r, g, b = [v / 255.0 for v in rgb]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    s = min(max(int(s * 255 * 0.8), 0), 255)
    v = min(int(v * 255 * 0.5), 150)
    r2, g2, b2 = colorsys.hsv_to_rgb(h, s / 255.0, v / 255.0)
    return (round(r2 * 255), round(g2 * 255), round(b2 * 255))


def escape_name(name):
    """QSettings ini escaping for characters outside [a-zA-Z0-9_-]."""
    return re.sub(r"[^A-Za-z0-9_-]", lambda m: "%%%02X" % ord(m.group()), name)


def build_block():
    lines = []
    for name in sorted(MAPPING, key=str.lower):
        color = MAPPING[name]
        dark = rgb_to_hex(transform_light_to_dark(hex_to_rgb(color)))
        esc = escape_name(name)
        lines.append(f"{esc}\\color={color}")
        lines.append(f"{esc}\\color_dark={dark}")
        if name in FORCE_VISIBLE:
            lines.append(f"{esc}\\visible=true")
    return lines


def main():
    with open(INIFILE, encoding="utf-8") as f:
        src = f.read().splitlines()

    out, in_annot = [], False
    for line in src:
        if line.startswith("["):
            in_annot = line.startswith("[annotation_settings")
        if not in_annot:
            out.append(line)

    # [annotation_settings] first, then the generated keys, then the rest
    out = ["[annotation_settings]"] + build_block() + out

    with open(INIFILE, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    print(f"merged {len(MAPPING)} types into {INIFILE}")


if __name__ == "__main__":
    main()
