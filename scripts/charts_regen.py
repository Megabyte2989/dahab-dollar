# -*- coding: utf-8 -*-
"""Redraw the baked chart SVGs from the data, keeping the approved frame.

The charts in src/charts.base.json are the approved design: frame, gridlines,
tick labels, gradients, annotations. This module keeps all of that and only
rewrites the data: line paths, area fills, end dots, end labels, year ticks and
the yearly bars. So the chart ends on the newest row we hold instead of the day
the SVG was first drawn.

Every chart is described below (which path carries which series, which side its
axis is on). Nothing about the design lives here, only the mapping.
"""
import datetime
import json
import math
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "src/charts.base.json")
OUT = os.path.join(ROOT, "src/charts.json")

GRID = re.compile(r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)" '
                  r'stroke="rgba\(255,255,255,\.07\)" stroke-width="1"/>')
TEXT = re.compile(r'<text x="([\d.]+)" y="([\d.]+)"([^>]*)>(.*?)</text>')
PATH = re.compile(r'<path d="([^"]*)"([^>]*)/>')
CIRC = re.compile(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"([^>]*)/>')
RECT = re.compile(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"([^>]*)/>')
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# chart key -> how its paths map to series, which side each axis sits on
CHARTS = {
    ("index", 0): {"paths": [("g21", "L"), ("g21", "L"), ("usd", "R")],
                   "labels": [("g21", "#FFD489", "int"), ("usd", "#34C08A", "2")]},
    ("index", 1): {"paths": [("g21", "L"), ("parity", "L"), ("g21", "L")]},
    ("performance", 0): {"auto": [("g21", "L"), ("oz", "L"), ("usd", "L")], "rebase": True},
    ("performance", 1): {"bars": [("g21", "#E9B75C"), ("oz", "#8FA3B8"), ("usd", "#34C08A")],
                         "baseline": 159.0, "px_per_unit": 116.0},
    ("decision", 0): {"paths": [("prem", "L"), ("prem", "L"), ("usd", "R")],
                      "start": "2024-03-01", "labels": [("prem", "#FFD489", "pct")]},
    ("pound", 0): {"paths": [("prem", "R"), ("prem", "R"), ("usd", "L")]},
}


def fmt(value):
    text = "%.2f" % value
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def tick_value(text):
    text = text.strip().replace(",", "")
    if text.endswith("%"):
        text = text[:-1]
    mult = 1.0
    if text.endswith("k"):
        text, mult = text[:-1], 1000.0
    try:
        return float(text) * mult
    except ValueError:
        return None


def read_frame(svg):
    grids = [(float(m.group(2)), float(m.group(1)), float(m.group(3))) for m in GRID.finditer(svg)]
    if not grids:
        return None
    x0 = min(g[1] for g in grids)
    x1 = max(g[2] for g in grids)
    ys = [g[0] for g in grids]
    left, right = [], []
    for m in TEXT.finditer(svg):
        x, y, attrs, text = float(m.group(1)), float(m.group(2)), m.group(3), m.group(4)
        if 'letter-spacing=".04em"' not in attrs:
            continue
        value = tick_value(text)
        if value is None:
            continue
        if x < x0:
            left.append((y - 3.5, value))
        elif x > x1:
            right.append((y - 3.5, value))
    return {"x0": x0, "x1": x1, "ytop": min(ys), "ybot": max(ys),
            "L": sorted(left), "R": sorted(right)}


def fit_axis(pairs):
    """y = a + b*v, or y = a + b*log10(v) when the ticks are logarithmic."""
    if len(pairs) < 2:
        return None
    (ya, va), (yb, vb) = pairs[0], pairs[-1]
    lin_b = (yb - ya) / (vb - va)
    lin_a = ya - lin_b * va
    lin_err = max(abs(lin_a + lin_b * v - y) for y, v in pairs)
    log = None
    if va > 0 and vb > 0:
        log_b = (yb - ya) / (math.log10(vb) - math.log10(va))
        log_a = ya - log_b * math.log10(va)
        log_err = max(abs(log_a + log_b * math.log10(v) - y) for y, v in pairs if v > 0)
        if log_err < 0.5:
            log = (log_a, log_b, log_err)
    if log and lin_err > 0.5:
        a, b, _ = log
        return lambda v: a + b * math.log10(max(v, 1e-9))
    return lambda v: lin_a + lin_b * v


def series_values(rows, key, start=None, rebase=False):
    sub = [r for r in rows if (start is None or r["d"] >= start)]
    if key == "prem":
        values = [(r["prem"] * 100.0 if r.get("prem") is not None else None) for r in sub]
    else:
        values = [r.get(key) for r in sub]
    if rebase:
        base = next((v for v in values if v), None)
        values = [(v / base * 100.0 if v else None) for v in values] if base else values
    return sub, values


def date_x(rows, x0, x1):
    first = datetime.date.fromisoformat(rows[0]["d"]).toordinal()
    last = datetime.date.fromisoformat(rows[-1]["d"]).toordinal()
    span = float(last - first) or 1.0

    def x_of(date_text):
        try:
            day = datetime.date.fromisoformat(date_text).toordinal()
        except ValueError:
            return None
        return x0 + (day - first) / span * (x1 - x0)
    return x_of


def build_path(points, area_bottom):
    if not points:
        return None
    d = "M%s %s" % (fmt(points[0][0]), fmt(points[0][1]))
    d += "".join("L%s %s" % (fmt(x), fmt(y)) for x, y in points[1:])
    if area_bottom is not None:
        d += "L%s %sL%s %sZ" % (fmt(points[-1][0]), fmt(area_bottom),
                                fmt(points[0][0]), fmt(area_bottom))
    return d


def label_text(value, kind):
    if value is None:
        return "—"
    if kind == "int":
        return format(int(round(value)), ",d")
    if kind == "pct":
        return ("%+.1f%%" % value)
    return format(value, ",.2f")


def rebuild_bars(svg, cfg, rows, orig_rows, y_of):
    """Yearly change bars: the last day of a year against the last day of the year before.

    The baked chart holds one group of bars per year in document order, so the
    groups are read back in that order rather than from their x positions.
    """
    keys = cfg["bars"]
    baseline, scale = cfg["baseline"], cfg["px_per_unit"]
    per = len(keys)
    years = sorted({int(r["d"][:4]) for r in rows})
    last_of = {}
    for r in rows:
        last_of[int(r["d"][:4])] = r
    with_change = [y for y in years if (y - 1) in last_of]
    rects = list(RECT.finditer(svg))
    out = svg
    for slot, year in enumerate(with_change):
        row, before = last_of[year], last_of[year - 1]
        for idx, (key, _fill) in enumerate(keys):
            pos = slot * per + idx
            if pos >= len(rects):
                break
            now, then = row.get(key), before.get(key)
            if not now or not then:
                continue
            change = now / then - 1.0
            y = baseline - change * scale
            m = rects[pos]
            new = '<rect x="%s" y="%s" width="%s" height="%s"%s/>' % (
                m.group(1), fmt(min(y, baseline)), m.group(3), fmt(abs(y - baseline)), m.group(5))
            out = out.replace(m.group(0), new, 1)
    return out


def rebuild_chart(svg, cfg, rows, orig_rows):
    frame = read_frame(svg)
    if not frame:
        return svg
    x0, x1 = frame["x0"], frame["x1"]
    axes = {}
    for side in ("L", "R"):
        if frame[side]:
            axes[side] = fit_axis(frame[side])
    if not axes:
        return svg
    start = cfg.get("start")
    rebase = cfg.get("rebase", False)

    if cfg.get("bars"):
        return rebuild_bars(svg, cfg, rows, orig_rows, None)

    plan = cfg.get("paths")
    if plan is None:  # match each path to a series by where it ends
        plan = []
        paths = list(PATH.finditer(svg))
        free = list(cfg["auto"])
        for m in paths:
            pts = [p for p in re.findall(r"[ML]([\d.]+) ([\d.]+)", m.group(1))]
            if not pts:
                continue
            cy = float(pts[-1][1])
            best, best_err = None, 1e9
            for key, side in free:
                sub, values = series_values(orig_rows, key, start, rebase)
                if values and values[-1] is not None:
                    err = abs(axes[side](values[-1]) - cy)
                    if err < best_err:
                        best, best_err = (key, side), err
            if best:
                plan.append(best)
                free.remove(best)

    data = {}
    for key, side in set(plan):
        sub, values = series_values(rows, key, start, rebase)
        old_sub, old_values = series_values(orig_rows, key, start, rebase)
        data[(key, side)] = (sub, values, old_values)

    # the axis spans the dates actually plotted (the decision chart starts in 2024)
    domain = data[plan[0]][0] if plan else rows
    x_of = date_x(domain, x0, x1)

    out = svg
    paths = list(PATH.finditer(svg))
    for idx, m in enumerate(paths):
        if idx >= len(plan):
            break
        key, side = plan[idx]
        sub, values, _old = data[(key, side)]
        y_of = axes[side]
        is_area = 'fill="url(#' in m.group(2)
        bottom = y_of(0.0) if is_area else None
        points = [(x_of(r["d"]), y_of(v)) for r, v in zip(sub, values) if v is not None]
        new_d = build_path(points, bottom)
        if new_d:
            out = out.replace(m.group(0), '<path d="%s"%s/>' % (new_d, m.group(2)), 1)

    # end dots sit on the newest point of their series
    for m in CIRC.finditer(svg):
        cx, cy = float(m.group(1)), float(m.group(2))
        if abs(cx - x1) > 0.8:
            continue
        best, best_err = None, 1e9
        for (key, side), (_sub, values, old_values) in data.items():
            if old_values and old_values[-1] is not None:
                err = abs(axes[side](old_values[-1]) - cy)
                if err < best_err:
                    best, best_err = (key, side), err
        if best is None or best_err > 3.0:
            continue
        _sub, values, _old = data[best]
        if not values or values[-1] is None:
            continue
        new_cy = axes[best[1]](values[-1])
        out = out.replace(m.group(0), '<circle cx="%s" cy="%s" r="%s"%s/>' % (
            m.group(1), fmt(new_cy), m.group(3), m.group(4)), 1)

    # end labels follow their dot and carry the new value
    for key, fill, kind in cfg.get("labels", []):
        side = next((s for (k, s) in data if k == key), None)
        if side is None:
            continue
        _sub, values, old_values = data[(key, side)]
        if not values or values[-1] is None:
            continue
        old_y = axes[side](old_values[-1])
        new_y = axes[side](values[-1])
        for m in TEXT.finditer(svg):
            x, y, attrs, text = float(m.group(1)), float(m.group(2)), m.group(3), m.group(4)
            if fill.lower() not in attrs.lower() or 'font-size="10"' not in attrs:
                continue
            if x < x1 - 20 or not re.match(r"^[+\-−]?[\d.,]+%?$", text.strip()):
                continue
            shifted = y + (new_y - old_y)
            out = out.replace(m.group(0), '<text x="%s" y="%s"%s>%s</text>' % (
                m.group(1), fmt(shifted), attrs, label_text(values[-1], kind)), 1)
            break

    # year and month ticks sit on the first plotted row of their own period
    plotted = [r["d"] for r in domain]
    for m in TEXT.finditer(svg):
        x, y, attrs, text = float(m.group(1)), float(m.group(2)), m.group(3), m.group(4)
        text = text.strip()
        target = None
        if re.fullmatch(r"\d{4}", text):
            target = next((d for d in plotted if d[:4] == text), None)
        elif re.fullmatch(r"[A-Z][a-z]{2} \d{2}", text):
            prefix = "20%s-%02d" % (text[4:], MONTHS.index(text[:3]) + 1)
            target = next((d for d in plotted if d.startswith(prefix)), None)
        if not target:
            continue
        new_x = x_of(target)
        if new_x is None:
            continue
        new_x = min(max(new_x, x0), x1)
        if abs(new_x - x) < 0.05:
            continue
        out = out.replace(m.group(0), '<text x="%s" y="%s"%s>%s</text>' % (
            fmt(new_x), m.group(2), attrs, m.group(4)), 1)
    return out


def build(rows, orig_rows):
    base = json.load(open(BASE))
    out = {}
    for page, block in base.items():
        charts = []
        for i, svg in enumerate(block.get("charts") or []):
            cfg = CHARTS.get((page, i))
            charts.append(rebuild_chart(svg, cfg, rows, orig_rows) if cfg else svg)
        out[page] = {"charts": charts, "art": block.get("art")}
    return out


def write(charts):
    with open(OUT, "w") as fh:
        json.dump(charts, fh, ensure_ascii=False, separators=(",", ":"))
