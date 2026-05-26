import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main():
    request = Request(
        "http://127.0.0.1:8080/scrape?trigger=scheduled",
        method="POST",
    )

    try:
        with urlopen(request, timeout=10) as response:
            body = response.read().decode("utf-8")
            print(f"[cron] scheduled scrape accepted: {body}", flush=True)
    except HTTPError as error:
        body = error.read().decode("utf-8")
        print(f"[cron] scheduled scrape rejected ({error.code}): {body}", flush=True)
        sys.exit(1)
    except URLError as error:
        print(f"[cron] unable to reach scraper control server: {error}", flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
