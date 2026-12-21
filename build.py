# -*- coding: utf-8 -*-
"""Build the Sabika site from the approved dashboard design."""
import datetime
import json, os, html, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "public")
SITE = {
    "name_ar": "دهب ودولار", "name_en": "Dahab Dollar",
    "tag_ar": "استثمار الدهب والدولار في مصر", "tag_en": "Gold and the dollar, in Egypt",
    "domain": "dahab-dollar.vercel.app",
}
CSS = open(os.path.join(ROOT, "assets/base.css")).read()
CSS += "\n" + open(os.path.join(ROOT, "assets/site.css")).read()
SNAP = json.load(open(os.path.join(ROOT, "src/snapshot.json")))
for a in SNAP["assets"].values():
    a.pop("series", None)
HIST = json.load(open(os.path.join(ROOT, "src/history.json")))["rows"]

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import market_data
import charts_regen

# month-end history plus the daily days the live feed still carries
ROWS = market_data.series_rows(HIST)
CHARTS = charts_regen.build(ROWS, HIST)
charts_regen.write(CHARTS)
MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def month_year(date_text, months):
    return "%s %d" % (months[int(date_text[5:7]) - 1], int(date_text[:4]))


def day_month_year(date_text, months):
    return "%d %s %d" % (int(date_text[8:10]), months[int(date_text[5:7]) - 1], int(date_text[:4]))


FIRST_AR, LAST_AR = month_year(ROWS[0]["d"], MONTHS_AR), day_month_year(ROWS[-1]["d"], MONTHS_AR)
FIRST_EN, LAST_EN = month_year(ROWS[0]["d"], MONTHS_EN), day_month_year(ROWS[-1]["d"], MONTHS_EN)


def month_options(selected):
    out = []
    for r in HIST:
        d = r["d"]
        y, m = d[:4], int(d[5:7])
        v = d[:7]
        ar = "%s %s" % (MONTHS_AR[m - 1], y)
        en = "%s %s" % (MONTHS_EN[m - 1], y)
        sel = ' selected' if v == selected else ''
        out.append('<option value="%s"%s data-ar="%s" data-en="%s">%s</option>' % (v, sel, ar, en, ar))
    return "".join(out)

PAGES = [
    ("", "index", "الرئيسية", "Overview"),
    ("performance", "performance", "الأداء", "Performance"),
    ("decision", "decision", "القرار", "Decision"),
    ("pound", "pound", "الجنيه", "The pound"),
    ("karats", "karats", "العيارات", "Karats"),
    ("retailers", "retailers", "المحلات", "Retailers"),
    ("banks", "banks", "البنوك", "Banks"),
    ("calculator", "calculator", "الحاسبة", "Calculator"),
]


def e(s):
    return html.escape(s, quote=True)


def nav(active):
    out = []
    for slug, key, ar, en in PAGES:
        cur = ' aria-current="page"' if key == active else ""
        href = "/" if slug == "" else "/" + slug
        out.append('<a href="%s"%s data-ar="%s" data-en="%s">%s</a>' % (href, cur, e(ar), e(en), e(ar)))
    return "".join(out)


def json_ld(key, title_ar, desc_ar, page_url):
    import json as _j
    site = {"@type": "WebSite", "name": SITE["name_ar"], "alternateName": SITE["name_en"],
            "url": "https://dahab-dollar.vercel.app/", "inLanguage": ["ar", "en"]}
    page = {"@type": "WebPage", "name": "%s · %s" % (title_ar, SITE["name_ar"]), "url": page_url,
            "description": desc_ar, "inLanguage": "ar", "isPartOf": site}
    blocks = [site, page] if key == "index" else [page]
    out = []
    for blk in blocks:
        blk = dict(blk); blk["@context"] = "https://schema.org"
        out.append('<script type="application/ld+json">%s</script>' % _j.dumps(blk, ensure_ascii=False))
    return "".join(out)


def shell(key, title_ar, title_en, desc_ar, desc_en, body, page_url=""):
    return """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{ta} · {na}</title>
<meta name="description" content="{da}">
<meta property="og:title" content="{ta} · {na}">
<meta property="og:description" content="{da}">
<meta property="og:type" content="website">
<meta property="og:url" content="{cu}">
<meta property="og:site_name" content="{na}">
<meta property="og:locale" content="ar_EG">
<meta property="og:image" content="https://dahab-dollar.vercel.app/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{ta} · {na}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{ta} · {na}">
<meta name="twitter:description" content="{da}">
<meta name="twitter:image" content="https://dahab-dollar.vercel.app/og.png">
<link rel="canonical" href="{cu}">
{ld}
<meta name="theme-color" content="#F6F2E9">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/favicon.svg">
<script>(function(){{try{{if(localStorage.getItem("sabika-theme")==="dark"){{document.documentElement.setAttribute("data-theme","dark");}}}}catch(e){{}}}})();</script>
<style>{css}</style>
</head>
<body>
<div class="shell">
<a class="skip" href="#main" data-ar="روح للمحتوى" data-en="skip to content">روح للمحتوى</a>
<div class="topbar">
  <div class="brand"><span class="mark"></span><span data-ar="{na}" data-en="{ne}">{na}</span><small data-ar="{ga}" data-en="{ge}">{ga}</small></div>
  <nav class="nav">{nav}</nav>
  <div class="lang"><button data-lang="ar" aria-pressed="true">عربي</button><button data-lang="en" aria-pressed="false">EN</button></div>
  <button id="theme-btn" class="theme" type="button" aria-pressed="false" data-ar="ليلي" data-en="Dark">ليلي</button>
</div>
{body}
<footer class="footer">
  <div data-ar-html="{fa_ar}" data-en-html="{fa_en}">{fa_ar_plain}</div>
  <div data-ar-html="{fb_ar}" data-en-html="{fb_en}">{fb_ar}</div>
</footer>
</div>
<script>window.SABIKA_SNAPSHOT = {snap};</script>
<script src="/assets/app.js"></script>
</body>
</html>""".format(
        ta=e(title_ar), na=e(SITE["name_ar"]), ne=e(SITE["name_en"]), da=e(desc_ar),
        ld=json_ld(key, title_ar, desc_ar, page_url),
        ga=e(SITE["tag_ar"]), ge=e(SITE["tag_en"]), css=CSS, nav=nav(key), body=body, cu=page_url,
        snap=json.dumps(SNAP, ensure_ascii=False),
        fa_ar=e('أسعار الدهب والدولار من <a href="https://getdaleelak.com" rel="noopener">دليلَك · getdaleelak.com</a>. الأرقام استرشادية وليست نصيحة مالية.'),
        fa_en=e('Gold and dollar prices from <a href="https://getdaleelak.com" rel="noopener">Daleelak · getdaleelak.com</a>. Figures are indicative, not financial advice.'),
        fa_ar_plain='أسعار الدهب والدولار من <a href="https://getdaleelak.com" rel="noopener">دليلَك · getdaleelak.com</a>. الأرقام استرشادية وليست نصيحة مالية.',
        fb_ar=e('التاريخ: نهايات الشهور من BIS و CBE و Gramaty و COMEX.'),
        fb_en=e('History: month-end closes from BIS, CBE, Gramaty and COMEX.'),
    )


def band(no, ar_title, en_title, ar_sub, en_sub, page="index"):
    art = CHARTS.get(page, {}).get("art") or CHARTS["index"]["art"]
    art_inner = art[art.find(">") + 1:] if art else ""
    return """<header class="banner">
<div class="art">%s</div>
<div class="row"><div class="titles">
<span class="pill"><span class="dot"></span><span data-ar="مصر · دهب × دولار · صفحة %d/7" data-en="Egypt · gold × dollar · page %d/7">مصر · دهب × دولار · صفحة %d/7</span></span>
<span id="fresh-badge" class="freshtag" role="status" aria-live="polite">—</span>
<h1 data-ar="%s" data-en="%s">%s</h1>
<p class="ar" lang="ar" dir="rtl"><span data-ar="%s" data-en="%s">%s</span></p>
<p class="sub" data-ar="%s" data-en="%s">%s</p>
</div></div></header>""" % (art_inner, no, no, no, e(ar_title), e(en_title), e(ar_title),
                            e(SITE["tag_ar"]), e(SITE["tag_en"]), e(SITE["tag_ar"]),
                            e(ar_sub), e(en_sub), e(ar_sub))


def kpi(ar_label, en_label, live, unit, ar_foot, en_foot, cls=""):
    u = '<span class="u">%s</span>' % unit if unit else ""
    return ('<div class="card tight"><div class="kpi-label" data-ar="%s" data-en="%s">%s</div>'
            '<div class="kpi-value %s"><span data-live="%s">—</span>%s</div>'
            '<div class="kpi-foot" data-ar="%s" data-en="%s">%s</div></div>'
            % (e(ar_label), e(en_label), e(ar_label), cls, live, u, e(ar_foot), e(en_foot), e(ar_foot)))


