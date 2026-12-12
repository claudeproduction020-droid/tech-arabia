#!/usr/bin/env python3
"""Publish only fully prepared, source-grounded, quality-checked Tech Arabia drafts."""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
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

# Free editorial illustration library (Unsplash). These are illustrative images,
# not photographs of the specific event described by an article.
IMAGE_LIBRARY = [
    # Match specific subject areas before company names so an OpenAI security
    # story receives a cybersecurity illustration rather than a generic AI image.
    {
        "keys": ("cybersecurity", "cyber security", "encryption", "privacy", "security", "تشفير", "أمن سيبراني", "حماية البيانات"),
        "url": "https://images.unsplash.com/photo-1550751827-4bd374c3f58b?auto=format&fit=crop&w=1200&q=85",
        "label": "الأمن السيبراني وحماية البيانات"
    },
    {
        "keys": ("robot", "robotics", "روبوت", "روبوتات"),
        "url": "https://images.unsplash.com/photo-1635070041078-e363dbe005cb?auto=format&fit=crop&w=1200&q=85",
        "label": "الروبوتات والتقنيات المتقدمة"
    },
    {
        "keys": ("gpu", "graphics card", "semiconductor", "chip", "processor", "معالج", "رقائق"),
        "url": "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&q=85",
        "label": "الشرائح الإلكترونية ومعالجات الحاسوب"
    },
    {
        "keys": ("amazon", "aws", "cloud", "cloudflare", "سحابة", "حوسبة سحابية"),
        "url": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1200&q=85",
        "label": "الحوسبة السحابية ومراكز البيانات"
    },
    {
        "keys": ("openai", "chatgpt", "gpt-", "gpt ", "sora", "dall-e", "codex"),
        "url": "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=85",
        "label": "الذكاء الاصطناعي وتطبيقاته"
    },
    {
        "keys": ("google", "gemini", "deepmind", "youtube"),
        "url": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1200&q=85",
        "label": "خدمات Google والتقنيات الرقمية"
    },
    {
        "keys": ("microsoft", "copilot", "windows", "azure"),
        "url": "https://images.unsplash.com/photo-1519389950473-47ba0277781c?auto=format&fit=crop&w=1200&q=85",
        "label": "البرمجيات والحوسبة"
    },
    {
        "keys": ("nvidia",),
        "url": "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&q=85",
        "label": "تقنيات NVIDIA والشرائح الإلكترونية"
    },
    {
        "keys": ("apple", "iphone", "ipad", "macbook", "samsung", "galaxy", "smartphone", "هاتف"),
        "url": "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&q=85",
        "label": "الأجهزة الإلكترونية والهواتف الذكية"
    },
    {
        "keys": ("meta", "instagram", "facebook", "whatsapp", "social media", "شبكات اجتماعية"),
        "url": "https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?auto=format&fit=crop&w=1200&q=85",
        "label": "المنصات والخدمات الرقمية"
    },
]
# Brand-identification marks from the Simple Icons CDN. These are used only
# as small editorial identifiers when a matching company is clearly named;
# Unsplash remains the fallback for all other stories.
COMPANY_LOGOS = [
    {"keys": ("openai", "chatgpt", "gpt", "sora", "dall-e", "codex"), "url": "https://cdn.simpleicons.org/openai?viewbox=auto", "label": "شعار OpenAI"},
    {"keys": ("google", "gemini", "deepmind", "youtube"), "url": "https://cdn.simpleicons.org/google?viewbox=auto", "label": "شعار Google"},
    {"keys": ("microsoft", "copilot", "windows", "azure"), "url": "https://cdn.simpleicons.org/microsoft?viewbox=auto", "label": "شعار Microsoft"},
    {"keys": ("nvidia",), "url": "https://cdn.simpleicons.org/nvidia?viewbox=auto", "label": "شعار NVIDIA"},
    {"keys": ("apple", "iphone", "ipad", "macbook"), "url": "https://cdn.simpleicons.org/apple?viewbox=auto", "label": "شعار Apple"},
    {"keys": ("samsung", "galaxy"), "url": "https://cdn.simpleicons.org/samsung?viewbox=auto", "label": "شعار Samsung"},
    {"keys": ("meta", "instagram", "facebook", "whatsapp"), "url": "https://cdn.simpleicons.org/meta?viewbox=auto", "label": "شعار Meta"},
    {"keys": ("amazon", "aws"), "url": "https://cdn.simpleicons.org/amazonaws?viewbox=auto", "label": "شعار Amazon Web Services"},
]

DEFAULT_IMAGE = {
    "url": "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=85",
    "label": "التقنيات الرقمية والذكاء الاصطناعي"
}


def matches_brand_term(text, term):
    """Match Latin brand names as whole tokens; Arabic terms use substring matching."""
    if re.fullmatch(r"[a-z0-9][a-z0-9 .+\\-]*", term):
        pattern = r"(?<![a-z0-9])" + re.escape(term).replace(r"\\ ", r"\\s+") + r"(?![a-z0-9])"
        return re.search(pattern, text, flags=re.I) is not None
    return term in text


