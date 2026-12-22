# LottoMaxGUL

Unofficial, open-source Lotto Max results and statistics, built with Django and AngularJS.

> **Unofficial project.** Not affiliated with or endorsed by OLG, BCLC, WCLC, Loto-Québec, Atlantic Lottery or any lottery operator. Always confirm results with the official operator.

## Features (planned)

- Winning numbers and draw dates since 2009
- Number frequency charts, split by number range (1-49, 1-50, 1-52)
- Odds tables (old 1-50 vs new 1-52 format)
- "Check my numbers" against past draws
- Hot/cold numbers, common pairs, sum and odd/even distributions

Lottery draws are independent random events. Past frequency does not make any number more or less likely to be drawn.

## Quick start

With Docker:

```bash
cp .env.example .env        # add your Kaggle credentials
docker compose build
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py import_kaggle
docker compose up           # http://localhost:8000
```

Without Docker:

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
npm install
cp .env.example .env        # add your Kaggle credentials
python manage.py migrate
python manage.py import_kaggle
python manage.py runserver
```

## Data and attribution

Draw data: [Lottizen](https://lottizen.com), *Canada Lottery Draw History* on Kaggle, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Winning numbers originally published by OLG, BCLC, WCLC, Loto-Québec and Atlantic Lottery.

## Play responsibly

Lottery games are a form of gambling. Play for entertainment only.
