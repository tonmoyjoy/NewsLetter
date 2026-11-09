#!/usr/bin/env bash
# Nightly Postgres backup, keeps 14 days. Install on the VPS with:
#   crontab -e   →   15 3 * * * /opt/signalstack/deploy/backup.sh >> /var/log/signalstack-backup.log 2>&1
# Restore:
#   gunzip -c backups/signalstack-YYYYmmdd-HHMM.sql.gz | docker compose exec -T db psql -U signalstack signalstack
# Copy the backups folder off the server too (e.g. rclone to Google Drive / Backblaze B2).
set -euo pipefail

cd "$(dirname "$0")/.."
mkdir -p backups
stamp=$(date +%Y%m%d-%H%M)
docker compose exec -T db pg_dump -U signalstack --no-owner signalstack | gzip > "backups/signalstack-$stamp.sql.gz"
find backups -name 'signalstack-*.sql.gz' -mtime +14 -delete
echo "$(date -Is) backup ok: backups/signalstack-$stamp.sql.gz"
