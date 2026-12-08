# Dahab Dollar · دهب ودولار

A public site that tracks Egyptian gold and dollar prices, and answers the questions a buyer actually has: what a gram costs today, what a piece should cost after making charge and tax, what a bar costs at each company, and what an amount of money would be worth if it had been gold since a given date.

**Live:** https://dahab-dollar.vercel.app
Arabic first, English one tap away, dark throughout. Static HTML, no framework, no build step beyond a Python generator, deployed by Vercel from this repository.

![Home](docs/home.png)

---

## What it does

**Live prices.** Gold at 24K, 21K and 18K, the gold pound, the dollar against the pound, and the world ounce price in both currencies, all read from the public Daleelak feed on page load. Every price block carries the source and the "indicative, not financial advice" line, and a freshness stamp so a stale feed is visible rather than silent.

**A real performance page.** Three series since March 2016: gold in pounds, gold in dollars, and the dollar itself. Plus the premium over the world price, which is the number that tells you whether local gold is expensive right now.

**A date-range comparison that takes money.** Pick two dates and it shows the move in percent, in pounds per gram, and a reading of whether gold got cheaper or dearer. Enter an amount and it tells you what that money would be worth at the end date, in pounds and percent.

![Performance](docs/performance.png)

**"What can I buy with what I have."** Enter an amount in EGP or USD, pick a karat, and it returns grams, the per-gram price it used, the dollar rate if the amount was in USD, and how many grams, 5g bars, 10g bars and gold pounds that buys. A making-charge switch (none, 4, 6, 8, 10%) lets you see the pure metal number or a realistic shop number.

![Calculator](docs/calculator.png)

**The making-charge formula, written out.** A buyer's real question is not "what is the price of gold" but "why is this piece this price". The site lays out the four parts, in plain Arabic, so anyone can check a shop's arithmetic:

```
piece price = (gram price × weight)
            + (making charge × weight)
            + (0.14 × agreed average making charge × weight)
            + (hallmark fee × weight)
```

VAT in Egypt is 14% on the making charge only, never on the gold, and it is charged on an agreed average per gram rather than on what the shop asks: 64.41 EGP for 21K and 96.64 for 18K from July 2026 to June 2027, so 9.02 and 13.53 EGP per gram whatever the shop's own number is. The page says so, cites where the figures come from, and notes that the averages are for tax purposes and are not the market making charge.

**Per-company bullion prices.** Twelve companies, six bar sizes, each price with the gap over our own metal value underneath it, so a price that is far from the metal is obvious at a glance. Every company name links to that company's own page at the source, and the table carries the source date and a removal-on-request line.

![Bullion](docs/bullion.png)

**Gold headlines.** Headlines from Youm7's public RSS, shown as published with the source, the date and a link to the original story. Nothing is rewritten. On a day with no gold item, the block does not appear at all.

![News](docs/news.png)

**Buy and sell.** A calculator for a purchase you already made: the date, the price per gram you paid, the date you sold, the price you got, and the weight. It separates the metal from the making charge you paid and gives profit or loss in pounds and percent.

---

## How the data works

Three layers, merged by date, with the most precise available winning:

```
   Daleelak feed  ──►  rolling 30 days, day by day      ┐
                                                       │  merged,
   src/daily.csv  ──►  one row per day, committed      ├─►  by date,
                       by the daily Action             │  daily wins
                                                       │
   src/history.json ─►  130 month-end closes           ┘  month-end is
                        since March 2016                  the fallback
```

1. **Live feed** — `getdaleelak.com/api/v1/feed.json`. Current prices plus a 30-day daily series per asset. No date-range endpoint, no deeper history.
2. **Our own daily snapshot** — `src/daily.csv`, one row per day, appended by the scheduled workflow and committed to this repo. This is the part that grows: every day the site gains a day of real history it did not have before.
3. **Month-end history** — `src/history.json`, 130 closes since March 2016.

When the site needs a price for a date it checks the daily series first, then the committed daily file, then falls back to the nearest month-end close and says so under the result. Nothing is interpolated: a date either has a real observation or it is honestly reported as a month-end.

---

## The daily automation

