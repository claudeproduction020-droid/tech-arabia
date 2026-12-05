#!/usr/bin/env python3
"""Publish only fully prepared, source-grounded, quality-checked Tech Arabia drafts."""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
import xml.etree.ElementTree as ET

QUEUE = Path("pending-news.json")
REVIEW_LOG = Path("review-deletion-log.jsonl")
NEWS = Path("production/news.json")
SITEMAP = Path("production/sitemap.xml")
MAX_PER_RUN = 5
TECH = re.compile(
    r"\b(ai|artificial intelligence|technology|tech|software|hardware|cybersecurity|cyber|cloud|chip|semiconductor|processor|robot|smartphone|internet|telecom|data|privacy|encryption|algorithm|openai|google|nvidia|microsoft|apple|gemini|gpt)\b|"
    r"(تقني|تقنية|تقنيات|تكنولوجيا|الذكاء الاصطناعي|ذكاء اصطناعي|إنفيديا|سيبراني|برمجيات|أجهزة|رقائق|معالج|هاتف|اتصالات|إنترنت|بيانات|خصوصية|تشفير|خوارزمية|منصة رقمية|حوسبة|روبوت|نموذج لغوي)",
    re.I,
)

def parse_date(value):
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None

def main():
    queue = json.loads(QUEUE.read_text(encoding="utf-8"))
    news = json.loads(NEWS.read_text(encoding="utf-8"))
    if not isinstance(queue, list) or not isinstance(news, list):
        raise SystemExit("Queue and production news must both be JSON arrays.")

    known_ids = {str(n.get("id")) for n in news}
    known_urls = {str(n.get("sourceUrl", "")).rstrip("/") for n in news}
    now = datetime.now(timezone.utc)
    published = []
    rejected = 0
    deleted = 0
    review_cutoff = now - timedelta(hours=10)
    retained = []
    for item in queue:
        if item.get("aiStatus") == "needs_editor_review" and item.get("published") is not True:
            flagged_at = parse_date(item.get("reviewFlaggedAt"))
            if flagged_at is None:
                item["reviewFlaggedAt"] = now.isoformat().replace("+00:00", "Z")
                retained.append(item)
            elif flagged_at <= review_cutoff:
                record = {
                    "id": item.get("id", "unknown"),
                    "title": item.get("arabicTitle") or item.get("title") or "",
                    "sourceName": item.get("sourceName") or "",
                    "reason": "needs_editor_review تجاوزت مهلة المراجعة البالغة 10 ساعات",
                    "reviewFlaggedAt": item.get("reviewFlaggedAt"),
                    "deletedAt": now.isoformat().replace("+00:00", "Z"),
                }
                with REVIEW_LOG.open("a", encoding="utf-8") as log:
                    log.write(json.dumps(record, ensure_ascii=False) + "\n")
                deleted += 1
                print("DELETED AFTER 10-HOUR REVIEW WINDOW:", item.get("id", "unknown"))
            else:
                retained.append(item)
        else:
            retained.append(item)
    queue = retained

    for item in sorted(queue, key=lambda x: x.get("publishedAt", ""), reverse=True):
        if len(published) >= MAX_PER_RUN:
            break
        if item.get("reviewStatus") != "pending" or item.get("published") is not False:
            continue
        if item.get("aiStatus") != "draft_ready" or item.get("editorialFlags") != []:
            continue

        title = str(item.get("arabicTitle") or "").strip()
        summary = str(item.get("arabicSummary") or "").strip()
        content = str(item.get("content") or "").strip()
        source_url = str(item.get("sourceUrl") or "").strip()
        source_name = str(item.get("sourceName") or "").strip()
        category = str(item.get("category") or "").strip()
        published_at = parse_date(item.get("publishedAt"))
        text_scope = " ".join([title, summary, category, content])

        arabic_chars = sum("\u0600" <= ch <= "\u06ff" for ch in title)
        valid = (
            bool(item.get("id")) and str(item.get("id")) not in known_ids
            and source_url.startswith("https://")
            and source_url.rstrip("/") not in known_urls
            and bool(source_name) and bool(published_at)
            and published_at <= now + timedelta(hours=12)
            and published_at >= now - timedelta(days=10)
            and 12 <= len(title) <= 140
            and arabic_chars / max(len(title), 1) >= 0.25
            and 60 <= len(summary) <= 650
            and 300 <= len(content) <= 7000
            and len(content.split("\n\n")) >= 2
            and bool(TECH.search(text_scope))
            and bool(str(item.get("imageUrl") or "").strip())
            and str(item.get("imageUrl") or "").startswith("https://")
            and bool(str(item.get("imageAlt") or "").strip())
            and not str(item.get("editorialNote") or "").strip()
        )
        if not valid:
            rejected += 1
            item["aiStatus"] = "needs_editor_review"
            item["reviewFlaggedAt"] = now.isoformat().replace("+00:00", "Z")
            item["editorialNote"] = (
                item.get("editorialNote") or
                "لم يجتز الخبر شروط النشر التلقائي؛ يحتاج إلى مراجعة تحريرية."
            )
            continue

        article = {
            "id": str(item["id"]),
            "title": title,
            "summary": summary,
            "category": category or "تقنية",
            "publishedAt": item.get("publishedAt"),
            "sourceName": source_name,
            "sourceUrl": source_url,
            "content": content,
            "imageUrl": item.get("imageUrl", ""),
            "imageAlt": item.get("imageAlt") or title,
            "imageCredit": item.get("imageCredit", ""),
            "published": True,
            "reviewStatus": "published",
        }
        news.append(article)
        known_ids.add(article["id"])
        known_urls.add(source_url.rstrip("/"))
        item["published"] = True
        item["reviewStatus"] = "published"
        item["aiStatus"] = "published_automatically"
        item["publishedToProductionAt"] = now.isoformat().replace("+00:00", "Z")
        published.append(article["id"])

    if published:
        news.sort(key=lambda n: str(n.get("publishedAt", "")), reverse=True)
        NEWS.write_text(json.dumps(news, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        namespace = "http://www.sitemaps.org/schemas/sitemap/0.9"
        ET.register_namespace("", namespace)
        tree = ET.parse(SITEMAP)
        root = tree.getroot()
        loc_tag = f"{{{namespace}}}loc"
        lastmod_tag = f"{{{namespace}}}lastmod"
        for node in list(root):
            loc = node.find(loc_tag)
            if loc is not None and "/news-article.html?id=" in (loc.text or ""):
                root.remove(node)
        today = now.date().isoformat()
        for article in news:
            if article.get("published") is not True or not article.get("id"):
                continue
            node = ET.SubElement(root, f"{{{namespace}}}url")
            ET.SubElement(node, loc_tag).text = (
                "https://tech-arabia-3gd.pages.dev/news-article.html?id="
                + quote(str(article["id"]), safe="")
            )
            date = str(article.get("updatedAt") or article.get("publishedAt") or today)
            ET.SubElement(node, lastmod_tag).text = date[:10]
            ET.SubElement(node, f"{{{namespace}}}changefreq").text = "monthly"
            ET.SubElement(node, f"{{{namespace}}}priority").text = "0.8"
        ET.indent(tree, space="  ")
        tree.write(SITEMAP, encoding="utf-8", xml_declaration=True)

    QUEUE.write_text(json.dumps(queue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Automatically published: {len(published)}; newly held for editorial review: {rejected}; deleted after 10 hours: {deleted}.")
    for draft_id in published:
        print("PUBLISHED:", draft_id)
    if not published:
        print("No drafts met every automatic-publication check; production was not changed.")

if __name__ == "__main__":
    main()
