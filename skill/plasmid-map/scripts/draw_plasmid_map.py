r"""Headless plasmid-map renderer: GenBank in, Geneious-style SVG out (+ PNG preview).

Usage:
    python draw_plasmid_map.py input.gb [-o out.svg] [--enzymes EcoRI,BamHI,... | list.txt]
        [--max-cuts N] [--coords] [--png] [--no-png]

    --enzymes accepts either a comma-separated list or a path to a txt file with
    one enzyme name per line (# comments and blank lines allowed). Matching is
    case-insensitive; unknown names are reported on stderr and skipped.

Map style mimics Geneious Prime's circular map (research/geneious-manual/figs/
restriction_cloning.png, Golden_Gate_Cloning.png):
- thin dark-blue backbone circle, features as chunky rounded blocks stacked on it
  (overlapping features shift to outer lanes), direction arrowheads;
- features colored with the Geneious official palette (theme.MAPPING);
- restriction sites as "Name (position)" chips on the inside with leader lines
  to the exact cut position (REBASE offsets, both strands, circular wrap);
- feature name labels outside with leader lines, lane-staggered.

No third-party deps: stdlib parser + SVG writer. PNG preview via headless Edge.
Direction convention: 0 bp at 12 o'clock, clockwise.
"""
import argparse
import math
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_geneious_theme as theme  # Geneious color table (GEN + VISUAL merged)

CX = CY = 620.0            # canvas 1240x1240
R_BACKBONE = 330.0         # backbone circle radius
BACKBONE_W = 7.0           # backbone stroke width
BAND_H = 30.0              # height of one feature lane band

# (recognition site, cut offset on the top strand, 0-based from site start)
ENZYMES = {
    "EcoRI":   ("GAATTC", 1), "BamHI":  ("GGATCC", 1), "HindIII": ("AAGCTT", 1),
    "XhoI":    ("CTCGAG", 1), "SalI":   ("GTCGAC", 1), "PstI":    ("CTGCAG", 5),
    "SmaI":    ("CCCGGG", 3), "KpnI":   ("GGTACC", 5), "XbaI":    ("TCTAGA", 1),
    "SpeI":    ("ACTAGT", 1), "NheI":   ("GCTAGC", 1), "SacI":    ("GAGCTC", 5),
    "SbfI":    ("CCTGCAGG", 6), "BglII": ("AGATCT", 1), "NcoI":   ("CCATGG", 1),
    "NdeI":    ("CATATG", 2), "NotI":   ("GCGGCCGC", 2), "EagI":  ("CGGCCG", 1),
    "MluI":    ("ACGCGT", 1), "AatII":  ("GACGTC", 5), "AgeI":    ("ACCGGT", 1),
    "SphI":    ("GCATGC", 5), "AscI":   ("GGCGCGCC", 2), "PacI":  ("TTAATTAA", 5),
    "SwaI":    ("ATTTAAAT", 4), "EcoRV": ("GATATC", 3), "ClaI":   ("ATCGAT", 2),
    "PvuII":   ("CAGCTG", 3), "StuI":   ("AGGCCT", 3), "BssHII":  ("GCGCGC", 1),
    "AfeI":    ("AGCGCT", 3), "MscI":   ("TTAATTAA", 3), "FseI":  ("GGCCGGCC", 6),
}
DEFAULT_ENZYMES = ["EcoRI", "BamHI", "HindIII", "XhoI", "SalI", "PstI", "KpnI",
                   "SmaI", "XbaI", "SpeI", "NheI", "SacI", "BglII", "NcoI", "NdeI",
                   "NotI", "EagI", "MluI", "AatII", "SbfI", "AgeI", "SphI",
                   "AscI", "PacI", "SwaI", "EcoRV"]
COMP = str.maketrans("ACGTacgtRYSWKMBDHVN", "TGCAtgcaYRSWMKVHDBN")


def revcomp(s):
    return s.translate(COMP)[::-1]


# ---------------------------------------------------------------- GenBank parse
QUAL_RE = re.compile(r"/(\w+)=(\"[^\"]*\"|[^\s/]+)")


