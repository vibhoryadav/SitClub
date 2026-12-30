# Backup and restore

Back up the SQLite database and bare Git repositories together. The database
maps repository names to storage IDs. Stop application writes before copying
either component. Back up deployment settings and secrets separately.

Limit backup access and store copies on encrypted storage outside the project.
Deleted accounts and repositories can remain in snapshots. Set a retention
period, document it in your Privacy Policy, and expire old copies. For example,
keep daily backups for 30 days and expire older local and off-site copies.

## Back up a Compose instance

Run from the project checkout.

```sh
umask 077
backup_archive="$PWD/sitclub-backup-$(date +%Y%m%d-%H%M%S).tar.gz"
docker compose stop proxy app
docker compose run --rm --no-deps -T app tar -C /data -czf - . > "$backup_archive"
tar -tzf "$backup_archive" > /dev/null
docker compose up -d
```

Move the validated archive to protected storage and rehearse recovery.

## Restore into a separate Compose project

Use an unused project name and a trusted archive. Start from the SitClub version
used to create the backup. The command refuses to extract into a populated volume.

```sh
backup_archive=/absolute/path/to/sitclub-backup.tar.gz
restore_project=sitclub-restore
docker compose -p "$restore_project" run --rm --no-deps -T app \
  sh -ec 'test -z "$(ls -A /data)" && tar -C /data -xzf -' < "$backup_archive"
docker compose -p "$restore_project" run --rm --no-deps -T app python manage.py migrate --check
```

Stop any other instance using loopback port 8080, or change the restore
checkout’s loopback port, then run:

```sh
docker compose -p "$restore_project" up -d
```

Sign in, browse a known commit, clone a repository, and verify that a private
repository stays inaccessible without credentials. Reapply access revocations
and account deletions made after the snapshot before restoring public service.
Stop the rehearsal with `docker compose -p "$restore_project" down`. The data
volume remains until explicitly removed.

## Local installation

Stop Django and any other writer. Copy `sitclub.sqlite3` and `git-data/`
together, or use the configured paths in `SITCLUB_DATABASE_PATH` and
`SITCLUB_GIT_ROOT`. Include any SQLite sidecar files remaining after shutdown.
Restore both into an isolated test directory before pointing Django at that data.
