# SitClub

SitClub is a self-hosted Git hosting project for clubs, students, and small teams.
The first milestone establishes the application shell and local development setup.
Repository hosting and accounts are not available yet.

## Run with Docker

Install Docker with Compose, then run

```sh
docker compose up --build
```

Open http://localhost:8080. Stop with `docker compose down`. The database persists
in the named volume. This development configuration uses Django's development
server and is bound to loopback. Do not expose it to the internet.

## Run locally

Install Python 3.12 or newer and Git, then run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export SITCLUB_DEBUG=1
python manage.py migrate
python manage.py runserver
```

Open http://localhost:8000. Debug mode generates a temporary secret when none is
provided. For non-debug use, set a strong `SITCLUB_SECRET_KEY` and configure
`SITCLUB_ALLOWED_HOSTS`. Environment variables are read from the process.
The example file documents local settings and is not loaded automatically.

## Verify

```sh
python -m pytest
SITCLUB_DEBUG=1 python manage.py check
```

## Project status

See [PROGRESS.md](PROGRESS.md) and [docs/CHECKLIST.md](docs/CHECKLIST.md).
The Compose setup is for local development. Public deployment requires a
production application server, HTTPS, hardened proxy configuration, persistent
secrets and the remaining security work described in the PRD.

## Licence

SitClub is MIT licensed. Bundled fonts have separate licences in
`core/static/core/fonts/`. See [THIRD_PARTY.md](THIRD_PARTY.md).
