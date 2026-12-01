#!/bin/sh
# 1) database dumpen  2) volumes + dump versleuteld (restic) naar lokaal en extern repo
set -eu
export PGPASSWORD="$DB_PASSWORD"
mkdir -p /dump
pg_dump -h "$DB_HOST" -U "$DB_USER" "$DB_NAME" | gzip > "/dump/$DB_NAME.sql.gz"
echo "dump klaar: $(du -h "/dump/$DB_NAME.sql.gz" | cut -f1)"

for REPO in "$RESTIC_REPO_LOCAL" "${RESTIC_REPO_REMOTE:-}"; do
  [ -n "$REPO" ] || continue
  echo "== $REPO =="
  restic -r "$REPO" cat config >/dev/null 2>&1 || restic -r "$REPO" init
  restic -r "$REPO" backup /dump /data --tag nightly
  restic -r "$REPO" forget --keep-daily 7 --keep-weekly 4 --keep-monthly 6 --prune
done
echo "backup klaar $(date)"
