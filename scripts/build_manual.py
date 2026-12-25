#!/usr/bin/env python
"""Build the offline manual/ directory inside the project (copied to portable root).

Sources:
  sources/ugene-docs/                    — official UGENE documentation (Hugo content)
  sources/OpenCloning/docs/docs/         — OpenCloning MkDocs documentation (+ assets)
  sources/OpenCloning/README.md + packages READMEs
  config/portable/{CUSTOMIZATION_MANUAL,RELEASE_NOTES,README-Portable}.md
  skill/{vector-design,plasmid-map}/SKILL.md

Output:
  manual/index.html                      — unified portal with client-side title search
  manual/UGENE/...                       — all UGENE manual pages (text + images)
  manual/OpenCloning/...                 — all OpenCloning docs pages (+ extras)
  manual/customizations/...              — customizations & release docs
  manual/search-index.js, style.css

Usage: runtime/python/python.exe scripts/build_manual.py
"""

from __future__ import annotations

import html
import posixpath
import re
import shutil
import sys
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "manual"
UGENE_SRC = ROOT / "sources" / "ugene-docs"
UGENE_CONTENT = UGENE_SRC / "content"
UGENE_STATIC = UGENE_SRC / "static"
OC_SRC = ROOT / "sources" / "OpenCloning" / "docs" / "docs"
OC_ASSETS = OC_SRC / "assets"
OC_ROOT = ROOT / "sources" / "OpenCloning"

PAGE_TEMPLATE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · {site}</title>
<link rel="stylesheet" href="{prefix}style.css">
</head><body>
<header class="topbar">
  <a class="brand" href="{prefix}index.html">UGENE × OpenCloning 离线手册</a>
  <nav>
    <a href="{prefix}index.html">手册首页</a>
    <a href="{prefix}index.html#ugene">UGENE 手册</a>
    <a href="{prefix}index.html#opencloning">OpenCloning 文档</a>
    <a href="{prefix}index.html#custom">修改说明</a>
  </nav>
