import json
import os
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from croniter import croniter

from main import run, upload_json_to_api

DEFAULT_SCHEDULE = "0 0 * * *"
MAX_RUNTIME_MINUTES = int(os.getenv("SCRAPER_MAX_RUNTIME_MINUTES", "180"))
HISTORY_PATH = os.getenv("SCRAPER_HISTORY_PATH", "/app/data/run_history.json")
MAX_HISTORY = 30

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
    "schedule": None,
    "next_run_at": None,
}
history = []
run_counter = 0


def iso_utc(epoch=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))


def update_state(**updates):
    with state_lock:
        state.update(updates)
    print(f"[control] state update: {updates}", flush=True)


def snapshot():
    with state_lock:
        snap = {k: v for k, v in state.items() if not k.startswith("_")}
        snap["history"] = list(history)
        return snap


def load_history():
    """Restore past run history from the data volume so it survives restarts."""
    global history, run_counter
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return
    except Exception as exc:
        print(f"[control] could not load history: {exc}", flush=True)
        return

    if isinstance(data, list):
        with state_lock:
            history = data[:MAX_HISTORY]
            if history:
                run_counter = max(run_counter, max(e.get("id", 0) for e in history))
        print(f"[control] loaded {len(history)} history entries from {HISTORY_PATH}", flush=True)


def record_history(entry):
    """Prepend a finished run to history, cap it, and persist atomically."""
    with state_lock:
        history.insert(0, entry)
        del history[MAX_HISTORY:]
        to_persist = list(history)

    try:
        directory = os.path.dirname(HISTORY_PATH)
        if directory:
            os.makedirs(directory, exist_ok=True)
        tmp_path = f"{HISTORY_PATH}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(to_persist, f, indent=2)
        os.replace(tmp_path, HISTORY_PATH)
    except Exception as exc:
        print(f"[control] could not persist history: {exc}", flush=True)


def run_update(run_id, **updates):
    """State update that is ignored when it comes from a stalled, superseded run."""
    with state_lock:
        if state.get("_run_id") != run_id:
            print(f"[control] ignoring update from stalled run #{run_id}: {updates}", flush=True)
            return
        state.update(updates)
    print(f"[control] state update: {updates}", flush=True)


def get_schedule():
    """Read and sanitize the cron schedule; fall back to the default when invalid."""
    raw = os.getenv("SCRAPER_CRON_SCHEDULE", DEFAULT_SCHEDULE)
    schedule = raw.replace("\r", "").strip() or DEFAULT_SCHEDULE
    if not croniter.is_valid(schedule):
        print(
            f"[scheduler] INVALID cron schedule {schedule!r} from SCRAPER_CRON_SCHEDULE; "
            f"falling back to {DEFAULT_SCHEDULE!r}",
            flush=True,
        )
        return DEFAULT_SCHEDULE
    return schedule


def start_run(trigger):
    """Start a scrape in a background thread.

    Returns the new run id, or None when a scrape is already running and has
    not exceeded the stall limit yet.
    """
    global run_counter
    with state_lock:
        if state["running"]:
            elapsed = time.time() - (state.get("_started_epoch") or 0)
            if elapsed < MAX_RUNTIME_MINUTES * 60:
                return None
            print(
                f"[control] previous {state['trigger']} run exceeded "
                f"{MAX_RUNTIME_MINUTES} min; marking it stalled and starting a new run",
                flush=True,
            )
        run_counter += 1
        run_id = run_counter
        started_epoch = time.time()
        started_at = iso_utc(started_epoch)
        state.update(
            running=True,
            phase="starting",
            current_source=None,
            completed_sources=0,
            total_sources=0,
            jobs_collected=0,
            started_at=started_at,
            finished_at=None,
            error=None,
            upload_message=None,
            trigger=trigger,
            _run_id=run_id,
            _started_epoch=started_epoch,
        )

    print(f"[control] {trigger} scrape accepted; starting background job #{run_id}", flush=True)
    thread = threading.Thread(
        target=run_job, args=(run_id, trigger, started_at, started_epoch), daemon=True
    )
    thread.start()
    return run_id


