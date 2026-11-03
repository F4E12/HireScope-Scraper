import threading
import time

import requests

from core.progress import ProgressTracker
from core.sharding import split_sources

# Status checks that may fail in a row (worker busy, brief network blip)
# before the shard is treated as lost and scraped locally instead.
MAX_POLL_FAILURES = 6


def run_remote_shard(url, labels, tracker, poll_seconds=10, timeout_seconds=3 * 60 * 60):
    """
    Menjalankan satu shard di container worker dan menunggu hasilnya.

    Returns:
        tuple[list[list[dict]], dict[str, float]]: Hasil per situs dan lama scraping per situs.

    Raises:
        RuntimeError / TimeoutError bila worker menolak, gagal, restart, atau terlalu lama.
    """
    response = requests.post(f"{url}/shard", json={"sources": labels}, timeout=30)
    if response.status_code != 202:
        raise RuntimeError(f"worker {url} rejected shard ({response.status_code}): {response.text[:200]}")
    shard_id = response.json()["shard_id"]

    deadline = time.time() + timeout_seconds
    finished = set()
    failures = 0

    while True:
        time.sleep(poll_seconds)
        if time.time() > deadline:
            raise TimeoutError(f"worker {url} did not finish within {timeout_seconds // 60} min")

        try:
            status = requests.get(f"{url}/shard", timeout=30).json()
            failures = 0
        except (requests.RequestException, ValueError) as exc:
            failures += 1
            if failures >= MAX_POLL_FAILURES:
                raise RuntimeError(f"worker {url} unreachable: {exc}") from exc
            continue

        if status.get("shard_id") != shard_id:
            raise RuntimeError(f"worker {url} lost the shard (restarted?)")

        for item in status.get("completed", []):
            if item["source"] not in finished:
                finished.add(item["source"])
                tracker.finish(item["source"], item["jobs"])
        current = status.get("current_source")
        if current and current not in finished:
            tracker.start(current)

        if status.get("status") == "complete":
            return status.get("batches") or [], status.get("durations") or {}
        if status.get("status") == "error":
            raise RuntimeError(f"worker {url} failed: {status.get('error')}")


def run_parallel(labels, worker_urls, scrape_local, durations, on_progress=None,
                 poll_seconds=10, timeout_seconds=3 * 60 * 60):
    """
    Membagi situs ke container ini dan ke setiap worker, lalu menjalankannya bersamaan.

    Shard pertama di-scrape di container ini; shard lainnya dikirim ke worker.
    Bila worker gagal, situsnya di-scrape ulang di container ini sehingga data
    tetap lengkap, hanya lebih lambat.

    Args:
        scrape_local (callable): fungsi(labels, on_event) -> (batches, durations).
        durations (dict[str, float]): Lama scraping per situs dari run sebelumnya.

    Returns:
        tuple[list[list[dict]], dict[str, float]]
    """
    shards = split_sources(labels, durations, len(worker_urls) + 1)
    tracker = ProgressTracker(len(labels), on_progress)

    def on_event(event):
        if event["event"] == "start":
            tracker.start(event["source"])
        elif event["event"] == "done":
            tracker.finish(event["source"], event["jobs"])

    plan = [("local", shards[0])] + list(zip(worker_urls, shards[1:]))
    for where, shard in plan:
        estimate = sum(durations.get(label, 0) for label in shard)
        print(f"[parallel] {where}: {shard} (~{round(estimate / 60)} min last run)", flush=True)

    outcomes = {}
    threads = []
    for url, shard in zip(worker_urls, shards[1:]):
        if not shard:
            continue

        def target(url=url, shard=shard):
            try:
                outcomes[url] = run_remote_shard(url, shard, tracker, poll_seconds, timeout_seconds)
            except Exception as exc:
                print(f"[parallel] {exc}; scraping {shard} locally instead", flush=True)
                outcomes[url] = exc

        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        threads.append((url, shard, thread))

    batches, all_durations = scrape_local(shards[0], on_event)
    all_durations = dict(all_durations)

    for url, shard, thread in threads:
        thread.join()
        outcome = outcomes[url]
        if isinstance(outcome, Exception):
            tracker.forget(shard)
            outcome = scrape_local(shard, on_event)
        shard_batches, shard_durations = outcome
        batches = batches + list(shard_batches)
        all_durations.update(shard_durations)

    return batches, all_durations
