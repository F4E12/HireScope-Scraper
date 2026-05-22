#!/bin/sh
set -eu

CRON_SCHEDULE="${SCRAPER_CRON_SCHEDULE:-0 0 * * *}"
TZ="${TZ:-Asia/Jakarta}"

printf "CRON_TZ=%s\nTZ=%s\n%s /usr/local/bin/python /app/main.py >> /var/log/cron.log 2>&1\n" "$TZ" "$TZ" "$CRON_SCHEDULE" > /etc/cron.d/scraper-cron
chmod 0644 /etc/cron.d/scraper-cron
crontab /etc/cron.d/scraper-cron
touch /var/log/cron.log

python /app/control_server.py &

exec cron -f