</header>
<main class="content">{h1}{body}</main>
<footer class="footer">{site}</footer>
</body></html>
"""

CSS = """*{box-sizing:border-box}body{margin:0;font-family:-apple-system,'Segoe UI','Microsoft YaHei',Arial,sans-serif;color:#1f2937;background:#fff;line-height:1.65}
.topbar{position:sticky;top:0;z-index:10;display:flex;flex-wrap:wrap;gap:12px;align-items:center;padding:10px 20px;background:#1e3a5f;color:#fff}
.topbar .brand{color:#fff;font-weight:700;text-decoration:none;margin-right:16px}
.topbar nav a{color:#dbeafe;text-decoration:none;margin-right:14px;font-size:14px}
.topbar nav a:hover{color:#fff;text-decoration:underline}
.content{max-width:1000px;margin:0 auto;padding:24px 28px 60px}
.content h1{font-size:28px;margin-top:10px}.content h2{font-size:22px;border-bottom:1px solid #e5e7eb;padding-bottom:4px}.content h3{font-size:18px}
.content img{max-width:100%;height:auto;border:1px solid #e5e7eb;border-radius:4px}
.content table{border-collapse:collapse;margin:12px 0;width:100%}.content th,.content td{border:1px solid #d1d5db;padding:6px 10px;text-align:left;vertical-align:top}.content th{background:#f3f4f6}
.content pre{background:#f3f4f6;padding:12px;border-radius:6px;overflow:auto}.content code{background:#f3f4f6;padding:1px 4px;border-radius:3px;font-size:0.92em;font-family:Consolas,'Courier New',monospace}
.content pre code{background:none;padding:0}
.content blockquote{margin:12px 0;padding:6px 14px;border-left:4px solid #93c5fd;background:#f8fafc;color:#374151}
.footer{max-width:1000px;margin:0 auto;padding:12px 28px 28px;color:#6b7280;font-size:12px;border-top:1px solid #e5e7eb}
.hero{background:#eff6ff;border:1px solid #bfdbfe;border-radius:10px;padding:18px 22px;margin-bottom:22px}
.hero h1{margin:0 0 6px;font-size:26px}.hero p{margin:4px 0;color:#374151}
.searchbox{width:100%;padding:10px 12px;font-size:16px;border:1px solid #9ca3af;border-radius:8px;margin:10px 0 6px}
.search-meta{color:#6b7280;font-size:13px;margin-bottom:14px}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;margin:18px 0}
.card{border:1px solid #e5e7eb;border-radius:10px;padding:16px 18px;background:#fff}
.card h2{margin:0 0 8px;font-size:19px;border:none}.card p{margin:4px 0 8px;color:#4b5563;font-size:14px}
.card a{color:#1d4ed8;text-decoration:none;font-weight:600}.card a:hover{text-decoration:underline}
.card ul{margin:6px 0 0 18px;padding:0;font-size:14px}.card li{margin:2px 0}
#results{list-style:none;padding:0;margin:8px 0 20px}#results li{padding:7px 10px;border-bottom:1px solid #f3f4f6;font-size:14px}
#results a{color:#1d4ed8;text-decoration:none}#results a:hover{text-decoration:underline}#results .cat{color:#6b7280;font-size:12px;margin-left:8px}
.badge{display:inline-block;background:#e0e7ff;color:#3730a3;border-radius:999px;padding:1px 8px;font-size:12px;margin-left:6px}
"""

MD_EXTENSIONS = ["extra", "toc", "sane_lists"]
LINK_RE = re.compile(r"(!?\[[^\]]*\]\()([^)\s]+)(\))")
HTML_ATTR_RE = re.compile(r'(\b(?:href|src)=["\'])(/[^"\']+)(["\'])')

SEARCH_ENTRIES: list[dict] = []
BROKEN: list[tuple[str, str]] = []


def render_markdown(text: str) -> str:
    md = markdown.Markdown(extensions=MD_EXTENSIONS)
    return md.convert(text)


def split_front_matter(text: str) -> tuple[dict, str]:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            try:
                meta = yaml.safe_load(parts[1]) or {}
            except Exception:
                meta = {}
            return (meta if isinstance(meta, dict) else {}), parts[2].lstrip("\n")
    return {}, text


def first_heading(body: str, fallback: str) -> str:
    m = re.search(r"<h1[^>]*>(.*?)</h1>", body, flags=re.I | re.S)
    if m:
        return re.sub(r"<[^>]+>", "", m.group(1)).strip()
    return fallback


def write_page(out_rel: Path, raw_md: str, source_label: str) -> tuple[str, str]:
    meta, body_md = split_front_matter(raw_md)
    title = str(meta.get("title") or "").strip()
    prefix = "../" * len(out_rel.parent.parts) if out_rel.parent.parts else ""
    body_html = render_markdown(body_md)
    if not title:
        title = first_heading(body_html, out_rel.parent.name or "Index")
    h1 = "" if re.search(r"<h1[\s>]", body_html, flags=re.I) else f"<h1>{html.escape(title)}</h1>\n"
    page = PAGE_TEMPLATE.format(
        title=html.escape(title),
        site="UGENE × OpenCloning 离线手册",
        prefix=prefix,
        h1=h1,
        body=body_html,
    )
    target = OUT / out_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")
    return title, out_rel.as_posix()


def rel_url(target: Path, page_out: Path) -> str:
    """Relative URL from page_out's directory to target (both project-relative)."""
    start = page_out.parent.as_posix()
    if start == ".":
        start = ""
    return posixpath.relpath(target.as_posix(), start or ".")


def build_ugene() -> int:
    if not UGENE_CONTENT.is_dir():
        print("UGENE docs source missing:", UGENE_CONTENT, file=sys.stderr)
        return 0
    # Copy static assets (images, ugene-help-page, ...)
    if UGENE_STATIC.is_dir():
        for item in UGENE_STATIC.iterdir():
            dst = OUT / "UGENE" / item.name
            if item.is_dir():
                shutil.copytree(item, dst, dirs_exist_ok=True)
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, dst)

    pages: list[tuple[Path, Path]] = []
    page_map: dict[tuple[str, ...], Path] = {}
    for md in sorted(UGENE_CONTENT.rglob("*.md")):
        rel = md.relative_to(UGENE_CONTENT)
        parts = list(rel.with_suffix("").parts)
        if parts and parts[-1] == "_index":
            parts = parts[:-1]
        out_dir = Path("UGENE", *parts) if parts else Path("UGENE")
        out_rel = out_dir / "index.html"
        pages.append((md, out_rel))
        page_map[tuple(parts)] = out_rel

    def resolve(url: str, md: Path, out_rel: Path) -> str:
        if not url or url.startswith("#"):
            return url
        if re.match(r"^(https?:|mailto:|tel:|data:|javascript:)", url, re.I):
            if url.startswith("https://ugene.net/docs/"):
                path = url[len("https://ugene.net/docs/"):]
                frag = ""
                if "#" in path:
                    path, frag = path.split("#", 1)
                    frag = "#" + frag
                key = tuple(p for p in path.strip("/").split("/") if p)
                if key in page_map:
                    return rel_url(page_map[key], out_rel) + frag
            return url
        path, _, frag = url.partition("#")
        frag = ("#" + frag) if frag else ""
        if not path:
            return url
        clean = path.lstrip("/")
        if clean.startswith("docs/"):
            clean = clean[len("docs/"):]
        # Try static asset first
        static_cand = UGENE_STATIC / clean
        if static_cand.is_file():
            return rel_url(Path("UGENE") / clean, out_rel) + frag
        # Try relative asset from markdown dir
        if not path.startswith("/"):
            rel_cand = (md.parent / path).resolve()
            try:
                r = rel_cand.relative_to(UGENE_CONTENT.resolve())
                if (UGENE_STATIC / r.as_posix()).is_file():
                    return rel_url(Path("UGENE") / r.as_posix(), out_rel) + frag
            except ValueError:
                pass
            if rel_cand.suffix == ".md" and rel_cand.is_file():
                try:
                    parts = list(rel_cand.relative_to(UGENE_CONTENT.resolve()).with_suffix("").parts)
                    if parts and parts[-1] == "_index":
                        parts = parts[:-1]
                    key = tuple(parts)
                    if key in page_map:
                        return rel_url(page_map[key], out_rel) + frag
                except ValueError:
                    pass
        # Relative doc link: first resolve in URL space (Hugo directory URLs), then in source space
        if not path.startswith("/"):
            url_dir = out_rel.parent.as_posix()
            if url_dir.startswith("UGENE"):
                url_dir = url_dir[len("UGENE"):].strip("/")
            norm_url = posixpath.normpath(posixpath.join(url_dir, clean))
            url_parts = [p for p in norm_url.strip("/").split("/") if p and p not in (".", "..")]
            if url_parts and url_parts[-1].endswith(".md"):
                url_parts[-1] = url_parts[-1][:-3]
            for key in (tuple(url_parts), tuple(url_parts + ["index"])):
                if key in page_map:
                    return rel_url(page_map[key], out_rel) + frag
            md_rel_dir = md.relative_to(UGENE_CONTENT).parent.as_posix()
            norm = posixpath.normpath(posixpath.join(md_rel_dir, clean))
            rel_parts = [p for p in norm.strip("/").split("/") if p and p not in (".", "..")]
            if rel_parts and rel_parts[-1].endswith(".md"):
                rel_parts[-1] = rel_parts[-1][:-3]
            for key in (tuple(rel_parts), tuple(rel_parts + ["index"])):
                if key in page_map:
                    return rel_url(page_map[key], out_rel) + frag
        # Doc page path
        parts = [p for p in clean.strip("/").split("/") if p]
        if parts and parts[-1].endswith(".md"):
            parts[-1] = parts[-1][:-3]
        # try with/without /index
        for key in (tuple(parts), tuple(parts + ["index"])):
            if key in page_map:
                return rel_url(page_map[key], out_rel) + frag
        BROKEN.append((out_rel.as_posix(), url))
        return url

    def rewrite(md: Path, out_rel: Path, text: str) -> str:
        def repl_md(m):
            return m.group(1) + resolve(m.group(2), md, out_rel) + m.group(3)

        def repl_html(m):
            return m.group(1) + resolve(m.group(2), md, out_rel) + m.group(3)

        text = LINK_RE.sub(repl_md, text)
        text = HTML_ATTR_RE.sub(repl_html, text)
        return text

    count = 0
    for md, out_rel in pages:
        raw = md.read_text(encoding="utf-8", errors="replace")
        meta, body = split_front_matter(raw)
        body = rewrite(md, out_rel, body)
        rebuilt = "---\n" + yaml.safe_dump(meta, allow_unicode=True) + "---\n" + body if meta else body
        title, url = write_page(out_rel, rebuilt, "UGENE 手册")
        SEARCH_ENTRIES.append({"t": title, "u": url, "c": "UGENE 手册"})
        count += 1
    return count


def build_opencloning() -> int:
    if not OC_SRC.is_dir():
        print("OpenCloning docs source missing:", OC_SRC, file=sys.stderr)
        return 0
    if OC_ASSETS.is_dir():
        shutil.copytree(OC_ASSETS, OUT / "OpenCloning" / "assets", dirs_exist_ok=True)

    pages: list[tuple[Path, Path]] = []
    for md in sorted(OC_SRC.rglob("*.md")):
        rel = md.relative_to(OC_SRC)
        if rel.parts and rel.parts[0] == "assets":
            continue
        if rel.name == "index.md":
            out_rel = Path("OpenCloning", *rel.with_suffix("").parts[:-1], "index.html")
        else:
            out_rel = Path("OpenCloning", *rel.with_suffix(".html").parts)
        pages.append((md, out_rel))
    page_map = {md.resolve(): out_rel for md, out_rel in pages}

    def resolve(url: str, md: Path, out_rel: Path) -> str:
        if not url or url.startswith("#"):
            return url
        if re.match(r"^(https?:|mailto:|tel:|data:|javascript:)", url, re.I):
            return url
        path, _, frag = url.partition("#")
        frag = ("#" + frag) if frag else ""
        if not path:
            return url
        source_target = ((md.parent / path).resolve() if not path.startswith("/")
                         else (OC_SRC / path.lstrip("/")).resolve())
        if source_target.is_file():
            try:
                rel_t = source_target.relative_to(OC_SRC.resolve())
                if rel_t.suffix == ".md":
                    target_out = Path("OpenCloning", *list(rel_t.with_suffix(".html").parts))
                else:
                    target_out = Path("OpenCloning", *list(rel_t.parts))
                return rel_url(target_out, out_rel) + frag
            except ValueError:
                pass
        BROKEN.append((out_rel.as_posix(), url))
        return url

    def rewrite(md: Path, out_rel: Path, text: str) -> str:
        text = text.replace("{{ config.repo_url }}", "https://github.com/OpenCloning/OpenCloning")
        text = text.replace("{{ config.extra.support_email }}", "manulera14@gmail.com")
        text = text.replace("{{ config.site_name }}", "OpenCloning Documentation")

        def repl_md(m):
            return m.group(1) + resolve(m.group(2), md, out_rel) + m.group(3)

        return LINK_RE.sub(repl_md, text)

    count = 0
    for md, out_rel in pages:
        raw = md.read_text(encoding="utf-8", errors="replace")
        meta, body = split_front_matter(raw)
        body = rewrite(md, out_rel, body)
        title = str(meta.get("title") or "").strip()
        if not title:
            m = re.search(r"^#\s+(.+)$", body, flags=re.M)
            title = m.group(1).strip() if m else out_rel.stem
        body_html = render_markdown(body)
        (OUT / out_rel).parent.mkdir(parents=True, exist_ok=True)
        prefix = "../" * len(out_rel.parent.parts) if out_rel.parent.parts else ""
        h1 = "" if re.search(r"<h1[\s>]", body_html, flags=re.I) else f"<h1>{html.escape(title)}</h1>\n"
        page = PAGE_TEMPLATE.format(title=html.escape(title), site="OpenCloning Documentation (offline)",
                                    prefix=prefix, h1=h1, body=body_html)
        (OUT / out_rel).write_text(page, encoding="utf-8")
        SEARCH_ENTRIES.append({"t": title, "u": out_rel.as_posix(), "c": "OpenCloning 文档"})
        count += 1
    return count


def build_extra_docs() -> int:
    """Customization manual, release notes, portable guide, skills, OpenCloning READMEs."""
    jobs = [
        (ROOT / "config" / "portable" / "CUSTOMIZATION_MANUAL.md", Path("customizations/index.html"), "修改与发布"),
        (ROOT / "config" / "portable" / "RELEASE_NOTES.md", Path("release-notes/index.html"), "修改与发布"),
        (ROOT / "config" / "portable" / "README-Portable.md", Path("portable-guide/index.html"), "修改与发布"),
        (ROOT / "skill" / "vector-design" / "SKILL.md", Path("skills/vector-design.html"), "技能"),
        (ROOT / "skill" / "plasmid-map" / "SKILL.md", Path("skills/plasmid-map.html"), "技能"),
        (OC_ROOT / "README.md", Path("OpenCloning/extras/project-readme.html"), "OpenCloning 附加"),
        (OC_ROOT / "python" / "README.md", Path("OpenCloning/extras/python-backend.html"), "OpenCloning 附加"),
        (OC_ROOT / "python" / "packages" / "opencloning" / "README.md", Path("OpenCloning/extras/opencloning-package.html"), "OpenCloning 附加"),
        (OC_ROOT / "python" / "packages" / "opencloning-mcp" / "README.md", Path("OpenCloning/extras/opencloning-mcp.html"), "OpenCloning 附加"),
        (OC_ROOT / "python" / "packages" / "opencloning-cli" / "README.md", Path("OpenCloning/extras/opencloning-cli.html"), "OpenCloning 附加"),
        (OC_ROOT / "python" / "packages" / "opencloning-db" / "README.md", Path("OpenCloning/extras/opencloning-db.html"), "OpenCloning 附加"),
    ]
    count = 0
    for src, out_rel, cat in jobs:
        if not src.is_file():
            continue
        raw = src.read_text(encoding="utf-8", errors="replace")
        title, url = write_page(out_rel, raw, cat)
        SEARCH_ENTRIES.append({"t": title, "u": url, "c": cat})
        count += 1
    return count


def build_index() -> None:
    import json

    (OUT / "style.css").write_text(CSS, encoding="utf-8")
    ugene_count = sum(1 for e in SEARCH_ENTRIES if e["c"] == "UGENE 手册")
    oc_count = sum(1 for e in SEARCH_ENTRIES if e["c"] == "OpenCloning 文档")
    extra_count = sum(1 for e in SEARCH_ENTRIES if e["c"] == "OpenCloning 附加")
    (OUT / "search-index.js").write_text(
        "window.MANUAL_INDEX = " + json.dumps(SEARCH_ENTRIES, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    index = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>UGENE × OpenCloning 离线手册</title><link rel="stylesheet" href="style.css"></head><body>
<header class="topbar"><a class="brand" href="index.html">UGENE × OpenCloning 离线手册</a></header>
<main class="content">
<div class="hero"><h1>UGENE 53.1 × OpenCloning 3.5.0 · 离线手册</h1>
<p>本手册整合了 UGENE 官方用户手册、OpenCloning 官方文档、本整合包的修改说明与使用指南，离线可读。</p></div>
<input id="q" class="searchbox" placeholder="搜索手册标题…（例如 Gibson、Golden Gate、primers、Gateway、配色）">
<div class="search-meta" id="meta"></div><ul id="results"></ul>
<div class="cols">
  <div class="card" id="custom"><h2>本整合包：修改与发布</h2>
    <p>所有定制改动（Geneious 配色、多窗口、小字体、OpenCloning 整合、技能/MCP、启动器与快捷方式）的完整说明。</p>
    <ul>
      <li><a href="customizations/index.html">全部修改说明（Customization Manual）</a></li>
      <li><a href="release-notes/index.html">Release Notes v1.0.0</a></li>
      <li><a href="portable-guide/index.html">便携包使用指南（README-Portable）</a></li>
      <li><a href="skills/vector-design.html">vector-design 技能说明</a></li>
      <li><a href="skills/plasmid-map.html">plasmid-map 渲染技能说明</a></li>
    </ul></div>
  <div class="card" id="ugene"><h2>UGENE 用户手册 <span class="badge">{ugene_count} 页</span></h2>
    <p>官方 UGENE Documentation（文本与配图离线镜像），涵盖序列编辑、注释、比对、Workflow Designer 等。</p>
    <ul><li><a href="UGENE/index.html">打开 UGENE 用户手册首页</a></li></ul></div>
  <div class="card" id="opencloning"><h2>OpenCloning 文档 <span class="badge">{oc_count} 页</span></h2>
    <p>OpenCloning 官方文档（导入序列、引物设计、各克隆方法、设置等）+ 源码包 README（共 {extra_count} 篇）。</p>
    <ul>
      <li><a href="OpenCloning/index.html">打开 OpenCloning 文档首页</a></li>
      <li><a href="OpenCloning/methods/gibson.html">Gibson Assembly</a> ·
          <a href="OpenCloning/methods/golden_gate.html">Golden Gate</a> ·
          <a href="OpenCloning/methods/gateway.html">Gateway</a> ·
          <a href="OpenCloning/primer_design.html">Primer design</a></li>
      <li><a href="OpenCloning/extras/opencloning-mcp.html">opencloning-mcp README</a></li>
    </ul></div>
</div>
</main>
<footer class="footer">UGENE © UniPro (GPL-2.0) · OpenCloning © Manuel Lera-Ramirez (MIT) · 本整合包为非官方社区修改版</footer>
<script src="search-index.js"></script>
<script>
const input = document.getElementById('q'), list = document.getElementById('results'), meta = document.getElementById('meta');
const idx = (window.MANUAL_INDEX || []);
function run() {{
  const q = input.value.trim().toLowerCase();
  if (!q) {{ list.innerHTML = ''; meta.textContent = '共 ' + idx.length + ' 个页面（标题搜索）'; return; }}
  const hits = idx.filter(e => (e.t + ' ' + e.c).toLowerCase().includes(q)).slice(0, 80);
  meta.textContent = '匹配 ' + hits.length + ' 个（最多显示 80 个）';
  list.innerHTML = hits.map(e => '<li><a href="' + e.u + '">' + e.t.replace(/[&<>]/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;'}})[c]) + '</a><span class="cat">' + e.c + '</span></li>').join('');
}}
input.addEventListener('input', run); run();
</script></body></html>"""
    (OUT / "index.html").write_text(index, encoding="utf-8")


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    n_ug = build_ugene()
    n_oc = build_opencloning()
    n_extra = build_extra_docs()
    build_index()
    print(f"manual built: UGENE={n_ug}, OpenCloning={n_oc}, extras={n_extra}, total entries={len(SEARCH_ENTRIES)}")
    if BROKEN:
        print(f"unresolved internal links: {len(BROKEN)} (first 15 shown)")
        for page, url in BROKEN[:15]:
            print("  ", page, "->", url)
    else:
        print("no unresolved internal links")
    print("output:", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