SRC = ('<div class="src"><span data-ar="الأسعار من" data-en="Prices from">الأسعار من</span> '
       '<a href="https://getdaleelak.com" rel="noopener">getdaleelak.com</a>'
       '<span>·</span><span data-ar="آخر تحديث" data-en="as of">آخر تحديث</span> <span data-live="asOf">—</span>'
       '<span>·</span><span data-live="source">—</span>'
       '<span>·</span><span data-ar="استرشادي، ليس نصيحة مالية" data-en="indicative, not financial advice">استرشادي، ليس نصيحة مالية</span><span aria-hidden="true">·</span><span data-ar="الأرقام دي بتقرب لك السعر، مش عرض بيع مننا" data-en="these figures are an estimate, not an offer to sell">الأرقام دي بتقرب لك السعر، مش عرض بيع مننا</span></div>')


def card(ar_t, en_t, ar_s, en_s, inner, span="s12"):
    sub = '<div class="card-s" data-ar="%s" data-en="%s">%s</div>' % (e(ar_s), e(en_s), e(ar_s)) if ar_s else ""
    return ('<section class="card %s"><div class="card-h"><div><div class="card-t" data-ar="%s" data-en="%s">%s</div>%s</div></div>%s%s</section>'
            % (span, e(ar_t), e(en_t), e(ar_t), sub, inner, SRC))


import re as _re


def _plain_ticks(svg):
    """Axis ticks like 8k read as a number everyone knows: 8,000."""
    def one(m):
        v = float(m.group(1))
        n = int(round(v * 1000))
        return ">%s<" % format(n, ",d")
    return _re.sub(r">(\d+(?:\.\d+)?)k<", one, svg)


LIGHT_CHART = [
    ("#34C08A", "#0C7350"),   # emerald line
    ("#2F6B54", "#B7DED1"),   # emerald area fill
    ("#1B3A2E", "#D6EBE3"),   # deep green fill
    ("#E9B75C", "#8A5F0B"),   # gold line
    ("#FFD489", "#7E5608"),   # bright gold
    ("#C08E3F", "#8A5F0B"),   # mid gold
    ("#B98431", "#8A5F0B"),
    ("#8A6226", "#EFE3C6"),   # gold area fill
    ("#FFE3AE", "#6B4B08"),   # pale gold text
    ("#FFF6DF", "#5A4306"),   # palest gold text
    ("#6A7280", "#5A6270"),   # axis text
    ("#8FA3B8", "#3C5164"),   # slate
    ("rgba(255,255,255,.28)", "rgba(17,20,25,.30)"),
    ("rgba(255,255,255,.22)", "rgba(17,20,25,.24)"),
    ("rgba(255,255,255,.13)", "rgba(17,20,25,.16)"),
    ("rgba(255,255,255,.07)", "rgba(17,20,25,.10)"),
]


def light_svg(svg):
    for a, b in LIGHT_CHART:
        svg = svg.replace(a, b)
    # both variants live in one document, so gradient ids must not collide
    svg = _re.sub(r'id="([^"]+)"', r'id="l-\1"', svg)
    svg = _re.sub(r'url\(#([^)]+)\)', r'url(#l-\1)', svg)
    # a gradient stroke on the gold line does not paint reliably once the chart is
    # scaled down on phones, and the light gradient is a single tone anyway: use it flat
    svg = svg.replace('stroke="url(#l-gLine)"', 'stroke="#8A5F0B"')
    return svg


def chart_block(i, span, ar_t, en_t, ar_s, en_s, page="index"):
    ch = CHARTS.get(page, {}).get("charts", [])
    svg = _plain_ticks(ch[i]) if i < len(ch) else ""
    if not svg:
        return ""
    svg = (svg.replace('<div class="chart">', '<div class="chart theme-d">', 1)
           + light_svg(svg).replace('<div class="chart">', '<div class="chart theme-l">', 1))
    return ('<section class="card %s"><div class="card-h"><div><div class="card-t" data-ar="%s" data-en="%s">%s</div>'
            '<div class="card-s" data-ar="%s" data-en="%s">%s</div></div></div>%s'
            '<div class="scrollhint" data-ar="اسحب الشارت جانبًا" data-en="swipe the chart sideways">اسحب الشارت جانبًا</div></section>'
            % (span, e(ar_t), e(en_t), e(ar_t), e(ar_s), e(en_s), e(ar_s), svg))


def table(headers, body_id):
    def cls(h):
        c = "num" if h[2] else ""
        if len(h) > 3 and h[3]:
            c = (c + " opt").strip()
        return c
    th = "".join('<th scope="col" class="%s" data-ar="%s" data-en="%s">%s</th>'
                 % (cls(h), e(h[0]), e(h[1]), e(h[0])) for h in headers)
    return '<div class="tablewrap"><table class="data"><thead><tr>%s</tr></thead><tbody id="%s"></tbody></table></div>' % (th, body_id)


def pct_change(a, b):
    return (a / b - 1) if b else None


first, last = ROWS[0], ROWS[-1]
chg = {k: pct_change(last[k], first[k]) for k in ("g21", "oz", "usd")}
PAGES_HTML = {}

# ---------- 1 overview
body = band(1, "الدهب والدولار في مصر", "Egypt gold & the dollar",
            "من %s إلى %s · نهايات شهور وأيام · أسعار مباشرة" % (FIRST_AR, LAST_AR),
            "%s to %s · month-ends and recent days · live prices" % (FIRST_EN, LAST_EN))
body += '<main class="grid"><div class="row5">'
body += kpi("جرام دهب عيار ٢١", "Gram of 21K gold", "g21", "ج/جم", "أرخص سعر تلاقيه لو اشتريتي النهاردة", "cheapest price to buy today", "gold")
body += kpi("جرام دهب عيار ٢٤", "Gram of 24K gold", "g24", "ج/جم", "سعر المعدن الخام، من غير مصنعية", "raw metal, no making charge")
body += kpi("جنيه الدهب", "Gold pound coin", "gpound", "ج", "قطعة وزنها ٨ جرام من عيار ٢١", "an 8-gram 21K coin")
body += kpi("سعر الدهب في العالم بالجنيه", "World gold price in pounds", "world21", "ج/جم", "نفس الجرام، بسعر العالم وبالدولار النهاردة", "the same gram at the world price in today's dollars")
body += kpi("سعر الدولار النهاردة", "Dollar rate today", "usd", "ج", "السعر الرسمي من البنك المركزي", "the official central bank rate", "emerald")
body += '</div>'
body += chart_block(0, "s8", "الدهب 21 بالجنيه مقابل الدولار", "Gold 21K in EGP against USD/EGP",
                    "من %s إلى %s · يومي في آخر ٣٠ يوم" % (FIRST_AR, LAST_AR),
                    "%s to %s · daily for the last 30 days" % (FIRST_EN, LAST_EN))
body += card("الدهب في مصر أغلى من العالم بكام؟", "How much dearer is gold in Egypt?",
             "الفرق بين سعرنا وسعر العالم، بالمصري", "our price against the world price, in pounds",
             '<div class="kpi-value gold" style="font-size:34px;margin-top:10px"><span data-live="premium">—</span></div>'
             '<div class="note plain" data-live="premium-plain" style="font-size:12px;line-height:1.7;margin-top:8px">—</div>'
             '<div class="note" data-ar-html="السعر المحلي <b><span data-live=&quot;g21&quot;>—</span></b> مقابل <b><span data-live=&quot;world21&quot;>—</span></b> ج/جم لسعر العالم. الفرق هو اللي بتدفعه فوق سعر المعدن." '
             'data-en-html="Local <b><span data-live=&quot;g21&quot;>—</span></b> against a world parity of <b><span data-live=&quot;world21&quot;>—</span></b> EGP per gram. The gap is what you pay above the metal.">'
             'السعر المحلي مقابل سعر العالم.</div>', "s4")
body += chart_block(1, "s12", "السعر المحلي مقابل تعادل الدولار", "Local price against dollar parity",
                    "نفس اللحظة، نفس المصدر", "same feed, same moment")
body += '</main>'
PAGES_HTML["index"] = body

# ---------- 2 performance
body = band(2, "الأداء", "Performance", "من %s إلى %s" % (FIRST_AR, LAST_AR), "%s to %s" % (FIRST_EN, LAST_EN), "performance")
body += '<main class="grid"><div class="row4">'
body += ('<div class="card tight"><div class="kpi-label" data-ar="الدهب بالجنيه غلا قد إيه؟" data-en="How much gold rose in pounds">الدهب بالجنيه غلا قد إيه؟</div>'
         '<div class="kpi-value gold">%+.0f%%</div><div class="kpi-foot" data-ar="من مارس ٢٠١٦ لحد النهاردة" data-en="from March 2016 to today">من مارس ٢٠١٦ لحد النهاردة</div></div>' % (chg["g21"] * 100))
