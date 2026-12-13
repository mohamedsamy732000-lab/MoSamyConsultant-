#!/usr/bin/env python3
"""يجيب أحدث أخبار عقارات دبي (عربي + إنجليزي) من Google News RSS ويكتبها في news.json.
بيتشغّل يوميًا من GitHub Actions. مفيهوش أي مكتبات خارجية."""
import json, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "news.json"
MAX_ITEMS = 12
MAX_AGE_DAYS = 14
FEEDS = {
    "ar": {"q": "عقارات دبي when:7d", "hl": "ar", "gl": "AE", "ceid": "AE:ar"},
    "en": {"q": "Dubai real estate when:7d", "hl": "en", "gl": "AE", "ceid": "AE:en"},
}

def parse(xml_bytes, now=None):
    now = now or datetime.now(timezone.utc)
    root = ET.fromstring(xml_bytes)
    items, seen = [], set()
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        src_el = it.find("source")
        source = (src_el.text or "").strip() if src_el is not None else ""
        if source and title.endswith(" - " + source):
            title = title[: -len(source) - 3].strip()
        try:
            when = parsedate_to_datetime(it.findtext("pubDate"))
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
        except Exception:
            continue
        if not title or not link.startswith("https://"):
            continue
        if now - when > timedelta(days=MAX_AGE_DAYS):
            continue
        key = re.sub(r"\W+", "", title.lower())[:45]
        if key in seen:
            continue
        seen.add(key)
        items.append((when, {"title": title, "link": link, "source": source,
                             "date": when.astimezone(timezone.utc).strftime("%Y-%m-%d")}))
    items.sort(key=lambda x: x[0], reverse=True)
    return [i for _, i in items[:MAX_ITEMS]]

def fetch(cfg):
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(cfg)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (news-updater)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def main():
    try:
        old = json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:
        old = {}
    data = {"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    for lang, cfg in FEEDS.items():
        try:
            items = parse(fetch(cfg))
        except Exception as e:
            print("feed failed:", lang, e, file=sys.stderr)
            items = []
        data[lang] = items or old.get(lang, [])  # لو الجلب فشل، نسيب الأخبار القديمة
        print(lang, len(data[lang]), "items")
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
