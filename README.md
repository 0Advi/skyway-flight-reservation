# SkyWay — Flight Reservation System

A Flask web application for searching, booking, and managing flight reservations,
with a full admin panel for managing flights, bookings, and the database itself.

---

## Quick Start

From the project root, run these three commands:

```bash
python3 -m venv venv
```

```bash
venv/bin/pip install -r requirements.txt
```

```bash
venv/bin/python main.py
```

Then open **http://127.0.0.1:5001** in your browser.

**The first start takes a minute or two** while sample data is generated — wait for
`Running on http://127.0.0.1:5001` to appear before opening the page. Every start
after that is instant. Press `Ctrl+C` to stop the server.

If you have already set up the venv, starting the app again is just the last command.

### Why `venv/bin/python` and not `python`?

Calling `venv/bin/python` directly always uses the right interpreter, with no
activation step. It is worth using because two common setups break the usual
`source venv/bin/activate` + `python main.py` recipe:

- **A shell alias for `python`.** If your shell has `alias python=...` (check with
  `alias python`), zsh expands the alias *before* looking at your PATH, so it
  bypasses the virtual environment even when it is active, and you get
  `ModuleNotFoundError: No module named 'flask'`. Using `python3` avoids this.
- **A renamed or moved project folder.** A virtual environment stores its own
  absolute path, so renaming the folder breaks activation. See Troubleshooting.

If you prefer activating, use `source venv/bin/activate` and then `python3 main.py`.

### About the port

The app runs on **5001**, not the Flask default of 5000, because macOS uses port
5000 for AirPlay Receiver. Set `PORT` to use a different one:

```bash
PORT=8000 venv/bin/python main.py
```

---

## Default Login

| Role  | URL                          | Username | Password     |
|-------|------------------------------|----------|--------------|
| Admin | http://127.0.0.1:5001/admin  | `admin`  | `dreamer@01` |

Regular users can sign up at `/register`. Passwords must be at least 10
characters and are checked against a list of common choices. If the admin
password ever stops working, reset it with `venv/bin/python reset_admin.py`.

Login attempts are rate limited -- 5 per minute on the admin form, 10 on the
passenger form. If you lock yourself out while testing, wait a minute or restart
the app.

---

## Project Structure

```
.
├── main.py             # Entry point — run this to start the server
├── app.py              # Flask app, database, and login setup
├── models.py           # Database tables (User, Flight, Booking, Airport, Airline)
├── routes.py           # All URLs and page logic
├── forms.py            # Form definitions and validation
├── utils.py            # Helpers + the sample data loaded on first run
├── currency.py         # Exchange rates and price formatting (single source)
├── templates/_pagination.html  # Shared page control for the admin lists
├── migrations/         # Database schema history (Flask-Migrate)
├── seed_data.py        # Optional: load a larger demo dataset (see below)
├── reset_admin.py      # Optional: reset the admin password
├── requirements.txt    # Python dependencies
├── .env.example        # Example configuration (all values optional)
├── static/
│   ├── css/            # Stylesheet
│   ├── js/             # Page scripts
│   └── images/         # Destination category icons
├── templates/
│   ├── admin/          # Admin panel pages
│   ├── auth/           # Login and registration pages
│   └── *.html          # Main site pages
├── venv/               # Virtual environment (not committed)
└── instance/           # Auto-created; holds the SQLite database file
```

---

## Features

**For users**
- Register, log in, and manage a profile (details and password)
- Search flights by origin, destination, date, and party size (up to 9)
- Filter results by airline, departure window and maximum price; sort by
  price, departure time or duration
- See nearby dates with availability when a search returns nothing
- Book a whole party under one reference, and view or cancel bookings
- Browse curated destination categories — beaches, mountains, heritage, wildlife

Prices are shown in six currencies from a single rate table in `currency.py`;
change the rates there and the API, the pages and the currency selector all
follow.

**For admins**
- Dashboard with flight, booking, and user counts
- Add, edit, and delete flights
- View and cancel any booking
- Browse the database schema and every table's contents
- Run SQL queries directly from the browser, with query history

**JSON API**
- `GET /api/airports` — list all airports
- `POST /api/flights/search` — search flights (`origin_id`, `destination_id`, `departure_date`)

---

## Configuration

Everything has a working default, so no configuration is needed to run locally.
To change something, copy `.env.example` to `.env` and edit it, or set the
variable on the command line:

