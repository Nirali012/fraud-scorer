# Fraud Scorer

A Django website that scores payments for fraud risk, with an SQLite database.

## First-time setup

You need Python 3.12 or newer. In the folder that contains `manage.py`:

    python -m venv venv
    venv\Scripts\activate          (Windows)
    source venv/bin/activate       (Mac or Linux)
    python -m pip install -r requirements.txt
    python manage.py migrate            creates db.sqlite3 and its tables
    python manage.py seed_data          adds made-up data
    python manage.py createsuperuser    creates your login
    python manage.py runserver

- Website: http://127.0.0.1:8000/
- Database: http://127.0.0.1:8000/admin/

After that, you only need to activate `venv` and run `runserver`.

## Where things are

| File | What it does |
|---|---|
| `db.sqlite3` | The database. Created by `migrate`. |
| `scorer/models.py` | The tables. |
| `scorer/services.py` | Reads from and writes to the database. |
| `scorer/scoring.py` | The rules, points and cut-offs. |
| `scorer/views.py` | Prepares the data for each page. |
| `scorer/admin.py` | What the admin page shows. |
| `scorer/templates/scorer/` | The HTML pages. |
| `scorer/static/scorer/style.css` | The design. |
| `scorer/tests.py` | Tests. Run them with `python manage.py test`. |

## Good to know

- **Fresh data:** `python manage.py seed_data --reset` deletes all customers,
  transactions and alerts, then adds new sample data. Logins are kept.
- **Changing a table:** edit `models.py`, then run `makemigrations` and `migrate`.
- **Analysts:** add users in the admin page. Without "Staff status" they can use
  the website but not the admin page.
- **Before you put it online:** change `SECRET_KEY`, set `DEBUG = False`, and
  fill in `ALLOWED_HOSTS` in `config/settings.py`.
