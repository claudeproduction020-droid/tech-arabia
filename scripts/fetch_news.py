#!/usr/bin/env python3
"""Collect recent technology RSS/Atom entries into a review-only queue."""
import hashlib
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PENDING_FILE = ROOT / "pending-news.json"
PUBLISHED_FILE = ROOT / "news.json"
MAX_PER_FEED = 8
MAX_AGE = timedelta(days=10)
# English-language primary and specialist technology feeds.
# RSS collection is discovery; every article is checked against its original page
# and remains a review-only draft until editorial approval.
FEEDS = [
    {"name": "OpenAI", "url": "https://openai.com/news/rss.xml", "category": "الذكاء الاصطناعي"},
    {"name": "Google DeepMind", "url": "https://deepmind.google/blog/rss.xml", "category": "الذكاء الاصطناعي"},
    {"name": "Google AI", "url": "https://blog.google/technology/ai/rss/", "category": "الذكاء الاصطناعي"},
    {"name": "NVIDIA", "url": "https://blogs.nvidia.com/feed/", "category": "أجهزة وتقنيات"},
    {"name": "TechCrunch AI", "url": "https://techcrunch.com/category/artificial-intelligence/feed/", "category": "الذكاء الاصطناعي"},
    {"name": "The Verge AI", "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", "category": "الذكاء الاصطناعي"},
    {"name": "The Verge Technology", "url": "https://www.theverge.com/rss/tech/index.xml", "category": "أجهزة وتقنيات"},
    {"name": "Ars Technica AI", "url": "https://arstechnica.com/ai/feed/", "category": "الذكاء الاصطناعي"},
    {"name": "Ars Technica Technology Lab", "url": "https://feeds.arstechnica.com/arstechnica/technology-lab", "category": "أجهزة وتقنيات"},
    {"name": "MIT Technology Review", "url": "https://www.technologyreview.com/feed/", "category": "الذكاء الاصطناعي"},
]

def clean_text(value):
    value = unescape(value or "")
    value = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", value, flags=re.I | re.S)
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()[:1200]

def child_text(element, names):
    for child in element.iter():
        tag = child.tag.rsplit("}", 1)[-1].lower()
        if tag in names and child.text:
            return child.text.strip()
    return ""

def entry_link(entry):
    for child in entry:
        if child.tag.rsplit("}", 1)[-1].lower() == "link":
            href = child.attrib.get("href")
            if href and child.attrib.get("rel", "alternate") == "alternate":
                return href
            if child.text:
                return child.text.strip()
    return ""

def entry_image(entry):
    """Return an HTTPS image advertised by the RSS/Atom entry, if any."""
    for node in entry.iter():
        tag = node.tag.rsplit("}", 1)[-1].lower()
        candidates = []
        if tag in ("thumbnail", "content") and node.attrib.get("url"):
            candidates.append((node.attrib.get("url"), node.attrib.get("type", "")))
        elif tag == "enclosure" and node.attrib.get("url"):
            candidates.append((node.attrib.get("url"), node.attrib.get("type", "")))
        for url, media_type in candidates:
            if url.startswith("https://") and (
                media_type.startswith("image/") or not media_type
            ):
                return url
    return ""


def parse_date(value):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        try:
            dt = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []

def main():
    pending = read_json(PENDING_FILE)
    published = read_json(PUBLISHED_FILE)
    known = {str(item.get("sourceUrl", "")) for item in pending + published}
    now = datetime.now(timezone.utc)
    added = 0
    errors = []

    for feed in FEEDS:
        try:
            request = urllib.request.Request(
                feed["url"],
                headers={"User-Agent": "TechArabiaNewsBot/1.0 (+https://tech-arabia-3gd.pages.dev)"}
            )
            with urllib.request.urlopen(request, timeout=20) as response:
                raw = response.read(3_000_000)
            root = ET.fromstring(raw)
            entries = [node for node in root.iter() if node.tag.rsplit("}", 1)[-1].lower() in ("item", "entry")]
            count = 0
            for entry in entries:
                if count >= MAX_PER_FEED:
                    break
                title = clean_text(child_text(entry, {"title"}))
                link = entry_link(entry)
                date_value = child_text(entry, {"pubdate", "published", "updated", "date"})
                published_at = parse_date(date_value)
                summary = clean_text(child_text(entry, {"description", "summary", "encoded", "content"}))
                if not title or not link or not link.startswith("https://") or not published_at:
                    continue
                if now - published_at > MAX_AGE or published_at > now + timedelta(hours=12):
                    continue
                if link in known:
                    continue
                digest = hashlib.sha256(link.encode("utf-8")).hexdigest()[:16]
                pending.append({
                    "id": "draft-" + digest,
                    "title": title,
                    "category": feed["category"],
                    "publishedAt": published_at.isoformat().replace("+00:00", "Z"),
                    "sourceName": feed["name"],
                    "sourceLanguage": "en",
                    "sourceUrl": link,
                    "summary": summary,
                    "sourceImageUrl": entry_image(entry),
                    "content": "",
                    "published": False,
                    "reviewStatus": "pending",
                    "collectedAt": now.isoformat().replace("+00:00", "Z")
                })
                known.add(link)
                count += 1
                added += 1
        except Exception as exc:
            errors.append(f'{feed["name"]}: {type(exc).__name__}: {exc}')

    pending.sort(key=lambda item: item.get("publishedAt", ""), reverse=True)
    PENDING_FILE.write_text(json.dumps(pending, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"New draft entries: {added}; total pending: {len(pending)}")
    if errors:
        print("Feed warnings:")
        for error in errors:
            print("- " + error)
    if not added and errors:
        print("No new entries were collected; one or more feeds could not be reached.")

if __name__ == "__main__":
    main()