def parse_genbank(path):
    name, length, topology = "sequence", 0, "linear"
    feats = []
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    in_features = False
    cur = None
    qual_buf = ""
    for ln in lines:
        if ln.startswith("LOCUS"):
            parts = ln.split()
            name = parts[1]
            length = int(parts[2])
            topology = "circular" if "circular" in ln else "linear"
        elif ln.startswith("FEATURES"):
            in_features = True
        elif in_features and ln.startswith("ORIGIN"):
            if cur:
                feats.append(cur)
            break
        elif in_features:
            indent = len(ln) - len(ln.lstrip(" "))
            if indent == 5 and ln.lstrip():  # feature key line (qualifiers are indented 21)
                if cur:
                    feats.append(cur)
                key = ln[5:21].strip()
                loc = ln[21:].strip()
                cur = {"key": key, "loc": loc, "quals": []}
            elif cur is not None:
                stripped = ln.strip()
                if stripped.startswith("/"):
                    if qual_buf:
                        cur["quals"].append(qual_buf)
                    qual_buf = stripped
                elif qual_buf:
                    qual_buf += " " + stripped
            if cur and qual_buf and not ln.startswith("                     "):
                cur["quals"].append(qual_buf)
                qual_buf = ""
    return name, length, topology, feats


def feature_range(loc):
    """min..max span of a location; (start, end, complement) 1-based inclusive."""
    comp = "complement" in loc.split(")")[0] or loc.startswith("complement")
    nums = [int(n) for n in re.findall(r"\d+", loc)]
    if not nums:
        return None
    return min(nums), max(nums), comp


def feat_name(feat):
    q = dict()
    for qual in feat["quals"]:
        m = QUAL_RE.match(qual)
        if m:
            q[m.group(1)] = m.group(2).strip('"')
    return q.get("label") or q.get("gene") or q.get("product") or feat["key"], q


def feat_color(name, key):
    for cand in (name, key):
        if cand in theme.MAPPING:
            return theme.MAPPING[cand]
        low = cand.lower()
        for k, v in theme.MAPPING.items():
            if k.lower() == low:
                return v
    return "#AAAAAA"


# ---------------------------------------------------------------- enzymes
def find_sites(seq, enzymes, max_cuts):
    """Return sorted [(pos0, name)] of unique cut positions (0-based, top strand)."""
    seq_u = seq.upper()
    wrapped = seq_u + seq_u[:16]
    hits = []
    for enz in enzymes:
        site, off = ENZYMES[enz]
        pat = site.upper()
        positions = set()
        start = 0
        while True:
            i = wrapped.find(pat, start)
            if i < 0:
                break
            positions.add(i + off if i + off < len(seq_u) else i + off - len(seq_u))
            start = i + 1
        rpat = revcomp(pat)
        start = 0
        while True:
            i = wrapped.find(rpat, start)
            if i < 0:
                break
            positions.add(i + off if i + off < len(seq_u) else i + off - len(seq_u))
            start = i + 1
        if 0 < len(positions) <= max_cuts:
            hits.extend((p, enz) for p in positions)
    hits.sort()
    merged = []
    for p, name in hits:
        if merged and abs(merged[-1][0] - p) <= 2:
            merged[-1] = (merged[-1][0], merged[-1][1] + "·" + name)
        else:
            merged.append((p, name))
    return merged


# ---------------------------------------------------------------- SVG helpers
def polar(r, ang_deg):
    a = math.radians(ang_deg)
    return CX + r * math.sin(a), CY - r * math.cos(a)


def pos_angle(p, length):
    return (p - 1) * 360.0 / max(length, 1)


def arc_band(a0, a1, r_out, r_in):
    """Filled annular sector path from a0 to a1 (degrees, a1>a0)."""
    large = 1 if (a1 - a0) > 180 else 0
    x0, y0 = polar(r_out, a0)
    x1, y1 = polar(r_out, a1)
    x2, y2 = polar(r_in, a1)
    x3, y3 = polar(r_in, a0)
    return (f"M {x0:.1f} {y0:.1f} A {r_out} {r_out} 0 {large} 1 {x1:.1f} {y1:.1f} "
            f"L {x2:.1f} {y2:.1f} A {r_in} {r_in} 0 {large} 0 {x3:.1f} {y3:.1f} Z")


