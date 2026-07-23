FROM mcr.microsoft.com/playwright/python:v1.43.0-jammy

ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=Asia/Jakarta

RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime \
    && echo $TZ > /etc/timezone \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN playwright install chromium

COPY . .

RUN mkdir -p /app/data

# Scheduling is handled in-process by control_server.py (croniter), so all
# scheduled-run activity shows up in `docker logs` and /status.
CMD ["python", "-u", "/app/control_server.py"]
