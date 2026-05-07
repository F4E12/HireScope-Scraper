# Menggunakan image resmi Playwright (sudah include Python & Browser dependencies)
FROM mcr.microsoft.com/playwright/python:v1.43.0-jammy

# Install cron (karena di image playwright belum ada)
RUN apt-get update && apt-get install -y cron && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements dan install library python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install browser Chromium saja (untuk menghemat space container)
# Jika butuh semua browser, cukup jalankan: playwright install
RUN playwright install chromium

# Copy semua source code
COPY . .

RUN mkdir -p /app/data

# Setup Cron (seperti sebelumnya)
RUN echo "0 0 * * * /usr/local/bin/python /app/main.py >> /var/log/cron.log 2>&1" > /etc/cron.d/scrapper-cron
RUN chmod 0644 /etc/cron.d/scrapper-cron
RUN crontab /etc/cron.d/scrapper-cron
RUN touch /var/log/cron.log

# Jalankan cron
CMD ["cron", "-f"]