def wedge(tip_ang, r_out, r_in, direction):
    """Triangle overlapping the block end, pointing along `direction` (+1 cw)."""
    size = 6.0
    tipx, tipy = polar((r_out + r_in) / 2, tip_ang + direction * size)
    b0x, b0y = polar(r_out + 1.5, tip_ang - direction * 1.5)
    b1x, b1y = polar(r_in - 1.5, tip_ang - direction * 1.5)
    return f"{tipx:.1f},{tipy:.1f} {b0x:.1f},{b0y:.1f} {b1x:.1f},{b1y:.1f}"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def assign_lanes(items, base_r, char_px=5.0):
    """items: [(ang, text)] sorted by ang -> {i: lane}. Stagger by angular occupancy."""
    lanes = []  # last (ang, text_len) per lane
    out = {}
    for i, (ang, text) in enumerate(items):
        placed = False
        for lane in range(len(lanes) + 1):
            if lane == len(lanes):
                lanes.append((-999.0, 0))
            last_ang, last_len = lanes[lane]
            span = max(len(text), last_len) * char_px / (base_r * math.pi / 180)
            if abs(ang - last_ang) >= span + 2:
                lanes[lane] = (ang, len(text))
                out[i] = lane
                placed = True
                break
        if not placed:
            lanes.append((ang, len(text)))
            out[i] = len(lanes) - 1
    return out


def stack_lanes(spans):
    """spans: [(s, e)] 1-based inclusive. Greedy interval scheduling -> lane index."""
    lanes = []  # last end per lane
    out = []
    for s, e in spans:
        placed = False
        for li, last in enumerate(lanes):
            if s > last + 1:
                lanes[li] = e
                out.append(li)
                placed = True
                break
        if not placed:
            lanes.append(e)
            out.append(len(lanes) - 1)
    return out