body += ('<div class="card tight"><div class="kpi-label" data-ar="الدهب بالدولار غلا قد إيه؟" data-en="How much gold rose in dollars">الدهب بالدولار غلا قد إيه؟</div>'
         '<div class="kpi-value">%+.0f%%</div><div class="kpi-foot" data-ar="الأونصة = ٣١.١ جرام، الوزن اللي العالم بيتعامل بيه" data-en="an ounce is 31.1 grams, the weight the world trades in">الأونصة = ٣١.١ جرام</div></div>' % (chg["oz"] * 100))
body += ('<div class="card tight"><div class="kpi-label" data-ar="الدولار غلا قد إيه؟" data-en="How much the dollar rose">الدولار غلا قد إيه؟</div>'
         '<div class="kpi-value emerald">%+.0f%%</div><div class="kpi-foot" data-ar="سعر الدولار بالجنيه" data-en="the dollar in pounds">سعر الدولار بالجنيه</div></div>' % (chg["usd"] * 100))
body += ('<div class="card tight"><div class="kpi-label" data-ar="الجنيه رخص قد إيه؟" data-en="How much the pound fell">الجنيه رخص قد إيه؟</div>'
         '<div class="kpi-value">%+.0f%%</div><div class="kpi-foot" data-ar="قيمة الجنيه قدام الدولار" data-en="the pound against the dollar">قيمة الجنيه قدام الدولار</div></div>'
         % (-(chg["usd"] / (1 + chg["usd"])) * 100))
body += '</div>'
body += chart_block(0, "s12", "لو بدأنا بـ 100 جنيه في مارس ٢٠١٦، بقوا كام؟", "If you started with 100 in March 2016, what is it worth?",
                    "الدهب بالجنيه، الدهب بالدولار، والدولار", "gold in pounds, gold in dollars, the dollar", "performance")
body += ('<section class="card s6"><div class="card-h"><div><div class="card-t" data-ar="قارن بين تاريخين" data-en="Compare two dates">قارن بين تاريخين</div>'
         '<div class="card-s" data-ar="عيار 21 · يومي لآخر ٣٠ يوم، وقبل كده نهاية شهر" data-en="21K · daily for the last 30 days, month-end before that">عيار 21، من نهايات الشهور المسجلة</div></div></div>'
         '<div class="calc"><div><label data-ar="من تاريخ" data-en="from">من تاريخ</label><input id="r-from" type="date" min="%s" max="%s" value="%s"></div>'
         '<div><label data-ar="إلى تاريخ" data-en="to">إلى تاريخ</label><input id="r-to" type="date" min="%s" max="%s" value="%s"></div>'
         '<div><label data-ar="لو كنت اشتريتي بـ (جنيه)" data-en="if you had bought with (EGP)">لو كنت اشتريتي بـ</label><input id="r-amount" type="number" inputmode="decimal" min="0" step="1000" value="50000"></div></div>' % (HIST[0]['d'], ROWS[-1]['d'], HIST[-13]['d'], HIST[0]['d'], ROWS[-1]['d'], ROWS[-1]['d']) +
         '<div class="note plain" id="r-sentence" style="font-size:12.5px;line-height:1.7;margin:2px 0 8px">—</div>'
         '<div class="out"><div><span data-ar="غلا قد إيه" data-en="how much it changed">غلا قد إيه</span><b id="r-pct" dir="ltr">—</b></div>'
         '<div><span data-ar="الفرق في الجرام (جنيه)" data-en="change per gram (EGP)">الفرق في الجرام (جنيه)</span><b id="r-abs" dir="ltr">—</b></div>'
         '<div><span data-ar="الخلاصة" data-en="in short">الخلاصة</span><b id="r-verdict" class="verdict">—</b></div></div>'
         '<div class="out"><div><span data-ar="الفلوس اللي حطيتيها (جنيه)" data-en="the money you put in (EGP)">الفلوس اللي حطيتيها (جنيه)</span><b id="r-amt-start">—</b></div>'
         '<div><span data-ar="بقت كام (جنيه)" data-en="what it is worth now (EGP)">بقت كام (جنيه)</span><b id="r-amt-end">—</b></div>'
         '<div><span data-ar="الربح أو الخسارة (جنيه)" data-en="gain or loss (EGP)">الربح أو الخسارة (جنيه)</span><b id="r-amt-gain" dir="ltr">—</b></div></div>'
         '<div class="note" id="r-res" data-ar="دليلَك بيوفر آخر ٣٠ يوم يوم بيوم، فالتواريخ جوّه الفترة دي بتتحسب يومي. قبل كده بنستخدم نهايات الشهور (١٣٠ نقطة من مارس ٢٠١٦)، والتاريخ اللي تحت النتيجة بيقول أي دقة استخدمناها." '
         'data-en="Daleelak gives the last 30 days day by day, so dates inside that window are daily. Before it we use month-end closes (130 points since March 2016), and the line under the result says which resolution was used.">'
         'الدقة بتتغير حسب التاريخ.</div>'
         '<div class="src"><a href="https://getdaleelak.com" rel="noopener">getdaleelak.com</a><span>·</span>'
         '<span data-ar="استرشادي، ليس نصيحة مالية" data-en="indicative, not financial advice">استرشادي، ليس نصيحة مالية</span><span aria-hidden="true">·</span><span data-ar="الأرقام دي بتقرب لك السعر، مش عرض بيع مننا" data-en="these figures are an estimate, not an offer to sell">الأرقام دي بتقرب لك السعر، مش عرض بيع مننا</span></div></section>')
body += ('<section class="card s6"><div class="card-h"><div><div class="card-t" data-ar="آخر ٣٠ يوم" data-en="Last 30 days">آخر ٣٠ يوم</div>'
         '<div class="card-s" data-ar="يومي، من سلسلة دليلَك الحية" data-en="daily, from the live Daleelak series">يومي، من سلسلة دليلَك الحية</div></div></div>'
         '<div class="out" style="grid-template-columns:1fr 1fr"><div><span data-ar="من" data-en="from">من</span><b id="d-from" style="font-size:15px">—</b></div>'
         '<div><span data-ar="إلى" data-en="to">إلى</span><b id="d-to" style="font-size:15px">—</b></div></div>'
         '<div class="out" style="grid-template-columns:1fr 1fr"><div><span data-ar="غلا قد إيه" data-en="how much it changed">غلا قد إيه</span><b id="d-pct" dir="ltr">—</b></div>'
         '<div><span data-ar="الفرق في الجرام (جنيه)" data-en="change per gram (EGP)">الفرق في الجرام (جنيه)</span><b id="d-abs" dir="ltr">—</b></div></div>'
         '<div class="note" data-ar="دي أعلى دقة عندنا: ٣٠ يوم بس، وهي الفترة الوحيدة اللي بنقدر نحسبها يوم بيوم من المصدر." '
         'data-en="This is the finest resolution we have: 30 days, the only window the source gives us day by day.">'
         'دي أعلى دقة عندنا: ٣٠ يوم بس.</div>'
         '<div class="src"><a href="https://getdaleelak.com" rel="noopener">getdaleelak.com</a><span>·</span>'
         '<span data-live="asOf">—</span><span>·</span>'
         '<span data-ar="استرشادي، ليس نصيحة مالية" data-en="indicative, not financial advice">استرشادي، ليس نصيحة مالية</span><span aria-hidden="true">·</span><span data-ar="الأرقام دي بتقرب لك السعر، مش عرض بيع مننا" data-en="these figures are an estimate, not an offer to sell">الأرقام دي بتقرب لك السعر، مش عرض بيع مننا</span></div></section>')
body += '</main>'
PAGES_HTML["performance"] = body

# ---------- 3 decision
body = band(3, "القرار", "Decision", "دهب بالجنيه ولا دولار", "gold in pounds or dollars", "decision")
body += '<main class="grid"><div class="row4">'
body += kpi("الدهب في مصر أغلى من العالم", "Dearer than the world", "premium", "", "الفرق عن سعر العالم", "against the world price", "gold")
body += kpi("جرام دهب عيار ٢١", "Gram of 21K gold", "g21", "ج/جم", "أرخص سعر تدفعيه", "cheapest price you pay")
body += kpi("سعر الدولار النهاردة", "Dollar rate today", "usd", "", "السعر الرسمي", "official rate")
body += kpi("سعر الدهب في العالم بالجنيه", "World gold price in pounds", "world21", "ج/جم", "نفس الجرام بسعر العالم", "same gram, world price")
body += '</div>'
body += chart_block(0, "s12", "الدهب في مصر أغلى من العالم بكام؟ من مارس ٢٠٢٤", "How much dearer is Egyptian gold? since March 2024",
                    "نهايات الشهور", "month-end closes", "decision")
