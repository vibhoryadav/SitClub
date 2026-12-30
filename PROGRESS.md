# SitClub progress

## M0 · Milestone 1 — Project setup

Date 2026-12-31

Status complete for local application setup. Docker execution and visual review
remain unverified on this host.

- Added Django application shell, SQLite configuration, bundled IBM Plex fonts,
  design tokens and initial accessible home markup.
- Added local Compose configuration with nginx, CI, MIT licence and setup docs.
- Added setup tests and evidence checklist.

Verification

- `python -m pytest` — 6 passed.
- `SITCLUB_DEBUG=1 python manage.py check` — no issues.
- `SITCLUB_DEBUG=1 SITCLUB_DATABASE_PATH=work/check.sqlite3 python manage.py migrate --noinput` — all migrations applied.
- Docker Compose execution — NEEDS HUMAN, Docker unavailable on this host.