`.github/workflows/daily-gold.yml` runs at **05:10 UTC (07:10 Cairo)** every day, and on demand:

1. `scripts/record_daily.py` reads the feed and appends today's row to `src/daily.csv` (re-running the same day updates that row instead of duplicating it).
2. `scripts/fetch_bullion.py` reads the per-company bullion comparison and stores the published figures in `src/bullion.json`.
3. `scripts/fetch_news.py` reads Youm7 section RSS, keeps items whose headline mentions gold and a price word, and writes `src/news.json`.
4. `python build.py` regenerates `public/`.
5. If anything changed, it commits and pushes. Vercel sees the commit and redeploys.

No secret is needed. The workflow uses its own `GITHUB_TOKEN` with `contents: write`.

Run it by hand: **Actions → daily gold snapshot → Run workflow**, or

```bash
gh workflow run daily-gold.yml
```

---

## Sources, and what we chose not to use

| Source | Used for | Basis |
| --- | --- | --- |
| [getdaleelak.com](https://getdaleelak.com) | all live prices, the 30-day daily series | public feed, used with attribution on every price block |
| [youm7.com](https://www.youm7.com) | gold headlines | public section RSS, which exists for syndication; headline, source, date and link only |
| [sabayekegypt.com](https://www.sabayekegypt.com/gold-bullion/) | per-company bullion prices | published figures with the source date and a link per company; their own styling and images are not copied; removal on request |

**Not used, deliberately:**

- **egy.gold** — no terms-of-use page at all (only privacy and editorial policies), and nothing granting reuse of its headlines or prices. Not added.
- **dahabk.com, goldfawry.com** — per-company bullion prices exist there too, but no licence to republish was found, and robots permission is not a licence.
- **dahabmisr.tech** — an intraday history endpoint exists, but no CORS header and no published terms, so it was left alone.

The principle throughout: use a source only where its terms or its own purpose make the use legitimate, always with attribution and a link, and never copy another site's design or assets.

---

## Run it locally

```bash
python3 build.py                                  # regenerate public/
python3 -m http.server 8000 --directory public    # then open localhost:8000
```

The page loads prices from the live feed, so an internet connection is needed for live numbers. `src/snapshot.json` is the fallback used when the feed cannot be reached.

To refresh the committed data by hand:

```bash
python3 scripts/record_daily.py
python3 scripts/fetch_bullion.py
python3 scripts/fetch_news.py
python3 build.py
```

---

## Repository layout

```
build.py                 generator: pages, cards, charts, tables
assets/base.css          dashboard stylesheet
assets/site.css          site layer, responsive rules
assets/app.js            feed parsing, charts, calculators, daily merge, headlines
src/charts.json          chart series
src/snapshot.json        last good feed snapshot
src/history.json         130 month-end closes since March 2016
src/daily.csv            one row per day, appended by the workflow
src/news.json            gold headlines from Youm7 RSS
src/bullion.json         per-company bullion prices, with the source date
scripts/                 the three daily fetchers
.github/workflows/       the scheduled job
public/                  the built site (Vercel serves this; output directory, no build command)
vercel.json              clean URLs
docs/                    screenshots used in this README
```

---

## Limitations, stated plainly

- **Daily resolution is 30 days deep from the feed**, and one day deeper every day after that, from the committed snapshot. Anything older falls back to month-end closes, and the page says which was used.
- **The bullion table depends on one page's structure.** If that page is restyled, the fetcher leaves the previous file in place and exits non-zero rather than writing a wrong number. The date under the table is the tell: if it is not today, the source did not parse.
- **The making-charge figures are a reading of published sources, not an official rate.** They are the tax base the Tax Authority agreed with the gold division for the 2026/27 year, quoted from two published articles. The hallmark fee is described per gram without a number because a reliable per-gram figure was not grounded.
- **VAT and hallmark are not inside the amount and buy/sell calculators.** Those work on metal price plus the making charge you choose, and the making-charge card explains what is missing.
- **Headlines depend on the feed having a gold item that day.** On a quiet day the block is absent, which is the intended behaviour rather than an error.
- **Nothing here is financial advice.** Every price block says so.