body += card("يعني إيه الفرق ده؟", "What does this gap mean?", "", "",
             '<div class="note" data-ar="لما الفرق يبقى كبير، يبقى الدهب في مصر غالي عن سعره في العالم. ولما يبقى قريب من الصفر، يبقى سعره قريب من سعر المعدن نفسه. والفرق ده مش مكسب ولا خسارة، هو الفلوس اللي بتخسريها لو اشتريتي وبعتي في نفس اليوم." '
             'data-en="A wide premium means local gold is expensive against the metal; near zero means it trades close to the metal. It is not profit or loss, it is the cost of entering and leaving the local market.">'
             'لما الفرق يبقى عالي، الدهب المحلي غالي عن سعر المعدن العالمي.</div>')
body += '</main>'
PAGES_HTML["decision"] = body

# ---------- 4 pound
body = band(4, "الجنيه", "The pound", "الدولار بكام جنيه النهاردة، وكل بنك بيسعّر إزاي", "what a dollar costs today, counter by counter", "pound")
body += '<main class="grid"><div class="row4">'
body += kpi("سعر الدولار النهاردة", "Dollar rate today", "usd", "", "السعر الرسمي من البنك المركزي", "the official central bank rate", "emerald")
body += kpi("البنك بيبيع لك الدولار بكام؟", "What a bank charges you", "usdSell", "", "السعر اللي بتدفعيه", "the price you pay")
body += kpi("أرخص سعر تشتري بيه الدولار", "Cheapest dollar to buy", "lowAsk", "", "أرخص بنك", "cheapest counter")
body += kpi("أعلى سعر تبيع بيه الدولار", "Best price to sell a dollar", "highBid", "", "أغلى بنك", "best counter")
body += '</div>'
body += chart_block(0, "s12", "الدولار مقابل الجنيه", "The dollar against the pound",
                    "نهايات الشهور من مارس 2016", "month-end closes since March 2016", "pound")
body += '</main>'
PAGES_HTML["pound"] = body

# ---------- 5 karats + calculators
body = band(5, "العيارات والحجم", "Karats and sizes", "الأربع عيارات، وجنيه الدهب، وحاسبة التكلفة",
            "the four karats, the gold pound, and the cost calculator")
body += '<main class="grid"><div class="row4">'
body += kpi("عيار 24", "24 karat", "g24", "ج/جم", "السعر الخام", "fine gold", "gold")
body += kpi("عيار 21", "21 karat", "g21", "ج/جم", "الأكثر تداولًا", "most traded")
body += kpi("عيار 18", "18 karat", "g18", "ج/جم", "من المصدر مباشرة", "straight from the feed")
body += kpi("جنيه دهب", "Gold pound", "gpound", "ج", "٨ جرام عيار ٢١", "8 g of 21K")
body += '</div>'
body += card("حاسبة الدهب", "Gold calculator", "الجرامات والعيار، والتكلفة بأقل سعر بيع", "grams and karat, priced at the cheapest ask",
             '<div class="calc">'
             '<div><label data-ar="الجرامات" data-en="grams">الجرامات</label><input id="c-grams" type="number" inputmode="decimal" value="10" min="0" step="0.5"></div>'
             '<div><label data-ar="العيار" data-en="karat">العيار</label><select id="c-karat"><option value="24">24</option><option value="21" selected>21</option><option value="18">18</option></select></div>'
             '<div><label data-ar="العملة" data-en="currency">العملة</label><input id="c-cur" value="جنيه مصري" disabled></div>'
             '</div><div class="note plain" id="c-sentence" data-live="c-sentence" style="font-size:12.5px;line-height:1.7;margin:2px 0 8px">—</div><div class="out">'
             '<div><span data-ar="تكلفة الشراء (جنيه)" data-en="cost to buy (EGP)">تكلفة الشراء (جنيه)</span><b id="c-cost" dir="ltr">—</b></div>'
             '<div><span data-ar="سعر إعادة البيع (جنيه)" data-en="sell back (EGP)">سعر إعادة البيع (جنيه)</span><b id="c-sell" dir="ltr">—</b></div>'
             '<div><span data-ar="الفرق (جنيه)" data-en="the spread (EGP)">الفرق (جنيه)</span><b data-live="sellerGap">—</b></div>'
             '</div><div class="note" data-ar="الشراء بأقل سعر بيع متاح، والبيع بأعلى سعر شراء، بنفس اللحظة. المصنعية والدمغة مش محسوبين. الأرقام دي بتقرب لك السعر." '
             'data-en="Buying at the cheapest ask, selling at the best bid, same moment. Making charges and hallmark fees are not included. Indicative.">'
             'الشراء بأقل سعر بيع متاح، والبيع بأعلى سعر شراء. المصنعية مش محسوبة.</div>', "s6")
body += card("فاحص المصنعية", "Making-charge checker", "السعر اللي قاله المحل ناقص قيمة المعدن", "the quoted price minus the metal value",
             '<div class="calc">'
             '<div><label data-ar="السعر المطلوب" data-en="quoted price">السعر المطلوب</label><input id="c-quote" type="number" inputmode="decimal" value="65000" min="0" step="50"></div>'
             '<div><label data-ar="الجرامات" data-en="grams">الجرامات</label><input id="c-mgrams" type="number" inputmode="decimal" value="10" min="0" step="0.5"></div>'
             '<div><label data-ar="العيار" data-en="karat">العيار</label><select id="c-mkarat"><option value="24">24</option><option value="21" selected>21</option><option value="18">18</option></select></div>'
             '</div><div class="note plain" id="c-mc-sentence" data-live="c-mc-sentence" style="font-size:12.5px;line-height:1.7;margin:2px 0 8px">—</div><div class="out">'
             '<div><span data-ar="قيمة المعدن (جنيه)" data-en="metal value (EGP)">قيمة المعدن (جنيه)</span><b id="c-metal" dir="ltr">—</b></div>'
             '<div><span data-ar="المصنعية (جنيه)" data-en="making charge (EGP)">المصنعية (جنيه)</span><b id="c-charge" dir="ltr">—</b></div>'
             '<div><span data-ar="نسبة من المعدن" data-en="of metal value">نسبة من المعدن</span><b id="c-pct" dir="ltr">—</b></div>'
             '<div><span data-ar="الخلاصة" data-en="in short">الخلاصة</span><b id="c-verdict" class="verdict">—</b></div>'
             '</div><div class="note" data-ar="بنحسب قيمة المعدن كده: الجرامات × سعر جرام ٢١ × (العيار ÷ ٢١). الضريبة والدمغة مش جوّه الحساب." '
             'data-en="The metal value is the grams times the 21K gram price times karat ÷ 21. VAT and hallmark fees are not in that number.">'
             'بنحسب قيمة المعدن من الجرامات وسعر جرام ٢١ والعيار. الضريبة والدمغة مش جوّه الحساب.</div>', "s6")
body += card("المصنعية: إيه الطبيعي في مصر", "Making charge: what counts as normal in Egypt",
             "الأرقام اللي التجار بيحسبوها، مش نسبة رسمية", "what traders were reported charging, not an official rate",
             '<div class="note" style="font-size:12px;line-height:1.7">'
             '<span data-ar-html="شعبة الذهب في اتحاد الغرف التجارية بتقول إن <b>مفيش نسبة ثابتة</b> للمصنعية، وإن كل قطعة ليها تكلفة. اللي اتنشر عن اللي التجار بياخدوه: <b>٤٪ إلى ٦٪</b> من سعر الجرام، وبعضهم <b>٧٪</b>، وحد أقصى اتكلموا عنه <b>١٠٪</b> (إيجي إن، ٢٠ مايو ٢٠٢٥). ومصدر تاني بيقول إن المصنعية في العادة <b>حوالي ١٠٪</b> من قيمة القطعة، وإن ضريبة القيمة المضافة ١٤٪ بتتحسب على المصنعية بس (الدستور، ٢٦ مايو ٢٠٢٥).">'
             'مفيش نسبة ثابتة للمصنعية، والأرقام المنشورة بين ٤٪ و١٠٪.</span></div>'
             '<table class="data" style="margin-top:10px"><thead><tr>'
             '<th scope="col" data-ar="المصنعية قد إيه من تمن المعدن؟" data-en="how much of the metal price?">المصنعية قد إيه من تمن المعدن؟</th>'
             '<th scope="col" data-ar="ده معناه إيه؟" data-en="what it means">ده معناه إيه؟</th></tr></thead><tbody>'
             '<tr><td>أقل من ٤٪</td><td data-ar="منخفضة" data-en="low">منخفضة</td></tr>'
             '<tr><td>٤٪ – ٧٪</td><td data-ar="معتادة" data-en="typical">معتادة</td></tr>'
             '<tr><td>٧٪ – ١٠٪</td><td data-ar="أعلى من المعتاد" data-en="above typical">أعلى من المعتاد</td></tr>'
             '<tr><td data-ar="أكتر من ١٠٪" data-en="over 10%">أكتر من ١٠٪</td><td data-ar="مرتفعة" data-en="high">مرتفعة</td></tr>'
             '</tbody></table>'
             '<div class="note" data-ar="التقييم ده مقارنة بالأرقام المنشورة، مش حكم على محل معين. النسبة هنا من قيمة المعدن عند أقل سعر بيع، والمصادر بتحسبها ساعات من قيمة القطعة الكاملة، فالفرق بيبان." '
             'data-en="This reading compares against published figures, not a judgment on any shop. The share here is of the metal value at the cheapest ask; sources sometimes quote it against the whole piece, so the two are not identical.">'
             'التقييم مقارنة بالأرقام المنشورة، مش حكم على محل معين.</div>'
             '<div class="src"><a href="https://www.egyin.com/article/44432/" rel="noopener">إيجي إن · ٢٠ مايو ٢٠٢٥</a>'
             '<a href="https://www.dostor.org/5084049" rel="noopener">الدستور · ٢٦ مايو ٢٠٢٥</a></div>')
