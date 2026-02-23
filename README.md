# Seek.com.au Parser

Two-step parser for SEEK job listings using official API endpoints.

## What it does

1) `modules/1_get_listening.py`
   - Calls the SEEK search API
   - Saves a minimal set of fields to `JobListing` (job_id, title, company, url)

2) `modules/2_get_info.py`
   - Iterates `JobListing`
   - Calls the GraphQL job details API
   - Saves full details to `JobDetail`

## Project structure

- `seekcom_project/` - Django project
- `seekcom_project/parser_app/models.py` - data models
- `modules/1_get_listening.py` - listing parser
- `modules/2_get_info.py` - detail parser
- `modules/load_django.py` - Django bootstrap for standalone scripts

## Setup

1) Create and activate venv
2) Install requirements

```
pip install -r requirements.txt
```

3) Configure database in `seekcom_project/settings.py`
4) Run migrations

```
python manage.py makemigrations
python manage.py migrate
```

## Run parsers

```
python modules/1_get_listening.py
python modules/2_get_info.py
```

## Notes

- Both parsers use API requests (no HTML parsing).
- `modules/2_get_info.py` requires a valid `GRAPHQL_STATIC_VARIABLES` set and cookies.
- Update headers/cookies if you get 401/403.