# ---------------------------------------------------------------- render
def render_svg(name, length, topology, feats, sites, show_coords):
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="1240" '
        f'viewBox="0 0 1240 1240" font-family="Segoe UI, Arial, sans-serif">',
        '<rect width="1240" height="1240" fill="white"/>',
    ]

    # --- features: interval-overlap lane stacking on top of the backbone ---
    drawn = []
    for f in feats:
        rng = feature_range(f["loc"])
        if not rng:
            continue
        s, e, comp = rng
        s, e = max(s, 1), min(e, length)
        label, _ = feat_name(f)
        drawn.append({"s": s, "e": e, "comp": comp, "key": f["key"], "name": label,
                      "color": feat_color(label, f["key"])})
    lanes_of = stack_lanes([(d["s"], d["e"]) for d in drawn]) if drawn else []
    n_lanes = (max(lanes_of) + 1) if lanes_of else 1

    full_span = [d for d in drawn if d["e"] - d["s"] > 0.98 * length]
    blocks = [d for d in drawn if d not in full_span]

    # backbone circle (under everything)
    parts.append(f'<circle cx="{CX}" cy="{CY}" r="{R_BACKBONE}" fill="none" '
                 f'stroke="#2B4B9B" stroke-width="{BACKBONE_W}"/>')

    # full-span features (e.g. source) as thin rings outside the block area
    r_full = R_BACKBONE + n_lanes * BAND_H + 14
    for d in full_span:
        parts.append(f'<circle cx="{CX}" cy="{CY}" r="{r_full}" fill="none" '
                     f'stroke="{d["color"]}" stroke-width="6" opacity="0.85"/>')

    # block bands per lane
    for d, lane in zip(drawn, lanes_of):
        if d in full_span:
            continue
        r_out = R_BACKBONE + (lane + 1) * BAND_H - 2
        r_in = R_BACKBONE + lane * BAND_H + 2
        a0, a1 = pos_angle(d["s"], length), pos_angle(d["e"] + 1, length)
        if a1 - a0 < 0.4:
            a1 = a0 + 0.4
        if a1 - a0 > 359.2:
            a1 = a0 + 359.2
        gap = 0.15
        d_path = arc_band(a0 + gap, a1 - gap, r_out, r_in)
        parts.append(f'<path d="{d_path}" fill="{d["color"]}" stroke="{d["color"]}" '
                     f'stroke-width="3" stroke-linejoin="round"/>')
        # direction arrowhead (Geneious: arrow at 5' end of the feature)
        tip = a1 if not d["comp"] else a0
        direction = 1 if not d["comp"] else -1
        pts = wedge(tip, r_out, r_in, direction)
        parts.append(f'<polygon points="{pts}" fill="{d["color"]}" stroke="{d["color"]}" '
                     f'stroke-width="2" stroke-linejoin="round"/>')

    # --- feature labels outside, lane-staggered ---
    r_label_base = R_BACKBONE + n_lanes * BAND_H + (18 if not full_span else 34)
    items = []
    for d in drawn:
        if d in full_span:
            continue
        ang = pos_angle((d["s"] + d["e"]) / 2 + 1, length)
        text = d["name"] + (f" ({d['s']}..{d['e']})" if show_coords else "")
        items.append((ang, text))
    items.sort()
    lane_map = assign_lanes(items, r_label_base)
    for k, (ang, text) in enumerate(items):
        r_lab = r_label_base + 34 + lane_map[k] * 26
        x0, y0 = polar(R_BACKBONE + n_lanes * BAND_H - 4, ang)
        x1, y1 = polar(r_lab - 8, ang)
        x2, y2 = polar(r_lab, ang)
        anchor = "start" if math.sin(math.radians(ang)) >= 0 else "end"
        dx = 4 if anchor == "start" else -4
        parts.append(
            f'<polyline points="{x0:.1f},{y0:.1f} {x1:.1f},{y1:.1f} {x2:.1f},{y2:.1f}" '
            f'fill="none" stroke="#9aa5b1" stroke-width="0.9"/>'
            f'<text x="{x2 + dx:.1f}" y="{y2 + 4:.1f}" font-size="15" text-anchor="{anchor}" '
            f'fill="#1a1a1a">{esc(text)}</text>')
    for d in full_span:
        ang = 0
        x0, y0 = polar(r_full, ang)
        x1, y1 = polar(r_full + 26, ang)
        parts.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
                     f'stroke="#9aa5b1" stroke-width="0.9"/>'
                     f'<text x="{x1 + 4:.1f}" y="{y1 + 4:.1f}" font-size="15" fill="#1a1a1a">'
                     f'{esc(d["name"])}</text>')

    # --- restriction sites inside as "Name (position)" chips ---
    site_items = sorted((pos_angle(p + 1, length), f"{nm} ({p + 1:,})") for p, nm in sites)
    r_site = R_BACKBONE - 56
    lane_map_s = assign_lanes(site_items, r_site, char_px=7.0)
    for k, (ang, text) in enumerate(site_items):
        lane = lane_map_s[k]
        r_lab = r_site - 26 - lane * 26
        x0, y0 = polar(R_BACKBONE - BACKBONE_W / 2 - 2, ang)
        x1, y1 = polar(r_lab + 14, ang)
        x2, y2 = polar(r_lab, ang)
        anchor = "start" if math.sin(math.radians(ang)) >= 0 else "end"
        tw = len(text) * 7.2
        rx = x2 + (2 if anchor == "start" else -2 - tw)
        ry = y2 - 11
        parts.append(
            f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
            f'stroke="#8aa2c8" stroke-width="0.9"/>'
            f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{tw + 10:.1f}" height="22" rx="7" '
            f'fill="#dbe7fb" opacity="0.9"/>'
            f'<text x="{x2 + (7 if anchor == "start" else -7):.1f}" y="{y2 + 4:.1f}" '
            f'font-size="13.5" font-weight="600" text-anchor="{anchor}" '
            f'fill="#2B4B9B">{esc(text)}</text>')

    # --- center info + bp ticks ---
    parts.append(f'<text x="{CX}" y="{CY - 14}" font-size="26" font-weight="700" '
                 f'text-anchor="middle" fill="#111111">{esc(name)}</text>')
    parts.append(f'<text x="{CX}" y="{CY + 16}" font-size="17" text-anchor="middle" '
                 f'fill="#444444">{length:,} bp · {topology}</text>')
    r_tick = R_BACKBONE + n_lanes * BAND_H + (2 if not full_span else 0)
    for i in range(12):
        p = int(i * length / 12) + 1
        ang = pos_angle(p, length)
        xt, yt = polar(r_tick, ang)
        parts.append(f'<text x="{xt:.1f}" y="{yt + 4:.1f}" font-size="12" text-anchor="middle" '
                     f'fill="#888888">{p:,}</text>')

    parts.append("</svg>")
    return "\n".join(parts)