body += '</main>'
PAGES_HTML["karats"] = body

# ---------- 6 retailers
body = band(6, "المحلات", "Retailers", "بتدفعي كام لو اشتريتي، وبتقبضي كام لو بعتي", "what you pay, and what you get back")
body += '<main class="grid"><div class="row4">'
body += kpi("أرخص سعر تدفعيه", "Lowest price you pay", "sellerAsk", "ج/جم", "أرخص محل", "cheapest shop", "gold")
body += kpi("أعلى سعر تقبضيه", "Best price you get", "sellerBid", "ج/جم", "أعلى سعر", "highest offer")
body += kpi("الفرق بينهم", "The difference", "sellerGap", "ج/جم", "اللي بتخسريه لو اشتريتي وبعتي على طول", "what you lose buying and selling at once")
body += kpi("عدد المحلات", "Shops compared", "sellerCount", "", "اللي بنقارنهم", "in the comparison")
body += '</div>'
body += card("أسعار المحلات الآن", "Shop prices now", "أول عمود: المحل بيديك كام. تاني عمود: المحل بياخد منك كام", "first column: what the shop pays you. second: what it charges you",
             table([("المحل", "Shop", 0, 0), ("المحل بيديك كام", "Shop pays you", 1, 0), ("المحل بياخد كام", "Shop charges you", 1, 0), ("الفرق", "Difference", 1, 1)], "seller-rows"), "s12")
body += '</main>'
PAGES_HTML["retailers"] = body

# ---------- 7 banks + dollar calculator
body = band(7, "الدولار في البنوك", "The dollar at the banks", "كل بنك، وأرخص وأغلى سعر", "every counter, cheapest and dearest")
body += '<main class="grid"><div class="row4">'
body += kpi("عدد البنوك", "Counters", "bankCount", "", "في المصدر", "in the feed")
body += kpi("أرخص سعر تشتري بيه الدولار", "Cheapest dollar to buy", "lowAsk", "", "أرخص بنك", "cheapest counter", "gold")
body += kpi("أعلى سعر تبيع بيه الدولار", "Best price to sell a dollar", "highBid", "", "أغلى بنك", "best counter")
body += kpi("الفرق بينهم", "The difference", "bankGap", "", "على كل دولار", "per dollar")
body += '</div>'
body += card("أسعار البنوك الآن", "Bank rates now", "مرتبة من أرخص سعر تقدر تشتري بيه الدولار", "sorted by the cheapest dollar you can buy",
             table([("#", "#", 1, 1), ("البنك", "Bank", 0, 0), ("البنك بيشتري منك", "Bank buys from you", 1, 0), ("البنك بيبيع لك", "Bank sells to you", 1, 0), ("الفرق", "Difference", 1, 1)], "bank-rows"), "s8")
body += card("حاسبة الدولار", "Dollar calculator", "الفرق بين أرخص وأغلى بنك", "the gap between the cheapest and dearest counter",
             '<div class="calc" style="grid-template-columns:1fr"><div><label data-ar="عدد الدولارات" data-en="dollars">عدد الدولارات</label>'
             '<input id="c-dollars" type="number" inputmode="decimal" value="1000" min="0" step="100"></div></div>'
             '<div class="out" style="grid-template-columns:1fr">'
             '<div><span data-ar="بأرخص بنك" data-en="at the cheapest">بأرخص بنك</span><b id="c-best">—</b></div>'
             '<div><span data-ar="بأغلى بنك" data-en="at the dearest">بأغلى بنك</span><b id="c-worst">—</b></div>'
             '<div><span data-ar="الفرق" data-en="the difference">الفرق</span><b id="c-diff">—</b></div></div>'
             '<div class="note" data-ar="بنضرب عدد الدولارات في سعر البيع عند البنك، يعني السعر اللي بتشتري بيه الدولار. الفرق هو اللي بتوفريه لو رحت لأرخص بنك بدل أغلى بنك." data-en="Dollars times the bank selling rate, the price you pay to buy dollars. The difference is what you save going to the cheapest counter instead of the dearest.">بنضرب عدد الدولارات في سعر البيع عند البنك، يعني السعر اللي بتشتري بيه الدولار. الفرق هو اللي بتوفريه لو رحت لأرخص بنك بدل أغلى بنك.</div>', "s4")
body += '</main>'
PAGES_HTML["banks"] = body


# ---------- 8 calculator ----------
body = band(8, "الحاسبة", "Calculator", "اشتريت امتى وبعت امتى، والمصنعية اللي دفعتـها",
            "the buy date, the sell date, and the making charge you paid")
body += '<main class="grid">'
body += ('<section class="card s6"><div class="card-h"><div><div class="card-t" data-ar="اشتريتي وبعتي بكام؟" data-en="What did you pay and get?">اشتريتي وبعتي بكام؟</div>'
         '<div class="card-s" data-ar="بنملا السعر من تاريخنا، وتقدري تغيّريه باللي دفعتيـه فعلًا" data-en="we fill the price from our history, and you can replace it with what you actually paid">بنملا السعر من تاريخنا، وتقدري تغيّريه</div></div></div>'
         '<div class="calc"><div><label data-ar="اشتريتي امتى؟" data-en="when did you buy?">اشتريتي امتى؟</label><input id="sb-buy-date" type="date" min="%s" max="%s" value="%s"></div>' % (HIST[0]['d'], ROWS[-1]['d'], HIST[-13]['d']) + ''
         '<div><label data-ar="دفعتي كام في الجرام؟" data-en="what did you pay per gram?">دفعتي كام في الجرام؟</label><input id="sb-buy-price" type="number" inputmode="decimal" min="0" step="1"></div>'
         '<div><label data-ar="باعتي امتى؟" data-en="when did you sell?">باعتي امتى؟</label><input id="sb-sell-date" type="date" min="%s" max="%s" value="%s"></div>' % (HIST[0]['d'], ROWS[-1]['d'], ROWS[-1]['d']) + ''
         '<div><label data-ar="بعتي الجرام بكام؟" data-en="what did you get per gram?">بعتي الجرام بكام؟</label><input id="sb-sell-price" type="number" inputmode="decimal" min="0" step="1"></div>'
         '<div><label data-ar="الوزن كام جرام؟" data-en="how many grams?">الوزن كام جرام؟</label><input id="sb-grams" type="number" inputmode="decimal" min="0" step="0.5" value="10"></div>'
         '<div><label data-ar="العيار" data-en="karat">العيار</label><select id="sb-karat"><option value="24">24</option><option value="21" selected>21</option><option value="18">18</option></select></div>'
         '</div>'
         '<div class="note" data-ar="سعر الشراء هو اللي دفعته فعلًا للجرام (شامل المصنعية)، وسعر البيع هو اللي هتقبضه. سعر المعدن بنحسبه من تاريخنا لنفس الشهر والعيار." '
         'data-en="The buy price is what you actually paid per gram, making charge included; the sell price is what you get. The metal price comes from our history for that month and karat.">'
         'سعر الشراء هو اللي دفعته فعلًا للجرام، شامل المصنعية.</div>'
         '<div class="src"><a href="https://getdaleelak.com" rel="noopener">getdaleelak.com</a><span>·</span>'
         '<span data-ar="استرشادي، ليس نصيحة مالية" data-en="indicative, not financial advice">استرشادي، ليس نصيحة مالية</span><span aria-hidden="true">·</span><span data-ar="الأرقام دي بتقرب لك السعر، مش عرض بيع مننا" data-en="these figures are an estimate, not an offer to sell">الأرقام دي بتقرب لك السعر، مش عرض بيع مننا</span></div></section>')
