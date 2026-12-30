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

## M1 · Milestone 2 — Accounts and permissions

Date 2026-12-31

- Added registration, sign-in, POST-only sign-out, password change and
  password-confirmed account deletion.
- Added shared account ownership checks, case-insensitive username uniqueness,
  and required terms and age declarations.
- Repository, token and comment cleanup will be added alongside their models.
  Published legal policies and sign-in rate limits remain on the checklist.

Verification

- `python -m pytest -q` — 10 passed.
- `python manage.py check` — no issues.
- `python manage.py makemigrations --check --dry-run` — no changes detected.
- `python manage.py migrate --noinput` — account migration applied to a copy of
  the milestone 1 database.

## M2 · Milestone 3 — Repositories and Git over HTTP

Date 2026-12-31

- Added public and private repositories with create, rename and deletion.
- Added clone, fetch and owner push using system Git, with revocable access
  tokens and account cleanup for repository storage and token records.
- Added Git process and request limits, isolated Git configuration, and
  proxy rate limits. The storage limit is a per-repository admission check.

Verification

- `python -m pytest -q` — 16 passed, including real Git client operations,
  private and missing response parity, revocation, owner-only pushes,
  disabled hooks, and request and storage limits.
- `python manage.py check` — no issues.
- `python manage.py makemigrations --check --dry-run` — no changes detected.
- `docker compose up --build -d` — app and proxy started, HTTP smoke test passed.
- `docker compose exec -T app python -m pytest -q` — 16 passed.

Private Git clients send their token on the first request to preserve the
same 404 response as missing repositories. The README documents the command.

## M3 · Milestone 4 — Repository browsing

Date 2026-12-31

- Added branch selection, directory and file views, raw plain-text responses,
  and escaped README previews.
- Added paged commit history and bounded diffs for commits reachable from the
  selected branch. Merge diffs compare with the first parent.
- Added tests for new pushes appearing on page load, private route parity,
  escaping, path and ref validation, and output limits.

Verification

- `python -m pytest -q` — 20 passed.
- `python manage.py check` — no issues.
- `python manage.py makemigrations --check --dry-run` — no changes detected.
- `docker compose up --build -d` — app and proxy started, HTTP smoke test passed.
- `docker compose exec -T app python -m pytest -q` — 20 passed.

README rendering uses a limited Markdown renderer with literal HTML, links and images.

## M4 · Milestone 5 — Collaborators and issues

Date 2026-12-31

- Added owner-managed read and write collaborator roles and a shared repository
  list in account settings.
- Added issue creation, comments, open and closed lists, and explicit close and
  reopen actions. Issue authors, writers and owners can change issue state.
- Account deletion preserves issue and comment text in other repositories and
  clears author attribution.

Verification

- `python -m pytest -q` — 25 passed without warnings. Coverage includes real Git
  read and write role checks, revoked access, issue visibility, CSRF, escaping,
  and author anonymization.
- `python manage.py check` — no issues.
- `python manage.py makemigrations --check --dry-run` — no changes detected.
- `docker compose up --build -d` — app and proxy started, HTTP smoke test passed.
- `docker compose exec -T app python -m pytest -q` — 25 passed without warnings.

## M5 · Milestone 6 — Legal pages, site settings and accessibility

Date 2026-12-31

- Added editable drafts for Privacy, Terms, Cookie and Refund policies, and a
  setup notice until the operator supplies legal name, contact email and address.
- Added staff-only controls for registration and the repository push admission limit.
- Added focusable skip targets, linked form error summaries, keyboard-accessible
  source scrolling, and responsive form and footer controls.

Verification

- `python -m pytest -q` — 29 passed.
- `python manage.py check` — no issues.
- `python manage.py makemigrations --check --dry-run` — no changes detected.
- Chromium Playwright — 11 routes per theme checked at 320 CSS px with default
  and 200% text size. Tab and Enter focused the skip target on signup. Invalid
  signup moved focus to the error summary. Sampled text color pairs met 4.5:1
  contrast in both themes. [W3C reflow guidance](https://www.w3.org/WAI/WCAG22/Understanding/reflow)
  and [W3C text resize guidance](https://www.w3.org/WAI/WCAG22/Understanding/resize-text).
- `docker compose up --build -d` — stack started and served the Refund Policy.
- `docker compose exec -T app python -m pytest -q` — 29 passed.

The policy drafts still need legal review before public hosting. Native zoom,
screen-reader coverage, and a full accessibility conformance review remain open.

## M6 · Milestone 7 — Security review and v0.1.0

Date 2026-12-31

- Updated the nginx image and pytest pin, tightened proxy request handling,
  bounded account passwords, and excluded Git replacement refs.
- Finished the README, third-party inventory, backup and restore guide,
  security policy, contribution guide and release checklist.
- Verified a clean checkout and rehearsed backup and restore into a new volume.

Verification

- `python -m pytest -q` in the clean Compose app — 32 passed, 18 subtests passed.
- `python manage.py check` — no issues. Migration check — no changes detected.
- `pip-audit -r requirements.txt` — no known vulnerabilities reported.
- Clean Compose smoke test — sign-up, private repo creation, token, push, clone,
  fetch, private 404 parity, commit browsing and policy page verified.
- Backup rehearsal — restored login, Git data and privacy behavior on an empty volume.
- Non-debug `manage.py check --deploy` — two HSTS warnings for the operator’s
  subdomain and preload choices. The loopback release does not certify a public
  deployment. Legal and accessibility checks for public hosting are listed in
  `docs/CHECKLIST.md`.

## Post-release interface update

Redesigned the public home and authentication pages with original pixel art,
a new wordmark and light and dark palettes. Signed-in visitors open their
repository dashboard from the home route. Updated repository navigation,
lists, account controls and mobile spacing.

Verified 2026-12-31 in Docker. 33 tests and 18 subtests passed. Django checks
found no issues. Playwright checked home, sign-in and registration at four
widths from 320 to 1280 pixels. The original demo repository and issue remain.
