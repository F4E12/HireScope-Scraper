"""
Container worker: menerima satu shard (daftar situs) dari control server,
men-scrape-nya dengan browser sendiri, dan mengembalikan hasilnya lewat HTTP.

    POST /shard  {"sources": ["Kalibrr", ...]}  -> 202 {"shard_id": ...}
    GET  /shard                                  -> status, progres, dan hasil saat selesai
    GET  /health                                 -> 200
"""
import json
import os
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def log(message):
    """Logging must never break a shard: a failed print would leave it 'running' forever."""
    try:
        print(message, flush=True)
    except Exception:
        print(message.encode("ascii", "backslashreplace").decode("ascii"), flush=True)


class ShardWorker:
    def __init__(self, scrape, known_sources):
        self._scrape = scrape
        self._known = set(known_sources)
        self._lock = threading.Lock()
        self._state = {"status": "idle", "shard_id": None}

    def start(self, sources):
        """Returns (http_status, body)."""
        if not isinstance(sources, list) or not sources:
            return 400, {"error": "sources must be a non-empty list"}
        unknown = [s for s in sources if s not in self._known]
        if unknown:
            return 400, {"error": f"unknown sources: {unknown}"}

        with self._lock:
            if self._state["status"] == "running":
                return 409, {"error": "shard already running", "shard_id": self._state["shard_id"]}
            shard_id = uuid.uuid4().hex
            self._state = {
                "status": "running",
                "shard_id": shard_id,
                "sources": sources,
                "current_source": None,
                "completed": [],
                "started_at": time.time(),
                "batches": None,
                "durations": None,
                "error": None,
            }

        log(f"[worker] shard {shard_id[:8]} started: {sources}")
        threading.Thread(target=self._run, args=(shard_id, sources), daemon=True).start()
        return 202, {"shard_id": shard_id}

    def _run(self, shard_id, sources):
        def on_event(event):
            with self._lock:
                if self._state["shard_id"] != shard_id:
                    return
                if event["event"] == "start":
                    self._state["current_source"] = event["source"]
                elif event["event"] == "done":
                    self._state["current_source"] = None
                    self._state["completed"].append({"source": event["source"], "jobs": event["jobs"]})

        try:
            batches, durations = self._scrape(sources, on_event)
            update = {"status": "complete", "batches": batches, "durations": durations}
            message = f"[worker] shard {shard_id[:8]} complete: {sum(len(b) for b in batches)} jobs"
        except Exception as exc:
            update = {"status": "error", "error": str(exc)}
            message = f"[worker] shard {shard_id[:8]} failed: {exc}"

        # Record the outcome before logging, so the coordinator always sees it.
        with self._lock:
            if self._state["shard_id"] == shard_id:
                self._state.update(update, current_source=None)
        log(message)

    def status(self):
        with self._lock:
            return dict(self._state, completed=list(self._state.get("completed", [])))


def create_server(worker, host="0.0.0.0", port=8081):
    class Handler(BaseHTTPRequestHandler):
        def send_json(self, status, payload):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/health":
                self.send_json(200, {"ok": True})
            elif self.path == "/shard":
                self.send_json(200, worker.status())
            else:
                self.send_json(404, {"error": "Not found"})

        def do_POST(self):
            if self.path != "/shard":
                self.send_json(404, {"error": "Not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
                payload = json.loads(self.rfile.read(length) or b"{}")
            except ValueError:
                self.send_json(400, {"error": "invalid JSON"})
                return
            self.send_json(*worker.start(payload.get("sources")))

        def log_message(self, format, *args):
            # Status is polled every few seconds; keep the log for real events.
            if not (self.command == "GET" and self.path == "/shard"):
                log(f"[worker] {self.address_string()} - {format % args}")

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    from main import SOURCES, scrape_sources

    host = os.getenv("SCRAPER_WORKER_HOST", "0.0.0.0")
    port = int(os.getenv("SCRAPER_WORKER_PORT", "8081"))
    server = create_server(ShardWorker(scrape_sources, SOURCES.keys()), host, port)
    log(f"Scraper worker listening on {host}:{port}")
    server.serve_forever()