body += ('<section class="card s6"><div class="card-h"><div><div class="card-t" data-ar="النتيجة بالفلوس" data-en="The result in money">النتيجة بالفلوس</div>'
         '<div class="card-s" data-ar="كسبتي ولا خسرتي، والمصنعية باينة لوحدها" data-en="whether you made or lost, with the making charge shown on its own">كسبتي ولا خسرتي، والمصنعية باينة لوحدها</div></div></div>'
         '<div class="note plain" id="sb-sentence" style="font-size:12.5px;line-height:1.7;margin:2px 0 8px">—</div>'
         '<div class="out" style="grid-template-columns:1fr 1fr"><div><span data-ar="قيمة المعدن وقت الشراء (جنيه)" data-en="metal value when bought (EGP)">قيمة المعدن وقت الشراء (جنيه)</span><b id="sb-metal-buy">—</b></div>'
         '<div><span data-ar="اللي دفعته (جنيه)" data-en="what you paid (EGP)">اللي دفعته (جنيه)</span><b id="sb-paid">—</b></div></div>'
         '<div class="out" style="grid-template-columns:1fr 1fr"><div><span data-ar="المصنعية (جنيه)" data-en="making charge (EGP)">المصنعية (جنيه)</span><b id="sb-mc">—</b></div>'
         '<div><span data-ar="نسبتها من المعدن (٪)" data-en="share of metal (%)">نسبتها من المعدن (٪)</span><b id="sb-mcpct" dir="ltr">—</b></div></div>'
         '<div class="out" style="grid-template-columns:1fr 1fr"><div><span data-ar="قيمة المعدن وقت البيع (جنيه)" data-en="metal value when sold (EGP)">قيمة المعدن وقت البيع (جنيه)</span><b id="sb-metal-sell">—</b></div>'
         '<div><span data-ar="اللي قبضته (جنيه)" data-en="what you got (EGP)">اللي قبضته (جنيه)</span><b id="sb-got">—</b></div></div>'
         '<div class="out" style="grid-template-columns:1fr 1fr"><div><span data-ar="الربح أو الخسارة (جنيه)" data-en="profit or loss (EGP)">الربح أو الخسارة (جنيه)</span><b id="sb-profit" dir="ltr">—</b></div>'
         '<div><span data-ar="النسبة" data-en="percent">النسبة</span><b id="sb-profitpct" dir="ltr">—</b></div></div>'
         '<div class="out" style="grid-template-columns:1fr"><div><span data-ar="الحكم على المصنعية" data-en="making-charge reading">الحكم على المصنعية</span><b id="sb-verdict" class="verdict">—</b></div></div>'
         '<div class="note" data-ar="الربح محسوب على السعرين اللي كتبتهم، فالمصنعية اللي دفعتها وقت الشراء داخلة في الحساب. الضريبة والدمغة مش مفصولة، والمقارنة بين الشهرين بالسعر اللي كتبته مش بسعر السوق." '
         'data-en="Profit is computed from the two prices you entered, so the making charge you paid is already inside it. VAT and hallmark fees are not separated, and the comparison uses your prices, not the market.">'
         'المصنعية اللي دفعتها وقت الشراء داخلة في الحساب.</div></section>')
body += card("إزاي بنحسب", "How we compute", "الخطوات بالأرقام، بدون تقريب مخفي", "the steps, with nothing hidden",
             '<div class="note" style="font-size:12px;line-height:1.8" data-ar-html="قيمة المعدن = سعر عيار ٢١ في نهاية الشهر × العيار ÷ ٢١ × الجرامات. المصنعية = (سعر الشراء − سعر المعدن للجرام) × الجرامات. الربح = (سعر البيع − سعر الشراء) × الجرامات. كل الأسعار بالجنيه المصري، والتاريخ شهرية، فالسعر بيمثل نهاية الشهر." '
             'data-en-html="Metal value = the 21K month-end price × karat ÷ 21 × grams. Making charge = (buy price − metal price per gram) × grams. Profit = (sell price − buy price) × grams. All figures in EGP, history is monthly, so each price stands for that month end.">'
             'قيمة المعدن = سعر عيار ٢١ × العيار ÷ ٢١ × الجرامات.</div>')
body += '</main>'
PAGES_HTML["calculator"] = body


body = ('<section class="card s6"><div class="card-h"><div><div class="card-t" data-ar="معايا كام وأجيب إيه" data-en="What can I buy">معايا كام وأجيب إيه</div>'
        '<div class="card-s" data-ar="اكتب المبلغ، اختار العيار، وشوف الجرامات وأقرب قطعة" data-en="enter an amount, pick a karat, see grams and the nearest piece">اكتب المبلغ وشوف الجرامات</div></div></div>'
        '<div class="calc"><div><label data-ar="المبلغ" data-en="amount">المبلغ</label><input id="am-amount" type="number" inputmode="decimal" min="0" step="500" value="20000"></div>'
        '<div><label data-ar="العملة" data-en="currency">العملة</label><select id="am-cur"><option value="EGP" selected>جنيه مصري</option><option value="USD">دولار</option></select></div>'
        '<div><label data-ar="العيار" data-en="karat">العيار</label><select id="am-karat"><option value="24">24</option><option value="21" selected>21</option><option value="18">18</option></select></div>'
        '<div><label data-ar="المصنعية المفترضة" data-en="assumed making charge">المصنعية المفترضة</label><select id="am-mc"><option value="0" selected>من غير مصنعية</option><option value="0.04">4%</option><option value="0.06">6%</option><option value="0.08">8%</option><option value="0.10">10%</option></select></div></div>'
        '<div class="out"><div><span data-ar="الجرامات" data-en="grams">الجرامات</span><b id="am-grams">—</b></div>'
        '<div><span data-ar="سعر الجرام المستخدم" data-en="price per gram used">سعر الجرام</span><b id="am-ppu">—</b></div>'
        '<div><span data-ar="سعر الدولار المستخدم" data-en="dollar rate used">سعر الدولار</span><b id="am-fx">—</b></div></div>'
        '<div class="out" style="grid-template-columns:1fr 1fr 1fr 1fr"><div><span data-ar="جرامات" data-en="1g">جرامات</span><b id="am-i1">—</b></div>'
        '<div><span data-ar="سبيكة ٥ جم" data-en="5g bar">سبيكة ٥ جم</span><b id="am-i5">—</b></div>'
        '<div><span data-ar="سبيكة ١٠ جم" data-en="10g bar">سبيكة ١٠ جم</span><b id="am-i10">—</b></div>'
        '<div><span data-ar="جنيه ذهب" data-en="gold pound">جنيه ذهب</span><b id="am-ip">—</b></div></div>'
        '<div class="note" data-ar="الجرامات محسوبة على سعر المعدن الحالي للعيار اللي اخترته. لو اخترت مصنعية، بنقسم على السعر بعد المصنعية. الضريبة (١٤٪ على متوسط المصنعية) والدمغة مش داخلة هنا، وتفاصيلهم في كارت المصنعية تحت. الجنيه الذهب = ٨ جرام عيار ٢١." '
        'data-en="Grams are computed from the current metal price for the karat you picked. If you pick a making charge, we divide by the price after it. VAT (14% on the agreed average making charge) and the hallmark fee are not included here; see the making-charge card below. A gold pound is 8 grams of 21K.">'
        'الجرامات على سعر المعدن، من غير ضريبة ولا دمغة.</div>'
        '<div class="src"><a href="https://getdaleelak.com" rel="noopener">getdaleelak.com</a><span>·</span>'
        '<span data-ar="استرشادي، ليس نصيحة مالية" data-en="indicative, not financial advice">استرشادي، ليس نصيحة مالية</span><span aria-hidden="true">·</span><span data-ar="الأرقام دي بتقرب لك السعر، مش عرض بيع مننا" data-en="these figures are an estimate, not an offer to sell">الأرقام دي بتقرب لك السعر، مش عرض بيع مننا</span></div></section>')

