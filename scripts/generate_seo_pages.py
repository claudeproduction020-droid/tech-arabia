#!/usr/bin/env python3
"""Generate crawlable, server-rendered HTML pages for published Tech Arabia news."""
import html
import json
import re
from pathlib import Path
from urllib.parse import quote
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://tech-arabia-3gd.pages.dev"
NEWS_FILE = ROOT / "news.json"
SITEMAP_FILE = ROOT / "sitemap.xml"
OUTPUT = ROOT / "news-pages"


def esc(value):
    return html.escape(str(value or ""), quote=True)


def clean_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def render(item):
    ident = str(item.get("id", "")).strip()
    if not ident or not re.fullmatch(r"[A-Za-z0-9_-]+", ident):
        raise ValueError(f"Unsafe or missing news id: {ident!r}")
    url = f"{BASE}/news-pages/{quote(ident, safe='')}/"
    title = clean_text(item.get("title")) or "خبر تقني"
    summary = clean_text(item.get("summary")) or title
    content = str(item.get("content") or "").replace("\\n", "\n").strip()
    category = clean_text(item.get("category")) or "تقنية"
    date = clean_text(item.get("publishedAt") or item.get("date"))
    source = clean_text(item.get("sourceName")) or "المصدر الأصلي"
    source_url = str(item.get("sourceUrl") or "").strip()
    image = str(item.get("imageUrl") or "").strip()
    if not image.startswith("https://"):
        image = f"{BASE}/assets/hero-ai.jpg"
    alt = clean_text(item.get("imageAlt")) or title
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", content) if p.strip()]
    body = "\n".join(f"<p>{esc(p)}</p>" for p in paragraphs)
    source_link = f'<a href="{esc(source_url)}" rel="nofollow noopener" target="_blank">{esc(source)}</a>' if source_url.startswith("https://") else esc(source)
    schema = {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": title,
        "description": summary[:300],
        "image": [image],
        "datePublished": date or None,
        "dateModified": clean_text(item.get("updatedAt") or date) or None,
        "inLanguage": "ar",
        "articleSection": category,
        "author": {"@type": "Organization", "name": "تكنولوجيا"},
        "publisher": {"@type": "Organization", "name": "تكنولوجيا", "url": f"{BASE}/"},
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
    }
    schema = {k: v for k, v in schema.items() if v is not None}
    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | تكنولوجيا</title>
<meta name="description" content="{esc(summary[:300])}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="تكنولوجيا">
<meta property="og:title" content="{esc(title)} | تكنولوجيا">
<meta property="og:description" content="{esc(summary[:300])}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{esc(image)}">
<meta property="og:image:alt" content="{esc(alt)}">
<meta property="og:locale" content="ar_AR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)} | تكنولوجيا">
<meta name="twitter:description" content="{esc(summary[:300])}">
<meta name="twitter:image" content="{esc(image)}">
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False).replace("</", "<\\/")}</script>
<style>
:root{{color-scheme:dark;background:#0b1220;color:#f3f6fb;font-family:system-ui,Tahoma,Arial,sans-serif}}
*{{box-sizing:border-box}}body{{margin:0;line-height:1.9}}header,footer{{background:#111c2d;padding:18px 4%;border-bottom:1px solid #26364e}}header a{{color:#fff;font-weight:800;text-decoration:none;font-size:22px}}main{{width:min(850px,94%);margin:28px auto 55px}}.back{{color:#80b8ff;text-decoration:none}}article{{margin-top:20px;padding:clamp(20px,5vw,42px);border:1px solid #293b54;border-radius:18px;background:#111c2d}}.category{{color:#80b8ff;font-weight:700}}h1{{font-size:clamp(26px,5vw,40px);line-height:1.45}}.date{{color:#9eacbf;font-size:13px}}.summary{{font-size:20px;color:#c5d2e2;border-bottom:1px solid #293b54;padding-bottom:20px}}img{{display:block;width:100%;height:auto;max-height:480px;object-fit:contain;border-radius:12px;margin:20px 0}}.body{{font-size:18px;line-height:2.05}}.source{{background:#17263a;border-right:3px solid #398bff;padding:15px;margin-top:28px;overflow-wrap:anywhere}}.source a{{color:#8fc2ff}}footer{{color:#b9c7d8;border:0}}
</style>
</head>
<body>
<header><a href="{BASE}/">تكنولوجيا</a></header>
<main><a class="back" href="{BASE}/news.html">← العودة إلى الأخبار</a>
<article>
<div class="category">{esc(category)}</div>
<h1>{esc(title)}</h1>
<div class="date">{esc(date)}</div>
<p class="summary">{esc(summary)}</p>
<img src="{esc(image)}" alt="{esc(alt)}" loading="eager">
<div class="body">{body}</div>
<div class="source"><strong>المصدر الأصلي:</strong> {source_link}</div>
</article></main>
<footer>تكنولوجيا — أخبار التقنية والذكاء الاصطناعي باللغة العربية.</footer>
</body></html>
"""


def main():
    items = json.loads(NEWS_FILE.read_text(encoding="utf-8"))
    published = [x for x in items if x.get("published") is True]
    ids = set()
    for item in published:
        ident = str(item.get("id", "")).strip()
        if ident in ids:
            raise ValueError(f"Duplicate published news id: {ident}")
        ids.add(ident)
        target = OUTPUT / ident / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(item), encoding="utf-8")

    tree = ET.parse(SITEMAP_FILE)
    root = tree.getroot()
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    # Keep static/non-article URLs, but remove both legacy query-string article
    # URLs and previously generated static article URLs before rebuilding the
    # article section. This prevents sitemap growth and duplicate URLs on every
    # scheduled collection/publication run.
    for node in list(root.findall("sm:url", ns)):
        loc = node.find("sm:loc", ns)
        url = (loc.text or "").strip() if loc is not None else ""
        if "/news-article.html?id=" in url or "/news-pages/" in url:
            root.remove(node)

    # Deduplicate any remaining static URLs while preserving their first entry.
    seen_static_urls = set()
    for node in list(root.findall("sm:url", ns)):
        loc = node.find("sm:loc", ns)
        url = (loc.text or "").strip() if loc is not None else ""
        if url and url in seen_static_urls:
            root.remove(node)
        elif url:
            seen_static_urls.add(url)
    for item in published:
        ident = str(item["id"])
        node = ET.SubElement(root, f"{{{ns['sm']}}}url")
        ET.SubElement(node, f"{{{ns['sm']}}}loc").text = f"{BASE}/news-pages/{quote(ident, safe='')}/"
        date = clean_text(item.get("updatedAt") or item.get("publishedAt") or item.get("date"))[:10]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            ET.SubElement(node, f"{{{ns['sm']}}}lastmod").text = date
        ET.SubElement(node, f"{{{ns['sm']}}}changefreq").text = "yearly" if ident.startswith("archive-") else "weekly"
        ET.SubElement(node, f"{{{ns['sm']}}}priority").text = "0.5" if ident.startswith("archive-") else "0.8"
    ET.register_namespace("", ns["sm"])
    ET.indent(tree, space="  ")
    SITEMAP_FILE.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True))
    print(f"Generated {len(published)} static article pages and updated sitemap.")


if __name__ == "__main__":
    main()
