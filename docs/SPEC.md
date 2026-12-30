# LottoMaxGUL Feature Spec

## Goal

An unofficial, open-source page to look up Lotto Max winning numbers and see per-number frequency and odds as charts.
It is also a learning project for Django + legacy AngularJS.

## Data sources

| Purpose | Source | Notes |
|---|---|---|
| Full history (one time) | Kaggle `lottizen/canada-lottery-draw-history` → `lotto_max_draws.csv` | CC BY 4.0, from 2009-09-25 |
| Regular updates | Download the same Kaggle dataset again once a week | The dataset is updated weekly |
| Validation | `missing_draws.csv` from the same dataset | Draws that are missing or left out, with reasons |
| (Optional, later) Near-real-time updates | Lottizen API (via RapidAPI, free tier 25 requests/day) | Use `/games/lotto-max/draws?from=`; must show "Data by Lottizen" |

Download with `kagglehub.dataset_download("lottizen/canada-lottery-draw-history")`.
Requires the environment variable `KAGGLE_API_TOKEN`.

## Data model

Shared abstract bases live in `apps/draws/models/base.py`; each game has its own concrete
models (and tables) in its own file, e.g. `apps/draws/models/lottomax.py`. Keep the bases
minimal: rules that differ between games (number ranges, bonus pools, constraints) belong
in the concrete models. Only Lotto Max is implemented; other games (e.g. Daily Grand)
can be added later by reusing the bases.

```
# base.py (abstract, no tables)
Draw
  date        DateField, unique
  created_at / updated_at
  ordering    -date

DrawNumber                             # normalized so frequency is a single GROUP BY
  number      PositiveSmallInteger
  position    PositiveSmallInteger, null

# lottomax.py (concrete)
LottoMaxDraw(Draw)
  era         PositiveSmallInteger (49 | 50 | 52), set from date via eras.py
              (import cross-checks it against the CSV's ball_pool)
  source      CharField(32)             # CSV's per-row official source, e.g. wclc-inception

LottoMaxNumber(DrawNumber)
  draw        FK → LottoMaxDraw (related_name="numbers")
  number      1–52
  position    1–7 in sorted order; null for the bonus
  is_bonus    Boolean, default False
  unique (draw, number)                # also guarantees the bonus is not a main number
  unique (draw, position)
  unique (draw) where is_bonus         # at most one bonus per draw
```

The bonus is stored as its own `LottoMaxNumber` row with `is_bonus=True`, so
`include_bonus` is a single filter in every statistic. `stats.py` functions are pure:
no database access, they take plain data (e.g. one `(era, numbers)` pair per draw), so
they are easy to test and can be reused for other games. `missing_draws.csv` is read directly by `validate_draws` (no table).

## REST API (DRF)