body += ('<section class="card s6"><div class="card-h"><div><div class="card-t" data-ar="السبائك بأوزانها" data-en="Bullion by weight">السبائك بأوزانها</div>'
        '<div class="card-s" data-ar="قيمة المعدن للسبيكة، بمصنعية تفترضها انت" data-en="the metal value of a bar, with a making charge you choose">قيمة المعدن للسبيكة</div></div></div>'
        '<div class="calc"><div><label data-ar="الوزن" data-en="weight">الوزن</label><select id="bl-g"><option value="1">1 جم</option><option value="2.5">2.5 جم</option><option value="5" selected>5 جم</option><option value="10">10 جم</option><option value="20">20 جم</option><option value="50">50 جم</option><option value="100">100 جم</option></select></div>'
        '<div><label data-ar="العيار" data-en="karat">العيار</label><select id="bl-k"><option value="24" selected>24</option><option value="21">21</option></select></div>'
        '<div><label data-ar="المصنعية" data-en="making charge">المصنعية</label><select id="bl-mc"><option value="0" selected>من غير مصنعية</option><option value="0.02">2%</option><option value="0.04">4%</option><option value="0.06">6%</option><option value="0.08">8%</option></select></div></div>'
        '<div class="out"><div><span data-ar="قيمة المعدن (جنيه)" data-en="metal value (EGP)">قيمة المعدن (جنيه)</span><b id="bl-metal">—</b></div>'
        '<div><span data-ar="بعد المصنعية" data-en="with making charge">بعد المصنعية</span><b id="bl-total">—</b></div>'
        '<div><span data-ar="سعر الجرام" data-en="per gram">سعر الجرام</span><b id="bl-ppu">—</b></div></div>'
        '<div class="note" data-ar="القيمة دي محسوبة من سعر الجرام اللي عندنا، مش من سعر شركة معيّنة. أسعار الشركات نفسها موجودة عند سبايك مصر، والرابط تحت." '
        'data-en="This is the metal value from our own per-gram price, not any one the price of any single company. Company prices (BTC, Gold Era, Salima and others) are published by Sabayek Egypt, linked below.">'
        'دي قيمة المعدن، مش سعر شركة.</div>'
        '<div class="src"><a href="https://getdaleelak.com" rel="noopener">getdaleelak.com</a><span>·</span>'
        '<a href="https://www.sabayekegypt.com/gold-bullion/" rel="noopener nofollow">أسعار الشركات عند سبايك مصر</a></div></section>')

body += ('<section class="card s12"><div class="card-h"><div><div class="card-t" data-ar="المصنعية والضريبة والدمغة" data-en="Making charge, VAT and hallmark">المصنعية والضريبة والدمغة</div>'
        '<div class="card-s" data-ar="المعادلة اللي تحاسب بيها المحل" data-en="the formula you can check a shop with">المعادلة اللي تحاسب بيها المحل</div></div></div>'
        '<div class="note" style="font-size:13px;line-height:2" data-ar-html="سعر القطعة = <b>(سعر جرام العيار × الوزن)</b> + <b>(المصنعية × الوزن)</b> + <b>(٠.١٤ × متوسط المصنعية المعتمد × الوزن)</b> + <b>(رسم الدمغة × الوزن)</b>">'
        'data-en-html="Piece price = <b>(gram price of the karat × weight)</b> + <b>(making charge × weight)</b> + <b>(0.14 × the agreed average making charge × weight)</b> + <b>(hallmark fee × weight)</b>">'
        'سعر القطعة = سعر المعدن + المصنعية + ضريبة المصنعية + الدمغة</div>'
        '<div class="note" style="font-size:12.5px;line-height:1.9" data-ar-html="<b>١. قيمة المعدن</b>: سعر جرام العيار × الوزن. <br><b>٢. المصنعية</b>: اللي بياخدها المحل، وبتختلف من قطعة للتانية ومن محل لمحل. <br><b>٣. الضريبة ١٤٪</b>: على المصنعية بس، ومش على الدهب نفسه. والمهم: مش بتتحسب على المصنعية اللي بتدفعها، لكن على <b>متوسط مصنعية معتمد</b> بتتفق عليه مصلحة الضرائب مع شعبة الدهب كل سنة. من يوليو ٢٠٢٦ لحد يونيو ٢٠٢٧ المتوسط ٦٤.٤١ جنيه لجرام عيار ٢١ و٩٦.٦٤ جنيه لعيار ١٨، يعني الضريبة ٩.٠٢ و١٣.٥٣ جنيه للجرام، مهما كانت مصنعية المحل. <br><b>٤. رسم الدمغة</b>: بيتحسب بالجرام، وبتتحصله مصلحة دمغ المصوغات والموازين التابعة لوزارة التموين مقابل فحص العيار وضرب الدمغة.">'
        'data-en-html="<b>1. Metal value</b>: gram price of the karat × weight. <br><b>2. Making charge</b>: what the shop takes, and it differs by piece and by shop. <br><b>3. VAT at 14%</b>: on the making charge only, never on the gold. And the part that matters: it is not charged on what the shop asks you, but on an <b>agreed average making charge</b> the Tax Authority sets yearly with the gold division. From July 2026 to June 2027 that average is 64.41 EGP per gram for 21K and 96.64 for 18K, so the tax is 9.02 and 13.53 EGP per gram whatever the shop charges. <br><b>4. Hallmark fee</b>: charged per gram by the Mint authority at the Ministry of Supply, for testing the karat and striking the stamp.">'
        'قيمة المعدن + المصنعية + ١٤٪ على المتوسط المعتمد + الدمغة.</div>'
        '<div class="note" data-ar="المتوسطات دي للضريبة فقط ومش بتعكس المصنعية الفعلية في السوق، ده كلام مصلحة الضرائب نفسها. والأساس القانوني: قانون الضريبة على القيمة المضافة ٦٧ لسنة ٢٠١٦، وبروتوكول ١١ أبريل ٢٠٢٢ بين المصلحة والاتحاد العام للغرف التجارية." '
        'data-en="Those averages are for tax purposes only and do not reflect the real making charge in the market, per the Tax Authority itself. Legal basis: VAT Law 67 of 2016 and the 11 April 2022 protocol between the Authority and the Federation of Chambers of Commerce.">'
        'المتوسطات للضريبة فقط، مش سعر السوق.</div>'
        '<div class="src"><a href="https://dahabalyoum.com/guides/gold-tax-egypt/" rel="noopener nofollow">ذهب اليوم · ضريبة الذهب ٢٠٢٦</a><span>·</span>'
        '<a href="https://goldatlasarabia.com/articles/egypt-gold-tax-stamp-customs" rel="noopener nofollow">Gold Atlas · ضريبة المصنعية والدمغة</a><span>·</span>'
        '<span data-ar="الأرقام منشورة، مش نصيحة ضريبية" data-en="published figures, not tax advice">أرقام منشورة، مش نصيحة ضريبية</span></div></section>')

PAGES_HTML["karats"] = PAGES_HTML["karats"].replace("</main>", body + "</main>")


body = ('<section class="card s12" id="news-card" style="display:none"><div class="card-h"><div><div class="card-t" data-ar="آخر أخبار الدهب" data-en="Latest gold headlines">آخر أخبار الدهب</div>'
        '<div class="card-s" data-ar="عناوين من اليوم السابع، بالرابط والتاريخ، زي ما هي" data-en="headlines from Youm7, with the link and the date, as published">من اليوم السابع، زي ما هي</div></div></div>'
        '<div id="news-list" style="display:grid;gap:10px;margin-top:6px"></div>'
        '<div class="note" data-ar="العناوين منقولة زي ما هي من اليوم السابع مع رابط الخبر الأصلي، ومن غير أي تعليق أو تعديل مننا." '
        'data-en="Headlines are shown exactly as published by Youm7, each with a link to the original story, with no commentary or edits from us.">'
        'العناوين زي ما هي من اليوم السابع، والرابط بيوصل للخبر الأصلي.</div>'
        '<div class="src"><a href="https://www.youm7.com" rel="noopener">اليوم السابع</a><span>·</span>'
        '<span data-ar="مش نصيحة مالية" data-en="not financial advice">مش نصيحة مالية</span></div></section>')
PAGES_HTML["index"] = PAGES_HTML["index"].replace("</main>", body + "</main>")


# ---------- per-company bullion table (published figures, with source) ----------
try:
    BULL = json.load(open(os.path.join(ROOT, "src/bullion.json")))
except Exception:
    BULL = None
