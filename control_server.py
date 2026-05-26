import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from main import run, upload_json_to_api

state_lock = threading.Lock()
state = {
    "running": False,
    "phase": "idle",
    "current_source": None,
    "completed_sources": 0,
    "total_sources": 0,
    "jobs_collected": 0,
    "started_at": None,
    "finished_at": None,
    "error": None,
    "upload_message": None,
    "trigger": None,
}


def update_state(**updates):
    with state_lock:
        state.update(updates)
    print(f"[control] state update: {updates}", flush=True)


def snapshot():
    with state_lock:
        return dict(state)


def run_job(trigger):
    print(f"[control] {trigger} scrape requested; starting background job", flush=True)
    update_state(
        running=True,
        phase="starting",
        current_source=None,
        completed_sources=0,
        total_sources=0,
        jobs_collected=0,
        started_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        finished_at=None,
        error=None,
        upload_message=None,
        trigger=trigger,
    )

    try:
        def on_progress(progress):
            print(f"[control] progress: {progress}", flush=True)
            update_state(**progress)

        count = run(on_progress=on_progress)
        print(f"[control] scraping finished with {count} jobs; uploading", flush=True)
        update_state(phase="uploading", jobs_collected=count)
        result = upload_json_to_api()
        print("[control] upload finished; scrape complete", flush=True)
        update_state(
            running=False,
            phase="complete",
            current_source=None,
            upload_message=result.get("message") if result else None,
            finished_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )
    except Exception as exc:
        print(f"[control] scrape failed: {exc}", flush=True)
        update_state(
            running=False,
            phase="error",
            error=str(exc),
            finished_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if urlparse(self.path).path != "/status":
            self.send_json(404, {"error": "Not found"})
            return

        self.send_json(200, snapshot())

    def do_POST(self):
        request_url = urlparse(self.path)
        if request_url.path != "/scrape":
            self.send_json(404, {"error": "Not found"})
            return

        trigger = parse_qs(request_url.query).get("trigger", ["manual"])[0]
        current = snapshot()
        if current["running"]:
            print(f"[control] {trigger} scrape request rejected; job already running", flush=True)
            self.send_json(409, {"error": "Scrape already running", "status": current})
            return

        print(f"[control] accepted {trigger} scrape request", flush=True)
        thread = threading.Thread(target=run_job, args=(trigger,), daemon=True)
        thread.start()
        self.send_json(202, {"success": True, "status": snapshot()})

    def log_message(self, format, *args):
        print(f"[control] {self.address_string()} - {format % args}")


if __name__ == "__main__":
    host = os.getenv("SCRAPER_CONTROL_HOST", "0.0.0.0")
    port = int(os.getenv("SCRAPER_CONTROL_PORT", "8080"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Scraper control server listening on {host}:{port}")
    server.serve_forever()
