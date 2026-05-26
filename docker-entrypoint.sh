#!/bin/sh
set -eu

CRON_SCHEDULE="${SCRAPER_CRON_SCHEDULE:-0 0 * * *}"
TZ="${TZ:-Asia/Jakarta}"

printf "CRON_TZ=%s\nTZ=%s\n%s /usr/local/bin/python /app/trigger_scrape.py > /proc/1/fd/1 2>/proc/1/fd/2\n" "$TZ" "$TZ" "$CRON_SCHEDULE" > /etc/cron.d/scraper-cron
chmod 0644 /etc/cron.d/scraper-cron
crontab /etc/cron.d/scraper-cron

echo "[cron] scheduled scraper configured: $CRON_SCHEDULE ($TZ)"
python -u /app/control_server.py &

exec cron -f
