#!/usr/bin/env python3
"""Collect gold headlines from Youm7's public RSS feeds into public/data/news.json.

Headline, source name, date and the original link only. Nothing is rewritten,
summarised or scraped from behind a feed. If no item mentions gold, the file
holds an empty list and the site shows no news block.
"""
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

SECTIONS = [297, 298, 296, 290]
FEED = "https://www.youm7.com/rss/SectionRss?SectionID=%d"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "news.json")
GOLD = ("ذهب", "دهب")
PRICE = ("سعر", "أسعار", "جرام", "عيار", "سبيكة", "سبائك", "مصنعية", "أوقية", "يرتفع", "ينخفض", "تراجع", "قفز", "استقر")
SKIP = ("ميدالية", "ذهبية", "كرة", "رياضة", "ملاعب", "جودو", "بطولة")
UA = "dahab-dollar-news/1.0 (+https://dahab-dollar.vercel.app)"


def text_of(node, tag):
    el = node.find(tag)
    return (el.text or "").strip() if el is not None else ""


def main():
    items, seen = [], set()
    for sid in SECTIONS:
        try:
            req = urllib.request.Request(FEED % sid, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=25) as r:
                raw = r.read().decode("utf-8", "ignore")
            raw = raw[: raw.rfind("</rss>") + 6] if "</rss>" in raw else raw
            raw = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", "&amp;", raw)
            root = ET.fromstring(raw)
        except Exception as exc:  # a dead feed must not fail the build
            print("skip %s: %s" % (sid, exc), file=sys.stderr)
            continue
        for it in root.iter("item"):
            title, link = text_of(it, "title"), text_of(it, "link")
            desc = re.sub(r"<[^>]+>", " ", text_of(it, "description"))
            date = text_of(it, "pubDate")
            if not title or not link or link in seen:
                continue
            if not any(g in title for g in GOLD) or not any(p in title for p in PRICE):
                continue
            if any(x in title for x in SKIP):
                continue
            seen.add(link)
            items.append({"title": title, "link": link, "source": "اليوم السابع", "date": date})
    items.sort(key=lambda x: x["date"], reverse=True)
    items = items[:6]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"updated": items[0]["date"] if items else "", "items": items}, f, ensure_ascii=False, indent=1)
    print("news items: %d" % len(items))
    return 0


if __name__ == "__main__":
    sys.exit(main())
