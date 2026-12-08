# dahab-dollar — repo bundle

Drop these into the site repo (`Megabyte2989/dahab-dollar` or whichever repo the
owner picks), on top of the existing site source (`build.py`, `assets/`, `src/`,
`public/`).

## What it does
`.github/workflows/daily-gold.yml` runs every day at 07:10 Cairo (05:10 UTC) and
on demand. It calls `scripts/record_daily.py`, which reads the public Daleelak
feed, takes the cheapest 21K ask plus the 24K, 18K and gold-pound sell prices,
and appends one row to `src/daily.csv`. Then it runs `python build.py` and
commits `src/daily.csv` and the rebuilt `public/`.

Running it twice in a day updates that day's row instead of duplicating it.

## Secrets
None. It uses the workflow's own `GITHUB_TOKEN` with `contents: write`, which
GitHub provides automatically. Nothing for the owner to create.

## Making the site pick it up
Either connect the Vercel project to this repo (Settings → Git → connect, then
every commit deploys), or keep CLI deploys and add a Vercel Deploy Hook the
workflow calls at the end. The site already fetches `/data/daily.csv` and merges
it with the feed's rolling 30 days and the month-end history, deduped by date.

## CSV columns
`date,g21_buy,g21_sell,g24_sell,g18_sell,gpound_sell,source_ts`
The site uses `g21_sell` (cheapest 21K ask) as the daily point and `date` as the
key.
