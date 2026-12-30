# SitClub progress

## M0 · Milestone 1 — Project setup

Date 2026-12-31

Status complete for local application setup. Compose verified on Docker Desktop.
Visual and accessibility review remains pending.

- Added Django application shell, SQLite configuration, bundled IBM Plex fonts,
  design tokens and initial accessible home markup.
- Added local Compose configuration with nginx, CI, MIT licence and setup docs.
- Added setup tests and evidence checklist.

Verification

- `python -m pytest` — 6 passed.
- `SITCLUB_DEBUG=1 python manage.py check` — no issues.
- `SITCLUB_DEBUG=1 SITCLUB_DATABASE_PATH=work/check.sqlite3 python manage.py migrate --noinput` — all migrations applied.
- `docker compose up --build -d` — app and nginx started with a fresh volume.
- HTTP smoke test — home page and bundled font served through nginx, with CSP.
- `docker compose exec -T app python -m pytest -q` — 6 passed in the container.
