# API guide

The Lotto Max REST API, built with Django REST Framework. Every endpoint returns JSON. All
are read-only `GET` requests except `POST check/`, which stores nothing. There is no login.

Base URL in development: `http://localhost:8000/api/lotto-max/`

Opening an endpoint in a browser shows DRF's browsable API, which is handy for trying the
parameters. Examples below use real data (dataset version 13, 1,297 draws up to 2026-12-18).

| Endpoint | What it returns |
|---|---|
| [`draws/`](#get-draws) | Draw list, newest first, paginated |
| [`draws/latest/`](#get-drawslatest) | The newest draw |
| [`stats/frequency/`](#get-statsfrequency) | How often each number was drawn, normalized across eras |
| [`stats/odds/`](#get-statsodds) | The chance of matching 0–7 numbers with one line |
| [`stats/gaps/`](#get-statsgaps) | Draws since each number last appeared, and how unusual that gap is |
| [`stats/summary/`](#get-statssummary) | Sum, odd/even, low/high and numbers in a row, next to chance |
| [`stats/pairs/`](#get-statspairs) | How often each pair of numbers was drawn together, next to chance |
| [`stats/companions/`](#get-statscompanions) | For 1–6 picked numbers: how often each other number was drawn with them, next to chance |
| [`check/`](#post-check) (POST) | How one line of 7 numbers did in every past draw |

## Errors

A bad parameter returns **400** with the parameter name and what is expected:

```
GET /api/lotto-max/draws/?era=51
400 {"era": "Must be one of 49, 50, 52."}
```

A missing resource returns **404**, e.g. `draws/latest/` before anything is imported.

## Draw shape

Every draw looks like this:

```json
{"date": "2026-12-18", "era": 52, "numbers": [3, 5, 8, 15, 31, 33, 35], "bonus": 47, "source": "playnow"}
```

| Field | Meaning |
|---|---|
| `date` | Draw date, `YYYY-MM-DD` |
| `era` | Highest number in play: 49, 50 or 52 (see `docs/DATA.md`) |
| `numbers` | The 7 main numbers, sorted |
| `bonus` | The bonus number |
| `source` | The official source the row was read from |

## GET `draws/`

All draws, newest first, 20 per page.

| Parameter | Example | Meaning |
|---|---|---|
| `era` | `52` | Only draws of this era: 49, 50 or 52 |
| `from` | `2026-01-01` | Only draws on or after this date |
| `to` | `2026-06-30` | Only draws on or before this date (not before `from`) |
| `page` | `2` | Page number |

```
GET /api/lotto-max/draws/?era=52
```

```json
{
  "count": 72,
  "next": "http://localhost:8000/api/lotto-max/draws/?era=52&page=2",
  "previous": null,
  "results": [
    {"date": "2026-12-18", "era": 52, "numbers": [3, 5, 8, 15, 31, 33, 35], "bonus": 47, "source": "playnow"},
    {"date": "2026-12-15", "era": 52, "numbers": [14, 33, 34, 35, 38, 47, 50], "bonus": 7, "source": "lq"}
  ]
}
```

## GET `draws/latest/`

The newest draw, in the draw shape above. Returns 404 when there are no draws yet.

```json
{"date": "2026-12-18", "era": 52, "numbers": [3, 5, 8, 15, 31, 33, 35], "bonus": 47, "source": "playnow"}
```

## GET `stats/frequency/`

How often each number was drawn, compared with what chance predicts. The full reasoning
is in `docs/SPEC.md`, "Frequency".

| Parameter | Default | Meaning |
|---|---|---|
| `era` | all eras | Only draws of this era: 49, 50 or 52 |
| `last` | all draws | Only the newest N draws (applied after `era`) |
| `include_bonus` | `false` | Also count the bonus number (`true` / `false`) |

```
GET /api/lotto-max/stats/frequency/?era=50
```

```json
{
  "era": 50, "last": null, "include_bonus": false, "draws": 722, "low_sample_below": 30,
  "numbers": [
    {"number": 1, "count": 96, "opportunities": 722, "frequency": 0.133,
     "expected": 101.08, "ratio": 0.9497, "low_sample": false},
    {"number": 2, "count": 106, "opportunities": 722, "frequency": 0.1468,
     "expected": 101.08, "ratio": 1.0487, "low_sample": false}
  ]
}
```

One row per number, from 1 to the highest era in the selected draws (floats rounded to
4 decimals):

| Field | Meaning |
|---|---|
| `count` | Times the number was drawn |
| `opportunities` | Draws in which it **could** be drawn (51 and 52: only from 2026-04-14) |
| `frequency` | `count / opportunities`. Compare it **within one era** only |
| `expected` | Expected count by chance: the sum of 7/N (8/N with the bonus) over those draws |
| `ratio` | `count / expected`. 1.0 = exactly as chance predicts; fair to compare across eras |
| `low_sample` | `true` when `expected` is below 30: too few draws to read anything into it |

Draws are independent. Past frequency does not predict future results.

## GET `stats/odds/`

The chance that one line of 7 numbers matches k of the 7 numbers drawn (bonus not
included), computed with the hypergeometric formula
`C(7, k) × C(N − 7, 7 − k) / C(N, 7)`.

| Parameter | Default | Meaning |
|---|---|---|
| `pool` | `52` | Number range: 49, 50 or 52 |

```
GET /api/lotto-max/stats/odds/?pool=50
```

```json
{
  "pool": 50, "picks": 7, "combinations": 99884400,
  "odds": [
    {"matches": 7, "ways": 1, "probability": 1.0011573378825924e-08, "one_in": 99884400.0},
    {"matches": 6, "ways": 301, "probability": 3.0134835870266027e-06, "one_in": 331841.8604651163},
    {"matches": 5, "ways": 18963, "probability": 0.00018984946598267597, "one_in": 5267.3},
    "... down to matches 0"
  ]
}
```

| Field | Meaning |
|---|---|
| `combinations` | `C(N, 7)`: every possible set of 7 numbers |
| `matches` | k, from 7 down to 0 |
| `ways` | Lines that match exactly k: `C(7, k) × C(N − 7, 7 − k)` |
| `probability` | `ways / combinations` (not rounded, since the values are tiny) |
| `one_in` | `combinations / ways`, as in "1 in 5,267" |

## GET `stats/gaps/`

For every number: how many draws since it last appeared, its longest gap ever, and how
unusual the current gap is. A number only counts in draws whose number range includes it
(51 and 52 from 2026-04-14 on).

| Parameter | Default | Meaning |
|---|---|---|
| `era` | all | Only draws from one number range: 49, 50 or 52 |
| `include_bonus` | `false` | `true` also counts the bonus number (8 numbers per draw) |

```
GET /api/lotto-max/stats/gaps/
```

```json
{
  "era": null, "include_bonus": false, "draws": 1297, "newest": "2026-12-18",
  "numbers": [
    {"number": 1, "draws_since": 15, "last_seen": "2026-10-27", "possible": 1297,
     "longest": 46, "chance": 0.11432403707560858, "expected_gap": 6.4286},
    "...",
    {"number": 18, "draws_since": 29, "last_seen": "2026-09-08", "possible": 1297,
     "longest": 45, "chance": 0.015103094301550808, "expected_gap": 6.4286},
    "...",
    {"number": 52, "draws_since": 9, "last_seen": "2026-11-17", "possible": 72,
     "longest": 14, "chance": 0.2721964966628644, "expected_gap": 6.4286}
  ]
}
```

| Field | Meaning |
|---|---|
| `newest` | Date of the newest draw counted (`null` with no draws) |
| `draws_since` | Draws since the number last appeared: 0 = in the newest draw; `null` if it never appeared in these draws |
| `last_seen` | Date it last appeared, or `null` |
| `possible` | Draws in which it could have been drawn |
| `longest` | Longest run of possible draws without it, the current run included |
| `chance` | Probability that a given number goes this many draws without appearing: the product of `1 − picks / N` over those draws, each draw using its own range (not rounded) |
| `expected_gap` | Average draws between appearances in the newest draw's range: `(1 − p) / p` with `p = picks / N`, e.g. 45/7 ≈ 6.43 for 7 of 52 |

`chance` describes **one** number. With 52 numbers, it is normal for some number to have a
gap whose chance looks small: a long gap is not a sign that a number is "due".

## GET `stats/summary/`

The shape of the draws, each part next to what chance predicts: the sum of the 7 numbers,
how many are odd, how many are low, and whether two are in a row. Main numbers only (the
bonus is not used). Every expected value adds up the chances of each draw's own number
range, so the three ranges mix correctly.

| Parameter | Default | Meaning |
|---|---|---|
| `era` | all | Only draws from one number range: 49, 50 or 52 |
| `last` | all | Only the newest N draws (after the `era` filter) |

```
GET /api/lotto-max/stats/summary/
```

```json
{
  "era": null, "last": null, "draws": 1297,
  "low_up_to": {"49": 24, "50": 25, "52": 26},
  "sum": {
    "average": 176.6877, "expected_average": 177.5312,
    "buckets": [
      {"from": 20, "to": 29, "draws": 0, "expected": 0.0},
      "...",
      {"from": 170, "to": 179, "draws": 137, "expected": 141.166},
      {"from": 180, "to": 189, "draws": 127, "expected": 139.066},
      {"from": 190, "to": 199, "draws": 134, "expected": 127.4853},
      "... up to 340-349"
    ]
  },
  "odd": [
    {"count": 0, "draws": 4, "expected": 5.8553},
    {"count": 1, "draws": 72, "expected": 54.9286},
    "... up to count 7"
  ],
  "low": [
    {"count": 0, "draws": 7, "expected": 6.6435},
    {"count": 1, "draws": 61, "expected": 60.1137},
    "... up to count 7"
  ],
  "consecutive": {"draws": 802, "expected": 802.5077}
}
```

| Field | Meaning |
|---|---|
| `low_up_to` | For each range in these draws, the highest "low" number: the lower half, 1–24, 1–25 or 1–26 |
| `sum.average` | Average sum of the 7 numbers (`null` with no draws) |
| `sum.expected_average` | What chance predicts: each draw adds `7 × (N + 1) / 2`, e.g. 185.5 for 1–52 |
| `sum.buckets` | Sums in ranges of 10, covering every sum the ranges can reach (28 to 343). `expected` comes from the exact distribution of 7-number sums, counted, not simulated |
| `odd` | Draws with 0…7 odd numbers. Expected: hypergeometric, with 25 odd numbers in 1–49 and 1–50 and 26 in 1–52 |
| `low` | Draws with 0…7 low numbers (see `low_up_to`). Expected: hypergeometric |
| `consecutive.draws` | Draws with at least two numbers in a row, like 14 and 15 |
| `consecutive.expected` | Each draw adds `1 − C(N − 6, 7) / C(N, 7)`: about 60% for 1–52, so pairs in a row are normal |

Values are rounded to 4 decimals, so tiny expected counts (the extreme sums) show as `0.0`.

## GET `stats/pairs/`

How often each pair of numbers was drawn together, next to what chance predicts. Main
numbers only. A pair only counts in draws whose number range includes both numbers (pairs
with 51 or 52 only from 2026-04-14 on).

| Parameter | Default | Meaning |
|---|---|---|
| `era` | all | Only draws from one number range: 49, 50 or 52 |
| `last` | all | Only the newest N draws (after the `era` filter) |
| `top` | all | Only the first N pairs. Without it, every pair is returned (1,326 for 1–52, about 135 KB) |

Pairs come most often together first; a tie goes to the higher `ratio` (the same count
from fewer chances), then to the lower numbers.

```
GET /api/lotto-max/stats/pairs/?top=3
```

```json
{
  "era": null, "last": null, "top": 3, "draws": 1297,
  "pairs": [
    {"first": 7, "second": 18, "count": 42, "opportunities": 1297, "expected": 22.4996, "ratio": 1.8667},
    {"first": 18, "second": 19, "count": 38, "opportunities": 1297, "expected": 22.4996, "ratio": 1.6889},
    {"first": 31, "second": 39, "count": 38, "opportunities": 1297, "expected": 22.4996, "ratio": 1.6889}
  ]
}
```

| Field | Meaning |
|---|---|
| `first`, `second` | The two numbers, `first` < `second` |
| `count` | Draws in which both were among the 7 main numbers |
| `opportunities` | Draws in which both could have been drawn |
| `expected` | What chance predicts: each of those draws adds `21 / C(N, 2)`, since 7 numbers hold C(7, 2) = 21 of the C(N, 2) possible pairs (1 in 63 for 1–52) |
| `ratio` | `count / expected`: 1.0 = as chance predicts |

Each pair expects only about 22 appearances over all draws (about 1 for a pair with 51 or
52), so counts vary a lot by chance alone. With 1,326 pairs, some will always look unusual:
a high ratio is not a sign that two numbers belong together.

## GET `stats/companions/`

Pick 1 to 6 numbers. For every other number, how often it was drawn in the draws that had
**all** the picked numbers (the sample), next to what chance predicts. A number only counts
in the sample draws whose number range includes it (51 and 52 from 2026-04-14 on).

| Parameter | Default | Meaning |
|---|---|---|
| `numbers` | (required) | 1 to 6 different numbers from 1 to 52, separated by commas, e.g. `7,18` |
| `era` | all | Only draws from one number range: 49, 50 or 52 |
| `include_bonus` | `false` | `true` also counts the bonus number (8 numbers per draw) |

```
GET /api/lotto-max/stats/companions/?numbers=7,18
```

```json
{
  "numbers": [7, 18], "era": null, "include_bonus": false,
  "draws": 1297, "sample": 42, "small_sample_below": 30,
  "companions": [
    {"number": 1, "count": 5, "draws": 42, "rate": 0.119, "expected": 4.4021,
     "expected_rate": 0.1048, "ratio": 1.1358},
    "...",
    {"number": 5, "count": 9, "draws": 42, "rate": 0.2143, "expected": 4.4021,
     "expected_rate": 0.1048, "ratio": 2.0445},
    "...",
    {"number": 52, "count": 1, "draws": 2, "rate": 0.5, "expected": 0.2,
     "expected_rate": 0.1, "ratio": 5.0}
  ]
}
```

| Field | Meaning |
|---|---|
| `numbers` | The picked numbers, sorted |
| `draws` | Draws looked at (after the `era` filter) |
| `sample` | Draws that had all the picked numbers |
| `small_sample_below` | Below this `sample`, the page warns that the result is noise |
| `companions` | One row per other number, from 1 to the highest number in play |
| `count` | Sample draws in which this number was drawn too |
| `draws` (row) | Sample draws in which this number could be drawn |
| `rate` | `count / draws` (`null` when `draws` is 0) |
| `expected` | What chance predicts: each of those draws adds `(7 − k) / (N − k)` for k picked numbers, e.g. 6/51 ≈ 11.8% for one number in 1–52 (`(8 − k) / (N − k)` with the bonus) |
| `expected_rate` | `expected / draws` |
| `ratio` | `count / expected`: 1.0 = as chance predicts |

The sample shrinks fast: about 1 draw in 7 has a given number, so one picked number gives a
sample of about 180 draws, two give about 22 and three only about 2. With a small sample, a
companion drawn 2 or 3 times already looks far above chance, as 52 does above (1 of 2
draws). That is noise, not a pattern.

| Problem | 400 message for `numbers` |
|---|---|
| Missing | `Pick 1 to 6 numbers, e.g. numbers=7,23.` |
| Not whole numbers (`7,x`, `1.5`, empty) | `Send whole numbers separated by commas, e.g. 7,23.` |
| 7 or more | `Pick 1 to 6 numbers, not 7.` |
| 0 or 53 | `Every number must be from 1 to 52.` |
| A number twice | `The numbers must all be different.` |
| Outside the `era` (e.g. 51 with `era=49`) | `51 is not in the 1-49 era.` |

## POST `check/`

Compares one line of 7 numbers with every past draw. Nothing is stored. The answer says how
many draws matched 7, 6, … 0 of the numbers, next to how many draws chance predicts, and
lists the draws with 3 or more matches.

Send a JSON body with exactly 7 different whole numbers from 1 to 52, in any order:

```
POST /api/lotto-max/check/
Content-Type: application/json

{"numbers": [7, 1, 2, 3, 4, 5, 6]}
```

```json
{
  "numbers": [1, 2, 3, 4, 5, 6, 7],
  "draws": 1297,
  "summary": [
    {"matches": 7, "draws": 0, "with_bonus": 0, "expected": 0.0},
    {"matches": 6, "draws": 0, "with_bonus": 0, "expected": 0.0041},
    {"matches": 5, "draws": 0, "with_bonus": 0, "expected": 0.2541},
    {"matches": 4, "draws": 9, "with_bonus": 2, "expected": 5.7422},
    {"matches": 3, "draws": 56, "with_bonus": 4, "expected": 56.9679},
    "... down to matches 0"
  ],
  "results": [
    {"date": "2026-05-26", "era": 52, "numbers": [3, 4, 5, 12, 22, 32, 34], "bonus": 45,
     "source": "wclc-inception", "matched": [3, 4, 5], "bonus_matched": false},
    "... 64 more, newest first"
  ]
}
```

| Field | Meaning |
|---|---|
| `numbers` | The line, sorted |
| `draws` | Draws checked (all of them) |
| `summary` | One row per number of matches, from 7 down to 0 |
| `summary[].draws` | Draws that matched exactly that many numbers |
| `summary[].with_bonus` | Of those, draws whose bonus number was also on the line |
| `summary[].expected` | Draws expected by chance. Each draw adds its own era's probability (see `stats/odds/`), so the three number ranges are mixed correctly. Rounded to 4 decimals |
| `results` | Draws with 3 or more matches, newest first: the [draw shape](#draw-shape) plus `matched` (the line's numbers in the draw) and `bonus_matched` |

Errors (400, with the field `numbers`):

| Body | Message |
|---|---|
| `"numbers"` missing, or not a list | `Send a list of 7 numbers.` |
| 3 numbers | `Send exactly 7 numbers, not 3.` |
| `"7"`, `7.5` or `true` | `Every number must be a whole number.` |
| 0 or 53 | `Every number must be from 1 to 52.` |
| A number twice | `The numbers must all be different.` |

The API has no login, so `POST` needs no CSRF token, even in a browser that is logged in to
the Django admin.