def make_png(svg_path, png_path):
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    edge = next((c for c in candidates if os.path.exists(c)), None)
    if not edge:
        return False
    svg_path = os.path.abspath(svg_path)
    png_path = os.path.abspath(png_path)
    url = "file:///" + svg_path.replace("\\", "/")
    try:
        subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-first-run",
                        "--user-data-dir=" + os.path.join(os.environ.get("TEMP", "."),
                                                          f"edge_map_{os.getpid()}"),
                        "--default-background-color=FFFFFF",
                        f"--screenshot={png_path}", "--window-size=1240,1240", url],
                       capture_output=True, timeout=90)
        return os.path.exists(png_path)
    except Exception:
        return False


def load_enzymes(spec):
    """--enzymes value -> (canonical names, unknown inputs, source description).
    Accepts a txt file path (one enzyme per line; '#' comments, blank lines and
    commas within lines are tolerated) or a comma-separated list. Case-insensitive."""
    if os.path.isfile(spec):
        items = []
        for line in open(spec, encoding="utf-8-sig"):
            line = line.strip()
            if line and not line.startswith("#"):
                items.extend(p.strip() for p in line.split(","))
        source = f"file {os.path.abspath(spec)}"
    else:
        items = [p.strip() for p in spec.split(",")]
        source = "inline list"
    canon = {name.lower(): name for name in ENZYMES}
    names, unknown = [], []
    for item in items:
        if not item:
            continue
        name = canon.get(item.lower())
        if name and name not in names:
            names.append(name)
        elif not name:
            unknown.append(item)
    return names, unknown, source


def main():
    ap = argparse.ArgumentParser(description="Geneious-style plasmid map from GenBank (headless)")
    ap.add_argument("input")
    ap.add_argument("-o", "--out", help="output .svg path")
    ap.add_argument("--enzymes", metavar="LIST|FILE",
                    help="comma-separated enzyme names, or a txt file with one "
                         "enzyme per line (default: common cloning set)")
    ap.add_argument("--max-cuts", type=int, default=6, help="hide enzymes cutting more than N times")
    ap.add_argument("--coords", action="store_true", help="append (start..end) to feature labels")
    ap.add_argument("--no-png", action="store_true", help="skip PNG preview")
    args = ap.parse_args()

    name, length, topology, feats = parse_genbank(args.input)
    # sequence = everything between ORIGIN and //
    seq_lines, in_origin = [], False
    for l in open(args.input, encoding="utf-8", errors="replace"):
        if l.startswith("ORIGIN"):
            in_origin = True
        elif l.startswith("//"):
            break
        elif in_origin:
            seq_lines.append(l)
    seq = "".join(re.sub(r"[^A-Za-z]", "", l) for l in seq_lines)

    if args.enzymes:
        enzymes, unknown, src = load_enzymes(args.enzymes)
        print(f"enzyme list: {len(enzymes)} enzymes from {src}")
    else:
        enzymes = list(DEFAULT_ENZYMES)
        unknown = []
    if unknown:
        print(f"warning: unknown enzymes ignored: {unknown}", file=sys.stderr)
    sites = find_sites(seq, enzymes, args.max_cuts)

    out = args.out or os.path.splitext(args.input)[0] + "_map.svg"
    svg = render_svg(name, length, topology, feats, sites, args.coords)
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"{out}: {len(feats)} features, {len(sites)} restriction sites "
          f"({len(enzymes)} enzymes, max-cuts={args.max_cuts})")

    if not args.no_png:
        png = os.path.splitext(out)[0] + ".png"
        if make_png(out, png):
            print(f"{png}: PNG preview")
        else:
            print("PNG preview skipped (Edge not found)", file=sys.stderr)


if __name__ == "__main__":
    main()
