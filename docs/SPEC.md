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
`include_bonus` is a single filter in every statistic. `stats.py` functions take the
numbers model as an argument (e.g. `frequency(LottoMaxNumber, era=50)`) so they can be
reused for other games. `missing_draws.csv` is read directly by `validate_draws` (no table).

## REST API (DRF)

| Method | Path | Description |
|---|---|---|
| GET | `/api/lotto-max/draws/?era=&from=&to=&page=` | Draw list (newest first, paginated) |
| GET | `/api/lotto-max/draws/latest/` | Latest draw |
| GET | `/api/lotto-max/stats/frequency/?era=52&last=&include_bonus=false` | Per-number count, opportunities, normalized frequency, expected value |
| GET | `/api/lotto-max/stats/odds/?pool=52` | Odds by number of matches (hypergeometric) |
| GET | `/api/lotto-max/stats/gaps/?era=52` | Draws since each number last appeared (hot/cold) |
| GET | `/api/lotto-max/stats/summary/?era=52` | Sum distribution, odd/even, low/high, consecutive-number ratio |
| GET | `/api/lotto-max/stats/pairs/?era=52&top=20` | Number pairs that most often appear together |
| GET | `/api/lotto-max/stats/companions/?numbers=7,23&era=50&include_bonus=false` | Companion numbers: for each other number, how often it was drawn together with all the picked numbers (see below) |
| POST | `/api/lotto-max/check/` `{ "numbers": [7 numbers] }` | How many numbers matched in past draws (draws with 3–7 matches) |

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
- When the sample is below 30, the bars are drawn faded/hatched and labelled "for fun only".

## Frontend views (AngularJS, ngRoute)

1. **`#!/` Home**: latest winning numbers card, next draw date (Tuesday/Friday), main links
2. **`#!/draws`**: draw list table (era filter, date range, pagination)
3. **`#!/frequency`**: per-number frequency bar chart
   - Era toggle (49 / 50 / 52 / all)
   - "Count / normalized frequency" toggle
   - Expected-value reference line
   - Last N draws filter
4. **`#!/odds`**: odds table comparing the old (50) and new (52) formats
5. **`#!/check`**: enter 7 numbers → past match results
6. **`#!/stats`**: hot/cold, pairs table (heatmap style), sum distribution, odd/even ratio
7. **`#!/companions`**: pick 1–6 numbers → bar chart of each companion number's observed rate,
   expected-rate reference line, sample size and small-sample warning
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
- **Phase 5 — Automation**: weekly `import_kaggle` cron job (see below)
- **Phase 6 — Optional**: simulator, near-real-time updates from the Lottizen API, deployment (gunicorn, PostgreSQL, nginx in Docker)

### Cron example (Phase 5)

Run cron on the host and call into the container:

```
CRON_TZ=America/Toronto
0 9 * * 0  cd /path/to/lottomaxgul && docker compose run --rm web python manage.py import_kaggle >> logs/import.log 2>&1
```

## Validation checks (`validate_draws`)

- Each draw has 7 numbers with no duplicates, and the bonus is not one of the main numbers
- Every number is within its era's range
- The maximum number per era matches 49/50/52
- Every missing Tuesday/Friday (Friday only before 2019-05-14) is explained in `missing_draws.csv`
- Print the total number of draws
