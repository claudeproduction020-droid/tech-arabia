#!/usr/bin/env python3
"""Delete only failed-verification drafts after their 10-hour review window."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

path = Path("pending-news.json")
log_path = Path("review-deletion-log.jsonl")
items = json.loads(path.read_text(encoding="utf-8"))
now = datetime.now(timezone.utc)
cutoff = now - timedelta(hours=10)

def parse(value):
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None

kept = []
deleted = []
changed = False
for item in items:
    if item.get("aiStatus") != "needs_editor_review" or item.get("published") is True:
        kept.append(item)
        continue
    flagged = parse(item.get("reviewFlaggedAt"))
    if flagged is None:
        item["reviewFlaggedAt"] = now.isoformat().replace("+00:00", "Z")
        changed = True
        kept.append(item)
    elif flagged <= cutoff:
        record = {
            "id": item.get("id", "unknown"),
            "title": item.get("arabicTitle") or item.get("title") or "",
            "sourceName": item.get("sourceName") or "",
            "reason": "needs_editor_review تجاوزت مهلة المراجعة البالغة 10 ساعات",
            "reviewFlaggedAt": item.get("reviewFlaggedAt"),
            "deletedAt": now.isoformat().replace("+00:00", "Z"),
        }
        with log_path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(record, ensure_ascii=False) + "\n")
        deleted.append(item.get("id", "unknown"))
    else:
        kept.append(item)

if deleted or changed or len(kept) != len(items):
    path.write_text(json.dumps(kept, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Removed {len(deleted)} failed-verification drafts after 10 hours.")
for item_id in deleted:
    print("DELETED:", item_id)
