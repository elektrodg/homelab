#!/bin/sh
# Bewijst dat een backup bruikbaar is: integriteitscheck, restore, dump terugzetten in een testdatabase.
# Gebruik: docker compose exec backup /restore-test.sh [repo]
set -eu
REPO="${1:-$RESTIC_REPO_LOCAL}"
export PGPASSWORD="$DB_PASSWORD"
rm -rf /tmp/restore && mkdir -p /tmp/restore
restic -r "$REPO" check
restic -r "$REPO" restore latest --target /tmp/restore
echo "bestanden hersteld:"; ls /tmp/restore/data
dropdb -h "$DB_HOST" -U "$DB_USER" --if-exists restore_test
createdb -h "$DB_HOST" -U "$DB_USER" restore_test
gunzip -c "/tmp/restore/dump/$DB_NAME.sql.gz" | psql -q -h "$DB_HOST" -U "$DB_USER" -d restore_test
echo "rijen in deadlines na restore:"
psql -h "$DB_HOST" -U "$DB_USER" -d restore_test -tAc "SELECT count(*) FROM deadlines"
dropdb -h "$DB_HOST" -U "$DB_USER" restore_test
rm -rf /tmp/restore
echo "RESTORE TEST GESLAAGD"
