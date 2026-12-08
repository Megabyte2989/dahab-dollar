#!/usr/bin/env python3
"""Read the per-company bullion comparison published by Sabayek Egypt.

Stores the published numbers as facts: company, bar size, price, the source
page, the source date. Nothing is copied from their page except the figures
themselves, and every row links back to the company's own page there.
If the page changes shape or blocks us, the previous file is left alone and the
run reports which source is missing.
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone

URL = "https://www.sabayekegypt.com/gold-bullion/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "bullion.json")
KEEP = ("1", "2.5", "5", "10", "20", "31.1", "50", "100")
UA = "dahab-dollar-bullion/1.0 (+https://dahab-dollar.vercel.app)"


def clean(s):
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def num(s):
    s = s.replace(",", "").replace("٫", ".").strip()
    m = re.search(r"\d+(?:\.\d+)?", s)
    return float(m.group(0)) if m else None


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": UA, "Accept": "text/html"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            page = r.read().decode("utf-8", "ignore")
    except Exception as exc:
        print("source unavailable: %s" % exc, file=sys.stderr)
        return 1

    head = re.search(r"<thead>.*?</thead>", page, re.S)
    body = re.search(r"<tbody>.*?</tbody>", page, re.S)
    if not head or not body:
        print("layout changed: no comparison table", file=sys.stderr)
        return 1

    sizes = []
    for th in re.findall(r"<th[^>]*>(.*?)</th>", head.group(0), re.S):
        txt = clean(th)
        m = re.match(r"([\d.]+)", txt)
        if m:
            sizes.append(m.group(1))

    rows = []
    for tr in re.findall(r"<tr.*?</tr>", body.group(0), re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(cells) < 2:
            continue
        name = clean(cells[0])
        latin = " ".join(re.findall(r"[A-Za-z][A-Za-z0-9&.\-]*", name)).strip()
        arabic = re.sub(r"[A-Za-z][A-Za-z0-9&.\-]*", "", name).strip(" .·-")
        name = arabic or latin
        link = re.search(r'href="([^"]+)"', cells[0])
        if not name:
            continue
        prices = {}
        for i, cell in enumerate(cells[1:]):
            if i >= len(sizes):
                break
            if "warning" in cell or clean(cell) in ("-", ""):
                continue
            nums = [num(x) for x in re.findall(r"[\d,]+(?:\.\d+)?", clean(cell))]
            nums = [n for n in nums if n and n > 100]
            if not nums:
                continue
            prices[sizes[i]] = {"sell": nums[-1], "buy": nums[0] if len(nums) > 1 else None}
        if prices:
            rows.append({"company": name, "brand": latin, "link": link.group(1) if link else URL, "prices": prices})

    if not rows:
        print("layout changed: no rows parsed", file=sys.stderr)
        return 1

    data = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "source": "سبايك مصر",
        "source_url": URL,
        "sizes": [s for s in sizes if s in KEEP],
        "rows": rows,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("bullion rows: %d, sizes: %s" % (len(rows), ",".join(data["sizes"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