| Method | Path | Description |
|---|---|---|
| GET | `/api/lotto-max/draws/?era=&from=&to=&page=` | Draw list (newest first, paginated) |
| GET | `/api/lotto-max/draws/latest/` | Latest draw |
| GET | `/api/lotto-max/stats/frequency/?era=52&last=&include_bonus=false` | Per-number count, opportunities, frequency, expected count, ratio (see below) |
| GET | `/api/lotto-max/stats/odds/?pool=52` | Odds by number of matches (hypergeometric) |
| GET | `/api/lotto-max/stats/gaps/?era=52&include_bonus=false` | Draws since each number last appeared, longest gap, and the chance of a gap that long (shown as "draws since last seen", not "hot/cold") |
| GET | `/api/lotto-max/stats/summary/?era=52&last=` | Sum distribution (ranges of 10), odd/even, low/high (low = lower half of the range), draws with numbers in a row; each with the count expected by chance (main numbers only) |
| GET | `/api/lotto-max/stats/pairs/?era=52&last=&top=20` | How often each pair was drawn together, with the count expected by chance and the ratio; most often first (all 1,326 pairs without `top`, for the heatmap; main numbers only) |
| GET | `/api/lotto-max/stats/companions/?numbers=7,23&era=50&include_bonus=false` | Companion numbers: for each other number, how often it was drawn together with all the picked numbers, with the sample size, the count and rate expected by chance and the ratio (see below) |
| POST | `/api/lotto-max/check/` `{ "numbers": [7 numbers] }` | How many draws matched 7…0 of the numbers, with the count expected by chance (each draw uses its era's odds), plus the draws with 3–7 matches. Stores nothing |

The API is public and needs no login: DRF authentication is turned off
(`DEFAULT_AUTHENTICATION_CLASSES = []`), so `POST check/` needs no CSRF token. The Django
admin keeps its own login.

## Frequency (normalized across eras)

Each draw contributes its own probability. In a draw with range 1–N, a given number
(if it is in range) is drawn with probability `7/N` (`8/N` with `include_bonus`, since
the bonus is one more ball from the same pool). For each number n:

| Field | Formula |
|---|---|
| `count` | times n was drawn |
| `opportunities` | draws in which n could be drawn (n ≤ that draw's N) |
| `frequency` | `count / opportunities` |
| `expected` | sum of `7/N` (or `8/N`) over those draws |
| `ratio` | `count / expected`: 1.0 = exactly as chance predicts |
| `low_sample` | `expected < 30`: too few draws to read anything into the ratio |

- One era: N is fixed, so `expected = draws × 7/N` (1–50: 722 × 7/50 ≈ 101.1).
- All eras: the same sum mixes N = 49, 50 and 52, and each number only counts the draws
  it could appear in (51 and 52: only the 1–52 era).
- `frequency` is fair to compare **within one era** only. Across eras its expected value
  differs by number (1–49: 14.08%, 50: 13.95%, 51–52: 13.46% with the data of
  2026-12), so raw frequency would make 51 and 52 look "cold". `ratio` removes that bias
  and is the value to compare in the all-eras view. The overall ratio equals the per-era
  ratios averaged with each era's expected count as the weight.
- Filters (`era`, `last=N` newest draws after the era filter, `include_bonus`) only
  change which draws are summed.

## Reference odds (per line, bonus excluded)

| Matches | 1–50 | 1–52 |
|---|---|---|
| 7/7 | 1 in 99,884,400 | 1 in 133,784,560 |
| 6/7 | 1 in 331,842 | 1 in 424,713 |
| 5/7 | 1 in 5,267 | 1 in 6,435 |
| 4/7 | 1 in 231 | 1 in 269 |
| 3/7 | 1 in 23 | 1 in 26 |

Formula: `C(7,k) * C(N-7, 7-k) / C(N,7)`. The API must compute these values rather than hard-code them; use tests to check them against the table above.

## Companion numbers

The user picks k numbers (1 ≤ k ≤ 6). For every other number Y, show how often Y was drawn
in the draws where **all** picked numbers were drawn.

- **Observed rate**: `draws containing the picked numbers and Y ÷ draws containing the picked numbers`,
  counting only draws where every number involved (picked numbers and Y) could have been drawn.
- **Expected rate** (true probability): `(7 − k) / (N − k)`, e.g. k=1, N=52 → 6/51 ≈ 11.76%.
  Across mixed eras, sum the per-draw expected values (each draw uses its own N).
- Also return the sample size (draws containing the picked numbers) and the expected count.
- Bonus excluded by default (`include_bonus=false`).
- k ≥ 2 is "for fun": samples are tiny (a given pair appears in ~12 of ~720 draws in the 1–50 era,
  a triple in ~1). When the sample size is below 30 draws, the UI must show a warning such as
  "Based on only N draws — this is noise, not a pattern."
- Show observed and expected side by side, with the independence notice.

### Emphasized warning (companions page)

The warning must be impossible to miss:

- A prominent warning banner (warning colour, icon, bold text) **above** the chart, not in the footer.
- It cannot be dismissed, and it updates live with the sample size ("Based on only 3 draws").
- Always visible on this page, even with large samples (shortened to the independence notice).
- The messages: no picks yet → "The more numbers you pick, the fewer draws had them all…";
  never drawn together → "These numbers were never drawn together"; sample below 30 →
  "Based on only N draws: this is noise, not a pattern."; otherwise "Based on N draws."
- Bars are **not** faded (same as the frequency page): the banner carries the warning.

## Explanation panels

Every page with statistics (Frequency, Stats sections, Odds, Check, Companions) has a
"How is this calculated?" panel: a `<details class="explain">` element, closed by default,
with the same three parts:

1. **What it shows**: one or two sentences.
2. **How it is calculated**: the formula worked through with the numbers on the screen
   (they follow the filters and picks), using one example (number 1, 3 matches, the longest
   gap, the top pair, the most frequent companion).
3. **How to read it**: what is normal by chance (usually ± 2 standard deviations, with the
   look-elsewhere effect where many things are compared) and that it does not predict the
   next draw.

Each panel ends with a "Learn more" link to its section of `docs/PROBABILITY.md` on GitHub
(`PROBABILITY_URL` in `app.js`).

## Frontend views (AngularJS, ngRoute)

1. **`#!/` Home**: latest winning numbers card, next draw date (Tuesday/Friday; holiday
   changes not known), main links
2. **`#!/draws`**: draw list table (era filter, date range); numbered pager (first, last and
   2 pages around the current one, "…" for gaps), Newer/Older buttons and "Go to page"
3. **`#!/frequency`**: per-number frequency, independence notice at the top
   - Filters: era (49 / 50 / 52 / all), last N draws, include bonus; a summary line shows
     what the API used
   - Chart switch, one chart at a time (default: ratio):
     - **Compared with chance**: ratio bars, fair across eras
     - **Times drawn**: count bars
   - "Show expected line" checkbox (on by default): a gold line at 1.0 on the ratio chart and
     at the expected count on the count chart (stepped, so the drops at 50 and 51–52 show)
   - All 52 numbers labelled on the x-axis; bars are never faded. `low_sample` numbers are
     named under the ratio chart ("Too few draws to judge: 51, 52") and in the tooltip;
     when every number is low sample, the note says so and suggests more draws
   - Raw `frequency` is not charted (only comparable within one era)
4. **`#!/odds`**: odds table comparing the old (50) and new (52) formats
5. **`#!/check`**: enter 7 numbers → past match results
6. **`#!/stats`**: one page, three sections behind a switch (only the chosen one is loaded);
   independence notice at the top; filters: era for all, last N draws for shape and pairs,
   include bonus for gaps
   - **Draws since last seen** (not "hot/cold"): bar per number with the average gap by
     chance as a line; tooltip with the longest gap and the chance of a gap that long; the
     longest current gap with how often chance gives *some* number a gap that unusual;
     "a long gap does not make a number due"
   - **Shape of draws**: switch Sum | Odd/even | Low/high, bars observed vs a line expected
     by chance; average sum; draws with two numbers in a row vs chance
   - **Pairs**: switch Heatmap | Most often together. Heatmap: 52×52 squares coloured by
     ratio (blue below 1, gold above), hover for the pair. Table: the top 20 pairs. Both
     explain that with 1,326 pairs some always look unusual by chance
7. **`#!/companions`**: pick 1–6 numbers (loads on every pick; filters era and include bonus,
   numbers outside the chosen era are disabled) → the warning banner above, a sentence with
   the sample size, a bar chart of each companion number's rate (%) with the gold
   expected-rate line (picked numbers have no bar), and a "How is this calculated?" panel
   (`<details>`, closed by default) with live numbers: what it shows, the worked formula for
   the most frequent companion, and how to read it (the normal range p ± 2 standard
   deviations, or the 1 ÷ N steps when the sample is below 30)
8. **(Later) `#!/simulator`**: "What if I bought a $6 ticket every week for N years?" random simulation

Every page footer: attribution, unofficial notice, independence notice (see CLAUDE.md).

## Phases

- **Phase 1 — Foundation**: Docker Compose dev setup, create the Django project and app, models, `import_kaggle`, `validate_draws`, verify era boundaries
- **Phase 2 — API**: draws, latest, frequency, odds + tests
- **Phase 3 — First screens**: AngularJS skeleton, home, draw list, frequency chart
- **Phase 4 — More statistics**: odds, check, gaps, summary, pairs, companions views;
  then write `docs/PROBABILITY.md`, a beginner-friendly walkthrough of every probability
  formula used in the app (combinations, hypergeometric odds, normalized frequency,
  conditional probability for companions, why small samples mislead), with worked examples
  from the real draws; and a "How is this calculated?" panel on every statistics page
  (see "Explanation panels" below)
- **Phase 5 — Automation**: `update_draws` and a weekly scheduled update for the server (see below)
- **Phase 6 — Optional**: simulator, near-real-time updates from the Lottizen API, deployment (gunicorn, PostgreSQL, nginx in Docker)

### Scheduled update (Phase 5)

`manage.py update_draws` downloads the newest dataset version (if any), imports it,
validates it and deletes old downloaded versions. `scripts/update_draws.sh` wraps it for
cron (log, lock, `PATH`) and, with `--scheduled`, only runs where `.env` has
`SCHEDULED_UPDATE=on`, i.e. on the server. Lottizen updates weekly (Wednesday to Saturday,
about 09:40 Toronto), so the job runs on Sundays:

```
0 16 * * 0  /path/to/lottomaxgul/scripts/update_draws.sh --scheduled > /dev/null 2>&1
```

16:00 UTC is 11:00 (winter) or 12:00 (summer) in Toronto. Details in `docs/DATA.md`,
"Scheduled update".

## Validation checks (`validate_draws`)

- Each draw has 7 numbers with no duplicates, and the bonus is not one of the main numbers
- Every number is within its era's range
- The maximum number per era matches 49/50/52
- Every missing Tuesday/Friday (Friday only before 2019-05-14) is explained in `missing_draws.csv`
- Print the total number of draws
