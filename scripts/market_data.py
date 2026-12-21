# -*- coding: utf-8 -*-
"""Live market data for the charts.

The month-end history in src/history.json stops at the last day it was
recorded. The Daleelak feed carries a daily series (30-day window), so every
build appends the days after the last stored row. Nothing here invents a
price: a day with no feed value is skipped, and a feed that cannot be reached
leaves the stored history exactly as it is.
"""
import json
import os
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "src/history_live.json")
FEED_URL = "https://getdaleelak.com/api/v1/feed.json"
OZ_GRAMS = 31.1034768


def fetch_feed(timeout=15):
    try:
        req = urllib.request.Request(FEED_URL, headers={"User-Agent": "dahab-dollar-build"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # offline build, feed down, rate limited
        print("feed unavailable: %s" % exc)
        return None


def _assets(feed):
    return {a.get("id"): a for a in (feed or {}).get("assets") or []}


def _series(asset, field):
    out = {}
    for row in (asset or {}).get("series") or []:
        date, value = row.get("date"), row.get(field)
        if date and value is not None:
            out[date] = float(value)
    return out


def tail_rows(rows, feed=None):
    """Daily rows for every feed date after the last stored row."""
    if not rows:
        return []
    last_date = rows[-1]["d"]
    feed = fetch_feed() if feed is None else feed
    if not feed:
        return []
    assets = _assets(feed)
    g21 = _series(assets.get("GOLD21K-EGP"), "sellLo")
    g24 = _series(assets.get("GOLD24K-EGP"), "sellLo")
    world21 = _series(assets.get("GOLD21K-EGP"), "global")
    world24 = _series(assets.get("GOLD24K-EGP"), "global")
    usd_buy = _series(assets.get("USD-EGP"), "benchBuy")
    usd_sell = _series(assets.get("USD-EGP"), "benchSell")

    out = []
    for date in sorted(g21):
        if date <= last_date:
            continue
        price = g21.get(date)
        usd = None
        if date in usd_buy and date in usd_sell:
            usd = round((usd_buy[date] + usd_sell[date]) / 2, 4)
        if price is None or not usd:
            continue
        world = world21.get(date)
        prem = round(price / world - 1, 4) if world else None
        oz = round(world24[date] * OZ_GRAMS / usd, 1) if date in world24 else None
        out.append({
            "d": date,
            "g21": price,
            "g24": g24.get(date),
            "usd": usd,
            "oz": oz,
            "prem": prem,
            "parity": round(world, 2) if world else None,
        })
    return out


def _read_cache():
    try:
        with open(CACHE) as fh:
            return json.load(fh)
    except Exception:
        return []


def series_rows(rows, feed=None):
    """Stored history plus the live daily tail, in date order.

    The tail is kept in src/history_live.json, so a build that cannot reach the
    feed carries on from the last day it did reach instead of dropping the
    chart back to the last stored month-end.
    """
    if not rows:
        return []
    tail = tail_rows(rows, feed=feed)
    if tail:
        print("live tail: %s .. %s (%d days)" % (tail[0]["d"], tail[-1]["d"], len(tail)))
        try:
            with open(CACHE, "w") as fh:
                json.dump(tail, fh, ensure_ascii=False, separators=(",", ":"))
        except OSError as exc:
            print("could not save the live tail: %s" % exc)
    else:
        tail = [r for r in _read_cache() if r.get("d") and r["d"] > rows[-1]["d"]]
        if tail:
            print("live tail: cached %s .. %s (%d days)" % (tail[0]["d"], tail[-1]["d"], len(tail)))
        else:
            print("live tail: none, charts stop at %s" % rows[-1]["d"])
    return rows + tail
