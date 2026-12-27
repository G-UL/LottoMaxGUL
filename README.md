# LottoMaxGUL

Unofficial, open-source Lotto Max results and statistics, built with Django and AngularJS.

> **Unofficial project.** Not affiliated with or endorsed by OLG, BCLC, WCLC, Loto-Québec, Atlantic Lottery or any lottery operator. Always confirm results with the official operator.

## Features

Available now (open http://localhost:8000 after the quick start):

- **Home**: the latest winning numbers and the next draw date
- **Draws**: every draw since 2009, filtered by number range and date, with page numbers
- **Frequency**: how often each number was drawn, compared with chance so the 1-49, 1-50
  and 1-52 ranges can be compared fairly; filters for range, last N draws and the bonus number

Planned:

- Odds tables (old 1-50 vs new 1-52 format)
- "Check my numbers" against past draws
- Hot/cold numbers, common pairs, sum and odd/even distributions

Lottery draws are independent random events. Past frequency does not make any number more or less likely to be drawn.

## Quick start

With Docker:

```bash
cp .env.example .env        # add your KAGGLE_API_TOKEN
docker compose build
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py import_kaggle
docker compose run --rm web python manage.py validate_draws
docker compose up           # http://localhost:8000
```

Without Docker:

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
npm install
cp .env.example .env        # add your KAGGLE_API_TOKEN
python manage.py migrate
python manage.py import_kaggle
python manage.py validate_draws
python manage.py runserver
```

`import_kaggle` downloads the [Lottizen dataset](docs/DATA.md) and imports the Lotto Max draws.
It is safe to run again at any time. `validate_draws` then checks the imported data. See [docs/DATA.md](docs/DATA.md#commands) for every
command, its options and the data files.

## API

The REST API lives under `/api/lotto-max/` (draws, latest draw, number frequency, odds).
See [docs/API.md](docs/API.md) for every endpoint, its parameters and example responses.

## Data and attribution

Draw data: [Lottizen](https://lottizen.com), *Canada Lottery Draw History* on Kaggle, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Winning numbers originally published by OLG, BCLC, WCLC, Loto-Québec and Atlantic Lottery.

## License

The code is licensed under the [MIT License](LICENSE). Third-party libraries and data keep
their own licenses: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Play responsibly

Lottery games are a form of gambling. Play for entertainment only.
