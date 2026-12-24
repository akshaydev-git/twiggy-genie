# Twiggy Genie

Simulated food ordering for India AI Open. No real payments or deliveries.

## Local development

Use Python 3.14 from the repository root. Create a virtual environment with
`python -m venv .venv` and activate it with `.venv\Scripts\Activate.ps1` on Windows
or `source .venv/bin/activate` on Unix.

```sh
python -m pip install -r requirements.txt
python -m backend.catalogue
python -m backend.seed
python -m pytest
python -m uvicorn backend.main:app --port 8000
```

Check [health](http://127.0.0.1:8000/healthz). The catalogue command downloads the
official v1 archive once and verifies its SHA-256 on each run. For offline use,
place the original archive at `data/v1.zip`. The dataset stays out of Git.
The seed command creates the catalogue tables in `twiggy.db` and refreshes
rows by ID. Run it again safely after restarting the application.

For a disposable local Docker instance, run `docker build -t twiggy .` followed
by `docker run --rm -p 127.0.0.1:8000:8000 twiggy`. The resulting image includes
the dataset. Keep it local.

## Data and migration plan

The source has 20 restaurants each in Bengaluru, Chennai, Delhi, Hyderabad,
Mumbai and Pune. 111 are open. Use the supplied is_open flag for ordering.
Each restaurant has 25 dishes. Keep original identifiers including R001 and
D0001. The 40 intents are evaluation fixtures only.

Map restaurant id, name, city, cuisine, lat, lng, rating, open_hours, is_open
and price_band directly. Exclude untrusted description text. Map dish id,
restaurant_id, name, veg_type, jain_friendly, spice_level, allergens, price
(whole rupees), prep_minutes and rating. Normalize profile peanuts to peanut.
Delivery speed and default address coordinates are unspecified.

Use Alembic revisions against local SQLite or PostgreSQL via DATABASE_URL.
Seed by primary key in one transaction after validating the archive. Preserve
user and order data across repeated seeds.
