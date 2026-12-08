#!/usr/bin/env python3
"""Append one daily row of Egyptian gold prices to src/daily.csv.

Reads the public Daleelak feed, keeps the cheapest 21K ask and the matching
sell price for 24K, 18K and the gold pound, and appends today's row. Running it
twice in one day updates that day's row instead of adding a duplicate.
No API key, no secret, no server: the output is a plain CSV in this repo.
"""
import csv
import datetime
import json
import os
import sys
import urllib.request

FEED = "https://getdaleelak.com/api/v1/feed.json"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "daily.csv")
FIELDS = ["date", "g21_buy", "g21_sell", "g24_sell", "g18_sell", "gpound_sell", "source_ts"]


def asset(payload, slug):
    for a in payload.get("assets", []):
        if a.get("slug") == slug:
            return a
    return {}


def best(a):
    sellers = a.get("sellers") or []
    sells = [s["sell"] for s in sellers if s.get("sell") is not None]
    buys = [s["buy"] for s in sellers if s.get("buy") is not None]
    return (max(buys) if buys else "", min(sells) if sells else "")


def main():
    req = urllib.request.Request(FEED, headers={
        "User-Agent": "dahab-dollar-daily/1.0 (+https://dahab-dollar.vercel.app)",
        "Accept": "application/json",
        "X-Contact": "https://dahab-dollar.vercel.app",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    ts = payload.get("generatedAt") or datetime.datetime.utcnow().isoformat() + "Z"
    day = ts[:10]
    buy21, sell21 = best(asset(payload, "gold-21k"))
    if sell21 == "":
        print("no 21K price in the feed, nothing written", file=sys.stderr)
        return 1
    _, sell24 = best(asset(payload, "gold-24k"))
    _, sell18 = best(asset(payload, "gold-18k"))
    _, sellp = best(asset(payload, "gold-pound"))
    row = {"date": day, "g21_buy": buy21, "g21_sell": sell21, "g24_sell": sell24,
           "g18_sell": sell18, "gpound_sell": sellp, "source_ts": ts}
    rows = []
    if os.path.exists(OUT):
        with open(OUT, newline="") as f:
            rows = [r for r in csv.DictReader(f) if r.get("date")]
    rows = [r for r in rows if r.get("date") != day]
    rows.append(row)
    rows.sort(key=lambda r: r["date"])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    print("wrote %s rows, latest %s" % (len(rows), day))
    return 0


if __name__ == "__main__":
    sys.exit(main())
