# LottoMaxGUL — Guide for Claude Code

An **unofficial, open-source** web page that shows Lotto Max (Canada) winning numbers and statistics.
Reply to the user in **English**, or in Korean when the user writes in Korean. Write code, comments and commit messages in English.

Read `docs/SPEC.md` first for the full feature spec.

## Tech stack

- **Backend**: Python 3.12+, Django 5.2 LTS, Django REST Framework, SQLite (development)
- **Frontend**: AngularJS 1.8.3 (legacy, chosen on purpose), angular-route
- **Charts**: angular-chart.js 1.1.1 + **Chart.js 2.9.4**
  - ⚠️ angular-chart.js 1.x only works with Chart.js **2.x**. Do not upgrade to Chart.js 3 or 4.
- **No build tool**: npm is only used to download libraries; Django serves `node_modules` as static files.
- **Docker**: development runs in Docker Compose (one `web` service). See "Docker" below.
- **Data**: `lotto_max_draws.csv` from the Kaggle dataset `lottizen/canada-lottery-draw-history` (CC BY 4.0)

## Directory layout (target)

```
lottomaxgul/
├── config/                 # Django project (settings, urls)
├── apps/                   # Django apps live here (apps/<app_name>, app name "apps.<app_name>")
│   └── draws/
│       ├── models/
│       │   ├── __init__.py # imports the concrete models
│       │   ├── base.py     # abstract Draw, DrawNumber
│       │   └── lottomax.py # LottoMaxDraw, LottoMaxNumber
│       ├── eras.py         # date -> number range (era)
│       ├── stats.py        # statistics (pure functions, easy to test)
│       ├── api/
│       │   ├── serializers.py  # DRF serializers
│       │   ├── apiviews.py     # DRF APIViews only (incl. generic views like ListAPIView)
│       │   ├── viewsets.py     # DRF ViewSets only (when needed)
│       │   └── urls.py         # mounted at /api/lotto-max/
│       ├── views.py        # Django template views only (never DRF views)
│       ├── urls.py         # page routes, mounted at / (IndexView)
│       ├── management/commands/
│       │   ├── import_kaggle.py    # download CSV + import (safe to run repeatedly)
│       │   ├── update_draws.py     # download + import + validate + delete old versions
│       │   └── validate_draws.py   # data validation
│       └── tests/
├── scripts/update_draws.sh # runs update_draws for cron (log, lock, --scheduled switch)
├── frontend/               # AngularJS app, served as static files
│   ├── index.html          # shell page: the only Django template here (nav, ng-view, footer)
│   ├── app.js              # module, constants (API_URL, ERAS), routes
│   ├── services/api.js     # LottoMaxApi: the only place that calls $http
│   ├── controllers/        # one file per controller (home, draws, frequency, nav)
│   ├── views/              # route templates (plain static HTML, not Django templates)
│   └── css/app.css
├── data/raw/               # downloaded CSVs (not committed)
├── docs/SPEC.md
├── Dockerfile              # node stage (npm install) + python stage
├── compose.yaml
├── .dockerignore
├── requirements.txt
└── package.json
```

Static files setting:
```python
STATICFILES_DIRS = [
    BASE_DIR / "frontend",
    ("vendor", BASE_DIR / "node_modules"),
]
```

## Frontend rules

- **No `{{ }}` in `frontend/index.html`.** Django renders that file, so it would eat AngularJS
  expressions (`{{item}}` silently becomes ""). Use `ng-class` / `ng-bind` there, or put the
  markup in `views/`. A test checks the source file (`apps/draws/tests/test_views.py`).
- `views/*.html` are static files loaded by ngRoute, so `{{ }}` is fine there.
- Controllers use `controllerAs` (e.g. `home`, `draws`, `frequency`) and the array form for
  injection (`["$http", function ($http) {...}]`), so the code survives minification.
- Only `LottoMaxApi` (`services/api.js`) calls `$http`. Its methods resolve with the response
  body and reject with a message to show the user.
- When a page can send overlapping requests (filters, paging), only the newest response may
  update it (a `requestId` counter, see `controllers/draws.js`).
- Loading: `<p class="loader" ng-if="..." role="status">Loading…</p>` (fades in after 0.3 s).
- Charts: swap them with `ng-if`, not `ng-show` (Chart.js 2 cannot size a hidden chart). In a
  mixed chart, Chart.js 2 draws the first dataset on top, so lines go before bars.
