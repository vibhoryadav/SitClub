# Contributing to SitClub

Follow [README.md](README.md) for setup. Use [SECURITY.md](SECURITY.md) for
private reporting. Work with a separate development database and disposable
test repositories.

- Keep changes focused and follow the existing Django templates, forms and CSS.
- Keep access checks in the shared permission module. Preserve private
  repository 404 behavior and test both allowed and denied access.
- Check changed pages by keyboard and at narrow widths in both themes.
- Run the checks below and include the actual results in your pull request.
- Keep local databases, backups, credentials, tokens and environment files out
  of version control.

```sh
python -m pytest -q
SITCLUB_DEBUG=1 python manage.py check
SITCLUB_DEBUG=1 python manage.py makemigrations --check --dry-run
git diff --check
```