| Variable         | Default                              | Purpose                          |
|------------------|--------------------------------------|----------------------------------|
| `PORT`           | `5001`                               | Port the dev server listens on   |
| `SESSION_SECRET` | `dev_secret_key`                     | Session signing key — change for production |
| `DATABASE_URL`   | SQLite at `instance/flight_reservation.db` | Database connection string |
| `SKYWAY_ENV`     | unset                                | Set to `production` to require a real `SESSION_SECRET` |
| `RATELIMIT_STORAGE_URI` | `memory://`                   | Where login rate limits are counted |

### Using PostgreSQL instead of SQLite

1. Uncomment `psycopg2-binary` in `requirements.txt` and reinstall.
2. Set the connection string:
   ```bash
   export DATABASE_URL=postgresql://user:password@localhost:5432/flight_reservation
   ```

---

## Loading a Larger Demo Dataset

The app seeds a small dataset automatically on first run. For a bigger one
(20 airports, 10 airlines, 50 users, 210 flights, 100 bookings):

```bash
venv/bin/python seed_data.py
```

> **Warning:** this **deletes all existing data first**, including any accounts
> and bookings you created. It also sets the admin password to `admin123`.

## Starting Over

To wipe the database and start fresh, delete it and restart the app:

```bash
rm -rf instance && venv/bin/python main.py
```

---

## Changing the Database Schema

The schema is managed by Flask-Migrate. Migrations are applied automatically when
the app starts, so a fresh database is built from them and an existing one is
brought forward -- normally you never need to run anything by hand.

After editing `models.py`, record the change:

```bash
FLASK_APP=app.py venv/bin/flask db migrate -m "what changed"
```

Read the generated file under `migrations/versions/` before applying it -- Alembic
guesses, and it does not always guess correctly. Then:

```bash
FLASK_APP=app.py venv/bin/flask db upgrade
```

`flask db downgrade` steps back one revision, and `flask db current` shows where
the database is.

---

## Tech Stack

- **Backend:** Python 3.11+, Flask, SQLAlchemy, Flask-Login, Flask-WTF, Flask-Migrate, Flask-Limiter
- **Frontend:** Bootstrap 5, Font Awesome, vanilla JavaScript
- **Database:** SQLite for development, PostgreSQL supported for production

## Running in Production

Use a real WSGI server rather than the development server, and set a real secret.
With `SKYWAY_ENV=production` the app refuses to start if `SESSION_SECRET` is
missing or still the development default, so a misconfigured deploy fails loudly
instead of running with a publicly known key:

```bash
SKYWAY_ENV=production SESSION_SECRET="$(python3 -c 'import secrets;print(secrets.token_hex(32))')" venv/bin/gunicorn --bind 0.0.0.0:5001 main:app
```

Two things to know when running more than one worker:

- Login rate limits are counted in memory per process, so each worker enforces
  its own. Point `RATELIMIT_STORAGE_URI` at Redis to share one limit.
- Schema migrations run at startup, so every worker tries to apply them at once.
  Run `flask db upgrade` as a separate deploy step instead, before starting the
  server.

---

## Troubleshooting

**`ModuleNotFoundError: No module named 'flask'`**
The virtual environment isn't being used. Run the app as `venv/bin/python main.py`
instead of `python main.py`. If you did activate the venv and still see this, check
whether `python` is aliased on your system with `alias python` — if it is, use
`python3 main.py` instead, since zsh expands aliases before checking your PATH.

**You renamed or moved the project folder, and now nothing works**
A virtual environment hardcodes its own absolute path, so it breaks when the folder
moves. Rebuild it — this is quick and safe:
```bash
rm -rf venv && python3 -m venv venv && venv/bin/pip install -r requirements.txt
```

**`Address already in use` / `Port 5001 is in use`**
Something else has the port. Use another one with `PORT=8000 venv/bin/python main.py`.
If you specifically want port 5000 on macOS, turn off AirPlay Receiver in
System Settings → General → AirDrop & Handoff.

**The page loads but looks unstyled**
Bootstrap and Font Awesome load from a CDN, so check your internet connection.

**Admin login is rejected**
Run `venv/bin/python reset_admin.py` to reset the password to `dreamer@01`.

**Search returns no flights**
Sample flights only cover the next 30 days. Pick a date in that range, or reseed
with `rm -rf instance && venv/bin/python main.py`.
