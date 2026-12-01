#!/bin/sh
# Eenvoudige scheduler: voert elke dag om BACKUP_TIME /backup.sh uit.
T="${BACKUP_TIME:-03:00}"
echo "backup-scheduler gestart, dagelijks om $T"
last=""
while true; do
  if [ "$(date +%H:%M)" = "$T" ] && [ "$last" != "$(date +%F)" ]; then
    if /backup.sh; then last="$(date +%F)"; else echo "BACKUP MISLUKT"; sleep 60; fi
  fi
  sleep 30
done