- Statistics get a "How is this calculated?" panel (`<details class="explain">`, see
  `docs/SPEC.md`, "Explanation panels"). Its numbers come from an `explanation(data)` helper in
  the controller, not long expressions in the view, and it links to `docs/PROBABILITY.md`
  through `PROBABILITY_URL`.
- `STATIC_URL` (`app.js`) and `PAGE_SIZE` (`controllers/draws.js`) must match `config/settings.py`.
- Run the dev server and hard-reload (Cmd+Shift+R) after changing frontend files; browsers
  cache static files.

## Data rules (important)

1. **Eras (number ranges)**: Lotto Max has changed its number range twice.
   - 2009-09-25 to 2019-05-13: 1–49 (era=49), Friday draws only
   - 2019-05-14 to 2026-04-13: 1–50 (era=50), Tuesday and Friday draws
   - 2026-04-14 onward: 1–52 (era=52), Tuesday and Friday draws
   - ⚠️ After importing, **verify the boundaries against the CSV** by checking the maximum number per era. If the data disagrees, trust the data, fix the code and tell the user.
2. **Always normalize frequency**: count of appearances ÷ number of draws in which that number could have been drawn.
   51 and 52 could only be drawn from 2026-04-14 on, so raw counts must not be compared directly.
3. **Store the bonus number separately**, and let an API parameter decide whether it counts in statistics (default: excluded).
4. **MaxMillions are not in the data** (main draw only).
5. **Imports are idempotent**: `date` is the unique key; use `update_or_create`.
6. **Do not guess the CSV columns**: open the file first and match its structure.

## Legal and display rules (show in every page footer)

- Attribution (required by CC BY 4.0):
  `Data: Lottizen (https://lottizen.com), CC BY 4.0. Winning numbers originally published by OLG, BCLC, WCLC, Loto-Québec and Atlantic Lottery.`
- Unofficial notice: `Unofficial project. Not affiliated with or endorsed by OLG, BCLC or any lottery operator.`
- **Do not use OLG/BCLC logos or official images.**
- On statistics pages: `Draws are independent. Past frequency does not predict future results.`
- **Do not scrape** OLG, BCLC or PlayNow sites (their terms prohibit it).
- Keep secrets such as API keys and Kaggle tokens in `.env` only, and never commit them.

## Docker

Run everything through Docker Compose. The source folder is mounted into the container, so code changes reload immediately.

```bash
cp .env.example .env                       # add Kaggle credentials
docker compose build

# New apps go under apps/ (then set name = "apps.<app_name>" in its apps.py):
mkdir -p apps/<app_name>
docker compose run --rm web python manage.py startapp <app_name> apps/<app_name>

docker compose up                          # http://localhost:8000
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py import_kaggle
docker compose run --rm web python manage.py validate_draws
docker compose run --rm web python manage.py update_draws   # later updates, in one step
docker compose run --rm web python manage.py test
```

Notes:
- `db.sqlite3` and `data/raw/` stay in the project folder on the host (gitignored), so they survive container rebuilds.
- `KAGGLEHUB_CACHE` points to `data/raw/kagglehub` so downloads are kept on the host too.
- `node_modules` comes from the image (anonymous volume). After changing `package.json`, run
  `docker compose up --build -V`. The `-V` (`--renew-anon-volumes`) matters: without it,
  Compose reuses the old anonymous volume and keeps the old `node_modules`.
  (`docker compose run --rm` always starts with a fresh volume, so it is not affected.)
- After changing `requirements.txt`, run `docker compose build` (or `docker compose up --build`).
- Read settings such as `SECRET_KEY`, `DEBUG` and `ALLOWED_HOSTS` from environment variables (`.env`).
- Production setup (gunicorn, PostgreSQL, nginx) is Phase 6. Do not add it earlier.

## Without Docker (optional)

```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
npm install
python manage.py migrate
python manage.py runserver
```

## How to work

- Follow the phases in `docs/SPEC.md` in order, and check with the user at the end of each phase.
- Write unit tests for the statistics logic (`stats.py`).
- Make small, focused changes rather than one large change.
- One step per commit: never bundle unrelated files into one commit.

## Code style (Python)