def run_job(run_id, trigger, started_at, started_epoch):
    # Track the latest progress locally so the history entry stays accurate even
    # if this run gets superseded by the stall watchdog.
    progress_totals = {"total_sources": 0, "completed_sources": 0, "jobs_collected": 0}

    try:
        def on_progress(progress):
            print(f"[control] progress: {progress}", flush=True)
            for key in progress_totals:
                if key in progress:
                    progress_totals[key] = progress[key]
            run_update(run_id, **progress)

        count = run(on_progress=on_progress)
        progress_totals["jobs_collected"] = count
        print(f"[control] scraping finished with {count} jobs; uploading", flush=True)
        run_update(run_id, phase="uploading", jobs_collected=count)
        result = upload_json_to_api()
        upload_message = result.get("message") if result else None
        print("[control] upload finished; scrape complete", flush=True)
        finished_epoch = time.time()
        run_update(
            run_id,
            running=False,
            phase="complete",
            current_source=None,
            upload_message=upload_message,
            finished_at=iso_utc(finished_epoch),
        )
        record_history(build_history_entry(
            run_id, trigger, started_at, started_epoch, finished_epoch,
            "complete", progress_totals, upload_message=upload_message,
        ))
    except Exception as exc:
        print(f"[control] scrape failed: {exc}", flush=True)
        finished_epoch = time.time()
        run_update(
            run_id,
            running=False,
            phase="error",
            error=str(exc),
            finished_at=iso_utc(finished_epoch),
        )
        record_history(build_history_entry(
            run_id, trigger, started_at, started_epoch, finished_epoch,
            "error", progress_totals, error=str(exc),
        ))


def build_history_entry(run_id, trigger, started_at, started_epoch, finished_epoch,
                        status, totals, upload_message=None, error=None):
    return {
        "id": run_id,
        "trigger": trigger,
        "status": status,
        "started_at": started_at,
        "finished_at": iso_utc(finished_epoch),
        "duration_seconds": max(0, round(finished_epoch - started_epoch)),
        "jobs_collected": totals["jobs_collected"],
        "completed_sources": totals["completed_sources"],
        "total_sources": totals["total_sources"],
        "upload_message": upload_message,
        "error": error,
    }


def scheduler_loop():
    """Replacement for the old cron job: fires scheduled scrapes in-process."""
    schedule = get_schedule()
    update_state(schedule=schedule)
    print(f"[scheduler] scheduled scraper configured: {schedule} (TZ={os.getenv('TZ', 'system')})", flush=True)

    while True:
        next_dt = croniter(schedule, datetime.now()).get_next(datetime)
        next_epoch = next_dt.timestamp()
        update_state(next_run_at=iso_utc(next_epoch))
        print(f"[scheduler] next scheduled scrape at {next_dt} local time", flush=True)

        while True:
            remaining = next_epoch - time.time()
            if remaining <= 0:
                break
            time.sleep(min(remaining, 30))

        if start_run("scheduled") is None:
            print("[scheduler] skipped scheduled scrape: a scrape is already running", flush=True)
        # Step past the fire time so the same slot is not scheduled twice.
        time.sleep(1)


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
        if start_run(trigger) is None:
            current = snapshot()
            print(f"[control] {trigger} scrape request rejected; job already running", flush=True)
            self.send_json(409, {"error": "Scrape already running", "status": current})
            return

        self.send_json(202, {"success": True, "status": snapshot()})

    def log_message(self, format, *args):
        print(f"[control] {self.address_string()} - {format % args}")


if __name__ == "__main__":
    load_history()
    threading.Thread(target=scheduler_loop, daemon=True).start()

    host = os.getenv("SCRAPER_CONTROL_HOST", "0.0.0.0")
    port = int(os.getenv("SCRAPER_CONTROL_PORT", "8080"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Scraper control server listening on {host}:{port}")
    server.serve_forever()