def pexels_image(search_text, used_urls):
    """Optionally retrieve a relevant, unique landscape photo from Pexels using its API key."""
    api_key = os.getenv("PEXELS_API_KEY", "").strip()
    if not api_key:
        return None
    terms = re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", search_text)
    query = " ".join(terms[:5]) or "technology innovation"
    params = urllib.parse.urlencode({"query": query + " technology", "per_page": 12, "orientation": "landscape"})
    request = urllib.request.Request(
        "https://api.pexels.com/v1/search?" + params,
        headers={"Authorization": api_key, "User-Agent": "TechArabiaNews/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            data = json.loads(response.read().decode("utf-8"))
        for photo in data.get("photos", []):
            src = photo.get("src", {})
            url = src.get("large") or src.get("large2x") or src.get("landscape")
            if url and url.startswith("https://") and url not in used_urls:
                return {
                    "url": url,
                    "label": photo.get("alt") or "صورة تقنية من Pexels",
                    "credit": "Pexels — " + str(photo.get("photographer") or "صورة توضيحية"),
                }
    except Exception as exc:
        print("Pexels image search unavailable; using Unsplash fallback:", str(exc))
    return None


def ensure_illustrative_image(item, used_urls=None):
    """Keep only explicitly licensed source images or Unsplash library images."""
    used_urls = set(used_urls or [])
    existing_url = str(item.get("imageUrl") or "").strip()
    existing_alt = str(item.get("imageAlt") or "").strip()
    rights_ok = (
        item.get("imageRightsStatus") == "verified_reuse"
        and existing_url.startswith("https://")
        and bool(str(item.get("imageLicense") or "").strip())
        and bool(str(item.get("imageSourceUrl") or "").startswith("https://"))
    )
    unsplash_ok = (
        existing_url.startswith("https://images.unsplash.com/")
        and existing_alt
        and str(item.get("imageCredit") or "").startswith("Unsplash")
    )
    if rights_ok:
        if not existing_alt:
            item["imageAlt"] = str(item.get("arabicTitle") or item.get("title") or "صورة توضيحية للخبر")
        return "licensed_source"

    search_text = " ".join(str(item.get(key) or "") for key in (
        "arabicTitle", "title", "arabicSummary", "summary", "content",
        "sourceName", "category"
    )).casefold()

    # Prefer a topic-matched editorial photograph over company logos.
    # Company marks are poor cover images and often render as tiny/blank previews
    # when shared on social networks. Use a licensed source photo only when
    # its reuse rights were explicitly verified; otherwise choose Unsplash.
    if unsplash_ok and existing_url not in used_urls:
        item["imageRightsStatus"] = "unsplash_library"
        return "existing_unsplash"

    pexels = pexels_image(search_text, used_urls)
    if pexels:
        item["imageUrl"] = pexels["url"]
        item["imageAlt"] = pexels["label"] or "صورة توضيحية مرتبطة بموضوع الخبر"
        item["imageCredit"] = pexels["credit"]
        item["imageRightsStatus"] = "pexels_library"
        item.pop("imageLicense", None)
        item.pop("imageSourceUrl", None)
        return "assigned_pexels"

    selected = DEFAULT_IMAGE
    matching = [rule for rule in IMAGE_LIBRARY if any(key in search_text for key in rule["keys"])]
    alternatives = [rule for rule in IMAGE_LIBRARY if rule["url"] not in used_urls]
    if matching:
        selected = matching[0]
    if alternatives:
        selected = next((rule for rule in alternatives if rule in matching), alternatives[0])

    item["imageUrl"] = selected["url"]
    item["imageAlt"] = "صورة توضيحية عن " + selected["label"] + "، وليست صورة للحدث نفسه"
    item["imageCredit"] = "Unsplash — صورة توضيحية"
    item["imageRightsStatus"] = "unsplash_library"
    item.pop("imageLicense", None)
    item.pop("imageSourceUrl", None)
    return "assigned"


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
    draft_cutoff = now - timedelta(hours=20)
    retained = []
    for item in queue:
        if item.get("published") is True:
            retained.append(item)
            continue
        # Keep every unpublished draft for up to 20 hours from collection.
        # Missing collection timestamps use reviewFlaggedAt; unknown-age drafts
        # are retained rather than deleted by guesswork.
        created_at = parse_date(item.get("collectedAt") or item.get("reviewFlaggedAt"))
        if created_at is not None and created_at <= draft_cutoff:
            record = {
                "id": item.get("id", "unknown"),
                "title": item.get("arabicTitle") or item.get("title") or "",
                "sourceName": item.get("sourceName") or "",
                "reason": "مسودة غير منشورة تجاوزت مهلة الاحتفاظ البالغة 20 ساعة",
                "collectedAt": item.get("collectedAt"),
                "reviewFlaggedAt": item.get("reviewFlaggedAt"),
                "deletedAt": now.isoformat().replace("+00:00", "Z"),
            }
            with REVIEW_LOG.open("a", encoding="utf-8") as log:
                log.write(json.dumps(record, ensure_ascii=False) + "\n")
            deleted += 1
            print("DELETED AFTER 20-HOUR DRAFT RETENTION:", item.get("id", "unknown"))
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
        section = category or "تقنية"
        text_scope = " ".join([title, summary, category, content])

        # Publishing limit: at most one article per section in any rolling
        # 24-hour window. If a section has no eligible fresh story, other
        # sections remain free to publish. Deferred drafts stay in the queue.
        section_recent = False
        for existing in news:
            existing_section = str(existing.get("category") or "تقنية").strip().casefold()
            existing_published_at = parse_date(
                existing.get("publishedToProductionAt") or existing.get("publishedAt")
            )
            if (
                existing.get("published") is True
                and existing_section == section.strip().casefold()
                and existing_published_at is not None
                and now - timedelta(hours=24) < existing_published_at <= now
            ):
                section_recent = True
                break
        if section_recent:
            print("SECTION 24-HOUR LIMIT: keeping draft in queue:", item.get("id", "unknown"), "|", section)
            continue

        used_image_urls = {str(existing.get("imageUrl") or "") for existing in news}
        image_status = ensure_illustrative_image(item, used_image_urls)
        # Image availability must never block publication: enforce a known
        # HTTPS editorial fallback before evaluating the article's quality.
        if not str(item.get("imageUrl") or "").startswith("https://"):
            item["imageUrl"] = DEFAULT_IMAGE["url"]
            item["imageAlt"] = "صورة توضيحية عن " + DEFAULT_IMAGE["label"] + "، وليست صورة للحدث نفسه"
            item["imageCredit"] = "Unsplash — صورة توضيحية احتياطية"
            item["imageRightsStatus"] = "unsplash_library"
            item.pop("imageLicense", None)
            item.pop("imageSourceUrl", None)
            image_status = "assigned"
        if not str(item.get("imageAlt") or "").strip():
            item["imageAlt"] = str(item.get("arabicTitle") or item.get("title") or "صورة تقنية توضيحية")
        if image_status == "assigned":
            print("Assigned an illustrative Unsplash image:", item.get("id", "unknown"), "|", item.get("imageAlt", ""))
        elif image_status == "licensed_source":
            print("Using source image with explicit reusable license:", item.get("id", "unknown"), "|", item.get("imageLicense", ""))
        elif image_status == "assigned_pexels":
            print("Assigned unique Pexels photo:", item.get("id", "unknown"), "|", item.get("imageCredit", ""))

        # Editorial language guard: catch known translation artifacts and malformed
        # mixed Arabic/English phrasing before automatic publication. This is a
        # safety net, not a substitute for human-quality proofreading.
        editorial_checks = [
            (r"يتكرر نفيه للذاكرة والمعرفة", "عنوان غير واضح: أعد صياغته حول مضمون الشهادة"),
            (r"للاستتحاق|استتحاق|المظتم|الباهتةة", "خطأ إملائي محتمل؛ راجع الكلمة بحسب السياق"),
            (r"السغافورية", "راجع الصياغة: السنغافورية"),
            (r"لـ?CEO|ل\\s*CEO", "استبدل CEO بمسمى عربي مناسب مثل الرئيس التنفيذي"),
            (r"تخلف رسمياً موقع|تحقق نشطاً|توجه انتقادات لإدارتها العليا|استخدامه الذي يقوم|تمكن من أن يقوم", "صياغة عربية غير طبيعية أو ترجمة حرفية محتملة؛ راجع المصدر وأعد التحرير"),\n            (r"\\.{2,}|،،|؛؛|!!|؟؟", "علامات ترقيم متكررة تحتاج تصحيحاً"),
        ]
        editorial_issues = [
            message for pattern, message in editorial_checks
            if re.search(pattern, " ".join([title, summary, content]), flags=re.I)
        ]
        if editorial_issues:
            item["editorialNote"] = "مراجعة تحريرية لازمة: " + "؛ ".join(editorial_issues)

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
            and 160 <= len(content) <= 7000
            and (len(content) < 300 or len(content.split("\n\n")) >= 2)
            and bool(TECH.search(text_scope))
            # Image URL/metadata are deliberately not editorial rejection criteria.
            # ensure_illustrative_image() always supplies a fallback image above.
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
            "imageRightsStatus": item.get("imageRightsStatus", "unsplash_library"),
            "imageLicense": item.get("imageLicense", ""),
            "imageSourceUrl": item.get("imageSourceUrl", ""),
            "published": True,
            "reviewStatus": "published",
            "publishedToProductionAt": now.isoformat().replace("+00:00", "Z"),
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
    print(f"Automatically published: {len(published)}; newly held for editorial review: {rejected}; deleted after 20 hours: {deleted}.")
    for draft_id in published:
        print("PUBLISHED:", draft_id)
    if not published:
        print("No drafts met every automatic-publication check; production was not changed.")

if __name__ == "__main__":
    main()