Follow the user's style (see `apps/draws/eras.py`):

- Imports: grouped under comment headers, in this order, with two blank lines after the
  last group. Inside each group, `from x import y` lines first, then plain `import x`
  lines, each alphabetical. Leave out empty groups.
  - `# Python`: standard library
  - `# Django`: Django itself
  - `# Package`: third-party libraries (rest_framework, dotenv, kagglehub, ...)
  - `# Project`: imports from another app in this project
  - `# App`: imports from the same app
  ```python
  # Python
  from datetime import date

  # Django
  from django.test import SimpleTestCase

  # App
  from apps.draws.eras import era_for
  ```
- Always wrap a call, `def`, tuple, list or import that has 2+ items, even a short one:
  put each further item on its own line, aligned with the first:
  ```python
  DEBUG = os.environ.get("DEBUG",
                         "0") == "1"
  ERAS = (49,
          50,
          52)

  def save(self,
           *args,
           **kwargs):

  from apps.draws.models import (LottoMaxDraw,
                                 LottoMaxNumber)
  ```
- When an expression is wrapped, the operator (`|`, `and`, `+`, ...) ends the line.
- Parentheses around `if` conditions: `if (draw_date < FIRST_DRAW):`
- Comparisons: never use `>` or `>=`; always write them with `<` or `<=`
  (e.g. `1 <= n`, not `n >= 1`; `a < b <= c` for ranges).
- Blank lines:
  - `class` and `def`: the docstring comes right after the `class`/`def` line, then one
    blank line (without a docstring: one blank line right after the `class`/`def` line)
  - two blank lines before `class Meta` when it follows fields
  - one blank line above and below every `return` / `raise`
  - one blank line after a finished `for` / `with` / `if` block
    (for an `if`/`elif`/`else` chain: after the whole chain)
  - two blank lines between methods in a class
  ```python
  def era_for(draw_date):
      """Return the highest number in play (49, 50 or 52) on draw_date."""

      if (draw_date < FIRST_DRAW):

          raise ValueError(f"Lotto Max did not exist before {FIRST_DRAW}: {draw_date}")

      if (draw_date < ERA_50_START):

          return 49

      return 52
  ```
- Double quotes, 4-space indents.
- More rules may come; when in doubt, copy the style of `apps/draws/eras.py`.

## Code style (JavaScript, HTML, CSS)

Follow the user's style (see `frontend/controllers/frequency.js`, `frontend/views/draws.html`
and `frontend/css/app.css`). The Python rules carry over where they fit: wrap 2+ items one per
line, the operator ends a wrapped line, never use `>` or `>=`, double quotes.

- **All three**: tabs for indentation (spaces only to line up a wrapped item).
- **JavaScript**:
  - Each file is wrapped in `(` `function ()` `{` `"use strict"; ...` `}` `)();`.
  - Braces on their own line (Allman). Named functions put `function` on its own line:
    ```js
    function
    nextDrawDate(from)
    {
    ```
  - Promise callbacks are named: `function successCallback(data)`, `function errorCallback(message)`
    (again with `function` on its own line).
  - Short calls wrap like Python, aligned with the first item: `get("draws/",` / `params)`.
    AngularJS registration and calls whose arguments are functions or objects open the
    parenthesis, put each argument on its own line, and close it on its own line:
    `angular.module(` / `"lottoMax"` / `).controller(` / ... / `);`.
  - Objects with 2+ keys: one key per line, aligned, keys in alphabetical order
    (also the `vm.x = ...` assignments at the top of a controller).
  - One blank line before a `return` that follows a block; two blank lines between functions.
- **HTML**:
  - Attributes in alphabetical order; with 2+ attributes, one per line, aligned with the first.
  - With 2+ classes, one class per line (`class="chart` / `chart-bar"`).
  - A wrapped element puts its text on its own line and the closing tag on its own line.
  - One blank line between sibling blocks. Void elements close with ` />` (`<input ... />`).
  - Inside `{{ }}`, no spaces: `{{draw.date | date:"EEE, MMM d, y"}}`.
- **CSS**:
  - `{` on its own line; properties (and custom properties) in alphabetical order.
  - Uppercase hex colours (`#2F5D8A`); multi-value lists such as `font-family` one per line.
  - Two blank lines between rules; a section comment sits directly above its first rule.