if BULL and BULL.get("rows"):
    g24 = SNAP["assets"].get("gold-24k") or {}
    sells24 = [s["sell"] for s in (g24.get("sellers") or []) if s.get("sell")]
    metal24 = min(sells24) if sells24 else None
    cols = [s for s in ("1", "5", "10", "20", "50", "100") if s in BULL["sizes"]]
    th = "".join('<th style="text-align:left;font-weight:600;font-size:11.5px;color:#9a9a9a;padding:6px 8px">%s جم</th>' % c for c in cols)
    trs = []
    for r in BULL["rows"]:
        tds = []
        for c in cols:
            cell = (r["prices"] or {}).get(c)
            if not cell or not cell.get("sell"):
                tds.append('<td style="padding:6px 8px;color:#6b6b6b">—</td>')
                continue
            v = cell["sell"]
            extra = ""
            if metal24:
                gap = (v / (metal24 * float(c)) - 1) * 100
                colour = "#34C08A" if gap < 4 else ("#E9B75C" if gap < 8 else "#c96a6a")
                extra = '<span style="display:block;font-size:11px;color:%s">%+.1f%%</span>' % (colour, gap)
            tds.append('<td style="padding:6px 8px;font-variant-numeric:tabular-nums">%s%s</td>' % (format(int(round(v)), ","), extra))
        brand = r.get("brand") or ""
        tag = ('<span dir="ltr" style="display:inline-block;margin-inline-start:6px;font-size:11px;color:#8d8d8d">%s</span>' % e(brand)) if brand else ""
        trs.append('<tr><td style="padding:6px 8px;white-space:nowrap"><a href="%s" rel="noopener nofollow" style="color:var(--gold)">%s</a>%s</td>%s</tr>'
                   % (r["link"], e(r["company"]), tag, "".join(tds)))
    upd = BULL["updated"]
    parts = []
    parts.append('<section class="card s12"><div class="card-h"><div><div class="card-t" data-ar="أسعار السبائك عند الشركات" data-en="Bullion prices by company">أسعار السبائك عند الشركات</div>')
    parts.append('<div class="card-s" data-ar="زي ما كل شركة ناشرتها في ' + upd + ' · والرقم اللي تحت السعر هو الزيادة عن تمن المعدن" data-en="as each company published it on ' + upd + ' · the figure under the price is how much it adds over the metal">زي ما كل شركة ناشرتها · والزيادة عن المعدن</div></div></div>')
    parts.append('<div class="tablewrap"><table style="width:100%;border-collapse:collapse;font-size:12.5px"><thead><tr><th style="text-align:left;font-weight:600;font-size:11.5px;color:#9a9a9a;padding:6px 8px">الشركة</th>' + th + '</tr></thead><tbody>' + "".join(trs) + '</tbody></table></div>')
    parts.append('<div class="note" data-ar="الأسعار دي زي ما كل شركة ناشرتها على صفحتها في ' + upd + '. مش عرض بيع مننا، وأي شركة تطلب إننا نشيلها، بنشيلها. والرقم اللي تحت السعر بيقول السعر ده أغلى من تمن المعدن نفسه بكام." data-en="These prices are as each company published them on its own page on ' + upd + '. They are not an offer from us, and any company that asks to be removed is removed. The figure under each price says how far that price sits above the metal itself.">الأسعار زي ما نشرتها كل شركة، استرشادية.</div>')
    pub = BULL.get("source_published_at") or ""
    got = BULL.get("fetched_at") or ""
    def cairo(s):
        if not s:
            return "—"
        try:
            from datetime import datetime
            from zoneinfo import ZoneInfo
            return datetime.fromisoformat(s).astimezone(ZoneInfo("Africa/Cairo")).strftime("%Y-%m-%d %H:%M")
        except Exception:
            return s.replace("T", " ")[:16]
    pub_s, got_s = cairo(pub), cairo(got)
    parts.append('<div class="src"><a href="' + BULL["source_url"] + '" rel="noopener nofollow">' + BULL["source"] + '</a><span>·</span>'
                 '<span data-ar="نشرتها الشركات: ' + pub_s + ' · قرأناها: ' + got_s + ' (القاهرة)" data-en="published: ' + pub_s + ' · read: ' + got_s + ' (Cairo)">'
                 'نشرتها الشركات: ' + pub_s + ' · قرأناها: ' + got_s + '</span></div></section>')
    PAGES_HTML["karats"] = PAGES_HTML["karats"].replace("</main>", "".join(parts) + "</main>")

TITLES = {
    "index": ("الدهب والدولار في مصر", "أسعار الدهب والدولار في مصر الآن، مع تاريخ ١٣٠ شهر وتاريخ الأسعار."),
    "performance": ("الأداء", "أداء الدهب بالجنيه وبالدولار والدولار نفسه منذ ٢٠١٦."),
    "decision": ("القرار", "الدهب بالجنيه ولا الدولار: الفرق عن تعادل الدولار."),
    "pound": ("الجنيه", "الدولار مقابل الجنيه وأسعار البنوك."),
    "karats": ("العيارات والحجم", "أسعار العيارات وحاسبة الدهب وفاحص المصنعية."),
    "retailers": ("المحلات", "أسعار البيع والشراء عند محلات الدهب."),
    "banks": ("الدولار في البنوك", "أسعار الدولار في البنوك المصرية وحاسبة الفرق."),
    "calculator": ("الحاسبة", "احسب ربح أو خسارة الدهب بين شهرين، والمصنعية اللي دفعتها."),
}

def a11y(h):
    """Small accessibility pass applied to every built page."""
    # card titles are real h2s, not divs wearing an aria role
    h = _re.sub(r'<div class="card-t"([^>]*)>([^<]*)</div>',
                lambda m: '<h2 class="card-t"%s>%s</h2>' % (m.group(1).replace(' role="heading" aria-level="2"', ''), m.group(2)), h)
    # a visible label must be tied to its field
    h = _re.sub(r'<label([^>]*)>([^<]*)</label><input id="([^"]+)"',
                lambda m: '<label%s for="%s">%s</label><input id="%s"' % (m.group(1), m.group(3), m.group(2), m.group(3)), h)
    # column headers need a scope
    h = _re.sub(r'<th(?! scope)', '<th scope="col"', h)
    # the skip link needs somewhere to land
    if '<main id="main"' not in h:
        h = h.replace('<main ', '<main id="main" ', 1)
    h = wrap_tables(h)
    return h


def wrap_tables(h):
    """Any wide table gets its own scroll strip, so the card around it never scrolls."""
    out, i, tag = [], 0, '<table class="data"'
    while True:
        m = h.find(tag, i)
        if m < 0:
            out.append(h[i:]); break
        if h[max(0, m - 12):m].endswith('tablewrap">'):
            out.append(h[i:m + len(tag)]); i = m + len(tag); continue
        end = h.find('</table>', m)
        if end < 0:
            out.append(h[i:]); break
        out.append(h[i:m]); out.append('<div class="tablewrap">')
        out.append(h[m:end + 8]); out.append('</div>')
        i = end + 8
    return ''.join(out)


os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
for key, body in PAGES_HTML.items():
    t = TITLES[key]
    _slug = "" if key == "index" else "/" + key
    _url = "https://dahab-dollar.vercel.app" + _slug
    body = body.replace('<div class="card-t"', '<div class="card-t" role="heading" aria-level="2"')
    page = shell(key, t[0], t[0], t[1], t[1], body, _url)
    if key in ("performance", "calculator"):
        page = page.replace("<script>window.SABIKA_SNAPSHOT",
                            "<script>window.SABIKA_HISTORY = %s;</script>\n<script>window.SABIKA_SNAPSHOT"
                            % json.dumps(ROWS, ensure_ascii=False))
    page = a11y(page)
    path = os.path.join(OUT, "index.html") if key == "index" else os.path.join(OUT, key + ".html")
    open(path, "w").write(page)
for f in ("app.js", "site.css"):
    open(os.path.join(OUT, "assets", f), "w").write(open(os.path.join(ROOT, "assets", f)).read())
_today = datetime.date.today().isoformat()
_slugs = [""] + [k for k in PAGES_HTML if k != "index"]
_sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for _s in _slugs:
    _sm.append("  <url><loc>https://dahab-dollar.vercel.app/%s</loc><lastmod>%s</lastmod></url>" % (_s, _today))
_sm.append("</urlset>")
open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(_sm) + "\n")
open(os.path.join(OUT, "robots.txt"), "w").write("User-agent: *\nAllow: /\nSitemap: https://dahab-dollar.vercel.app/sitemap.xml\n")
_news = os.path.join(ROOT, "src/news.json")
if os.path.exists(_news):
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    open(os.path.join(OUT, "data", "news.json"), "w", encoding="utf-8").write(open(_news, encoding="utf-8").read())
_daily = os.path.join(ROOT, "src/daily.csv")
if os.path.exists(_daily):
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    open(os.path.join(OUT, "data", "daily.csv"), "w").write(open(_daily).read())
nf_body = band(1, "الصفحة مش موجودة", "Page not found", "الرابط اللي فتحته مش موجود على الموقع", "that link is not on this site")
nf_body += ('<main class="grid"><section class="card s12"><div class="card-t" data-ar="جرّب الصفحات التانية" data-en="Try one of these">جرّب الصفحات التانية</div>'
            '<div class="note" style="margin-top:10px"><a href="/" style="color:var(--gold)" data-ar="الرئيسية" data-en="Overview">الرئيسية</a> · '
            '<a href="/performance" style="color:var(--gold)" data-ar="الأداء" data-en="Performance">الأداء</a> · '
            '<a href="/karats" style="color:var(--gold)" data-ar="العيارات" data-en="Karats">العيارات</a> · '
            '<a href="/banks" style="color:var(--gold)" data-ar="البنوك" data-en="Banks">البنوك</a></div></section></main>')
open(os.path.join(OUT, "404.html"), "w").write(a11y(shell("index", "الصفحة مش موجودة", "Page not found", "404", "404", nf_body)))
FAV = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="16" fill="#0A0B0D"/><path d="M18 42h28M22 34h20M26 26h12" stroke="#E9B75C" stroke-width="5" stroke-linecap="round"/></svg>'
open(os.path.join(OUT, "favicon.svg"), "w").write(FAV)
print("built pages:", len(PAGES_HTML), "| bytes:", {k: len(v) for k, v in PAGES_HTML.items()})
