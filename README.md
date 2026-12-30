# SitClub

SitClub v0.1.0 is a self-hosted Git hosting app for clubs, students, and small teams.
The local preview supports accounts, public and private repositories, and Git over HTTP.

## Run with Docker

Check out tag v0.1.0 and install Docker with Compose, then run

```sh
docker compose up --build
```

Open http://localhost:8080. Stop with `docker compose down`. The database and repositories persist
in the named volume. See the [backup and restore guide](docs/BACKUP.md). This development configuration uses Django's development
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

## Use Git over HTTP

Sign in, create a repository, then copy its clone URL. Public repositories can
be cloned and fetched anonymously. Pushes require an access token from the owner or a write collaborator.
Create or revoke tokens under **Account → Git access tokens**.

Private and missing repositories both return HTTP 404 without valid access.
Git therefore needs credentials on its first request to a private repository.
Run the following in Bash or Zsh, replacing the username and URL. The prompt
keeps the token out of shell history, and Git reads the header from an environment
variable. Use the same environment option for fetch and push.

```sh
printf 'Git access token: '
IFS= read -rs SITCLUB_TOKEN
printf '\n'
SITCLUB_AUTH="Authorization: Basic $(printf '%s' "your-username:$SITCLUB_TOKEN" | base64 | tr -d '\n')" \
  git --config-env=http.extraHeader=SITCLUB_AUTH clone http://localhost:8080/git/your-username/project.git
unset SITCLUB_TOKEN
```

Git objects are stored in `git-data/` locally and under `/data/git` in the Compose
volume. Account deletion removes owned repositories and tokens from live storage.
Copies in operator backups remain until the operator expires those backups.

The local preview limits Git request bodies to 8 MiB and Git backend requests
to 20 seconds. The default 64 MiB per-repository admission check counts existing files and
incoming push bytes. It is not a filesystem quota. The Compose proxy rate-limits
Git and account authentication endpoints by connecting IP.

## Browse a repository

Open a repository to browse its files and choose a branch. Select **Commits**
for history and diffs. Merge commits are compared with their first parent.
Text previews and raw responses are capped at 256 KiB, and diffs at 512 KiB.
Symbolic links and submodules appear in listings without being followed.

README previews support headings, unordered lists, paragraphs, and fenced and
inline code. HTML and Markdown links or images remain text so repository content
cannot trigger scripts or remote asset requests.

## Collaborate on a repository

Owners can add, change, or remove collaborators from repository settings.
Read collaborators can browse, clone, and fetch. Write collaborators can also
push. Shared repositories appear on collaborators' account pages.

Signed-in users with read access can open issues and add comments, including
on closed issues. Issue authors, write collaborators, and repository owners can
close or reopen issues. When an account is deleted, issues and comments it
authored in other repositories remain and display “Deleted account” as the author.

## Configure the instance

Create an operator account with `python manage.py createsuperuser` in the local
environment, or `docker compose exec app python manage.py createsuperuser`.
Sign in and open **Site settings** to enter the operator’s legal name, contact
email, and address, control registration, and change the per-repository push
admission limit. Existing users can still sign in when registration is closed.

The footer links to four editable policy pages. Replace or review the supplied
drafts before hosting publicly. The setup notice remains visible until the
operator’s details are complete. Policy text is published as plain text with
paragraph breaks.

## Verify

```sh
python -m pytest
SITCLUB_DEBUG=1 python manage.py check
```

## Release and support

This release was verified on SQLite with the loopback Compose stack. Public
hosting requires an operator-configured production WSGI server and HTTPS reverse
proxy. Review [SECURITY.md](SECURITY.md) and the
[release checklist](docs/CHECKLIST.md) before exposing an instance. See
[CONTRIBUTING.md](CONTRIBUTING.md) for development and verification.

## Licence

SitClub is MIT licensed. Bundled fonts have separate licences in
`core/static/core/fonts/`. See [THIRD_PARTY.md](THIRD_PARTY.md).
