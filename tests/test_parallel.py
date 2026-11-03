import threading
import time
import unittest

import requests

from core.parallel import run_parallel
from worker_server import ShardWorker, create_server

LABELS = ["A", "B", "C", "D"]
SITE_SECONDS = 0.3


def fake_scrape(log=None, fail_on=None, delay=SITE_SECONDS):
    """Stands in for main.scrape_sources: one job per site, a fixed delay each."""
    def scrape(labels, on_event=None):
        batches, durations = [], {}
        for label in labels:
            if log is not None:
                log.append(label)
            if on_event:
                on_event({"event": "start", "source": label})
            time.sleep(delay)
            if label == fail_on:
                raise RuntimeError(f"browser crashed on {label}")
            batches.append([{"title": f"{label} job", "source": label}])
            durations[label] = 60
            if on_event:
                on_event({"event": "done", "source": label, "jobs": 1})
        return batches, durations
    return scrape


class WorkerFixture:
    def __init__(self, scrape):
        self.worker = ShardWorker(scrape, LABELS)
        self.server = create_server(self.worker, "127.0.0.1", 0)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class RunParallelTest(unittest.TestCase):
    def run_parallel(self, worker_urls, local_log, progress=None):
        return run_parallel(
            LABELS, worker_urls, fake_scrape(local_log), {},
            on_progress=progress.append if progress is not None else None,
            poll_seconds=0.05, timeout_seconds=30,
        )

    def test_splits_sites_and_runs_them_at_the_same_time(self):
        remote_log, local_log, progress = [], [], []
        worker = WorkerFixture(fake_scrape(remote_log))
        try:
            started = time.time()
            batches, durations = self.run_parallel([worker.url], local_log, progress)
            elapsed = time.time() - started
        finally:
            worker.close()

        self.assertEqual(sorted(b[0]["source"] for b in batches), LABELS)
        self.assertEqual(sorted(durations), LABELS)
        self.assertEqual(len(local_log), 2)
        self.assertEqual(len(remote_log), 2)
        self.assertFalse(set(local_log) & set(remote_log))
        # Four sites at 0.3 s each take 1.2 s in a row; two shards take about half.
        self.assertLess(elapsed, 4 * SITE_SECONDS * 0.8)
        self.assertEqual(progress[-1]["completed_sources"], 4)
        self.assertEqual(progress[-1]["total_sources"], 4)
        self.assertEqual(progress[-1]["jobs_collected"], 4)

    def test_without_workers_everything_runs_locally(self):
        local_log = []

        batches, _ = self.run_parallel([], local_log)

        self.assertEqual(local_log, LABELS)
        self.assertEqual(len(batches), 4)

    def test_unreachable_worker_falls_back_to_local(self):
        local_log, progress = [], []

        batches, _ = self.run_parallel(["http://127.0.0.1:9"], local_log, progress)

        self.assertEqual(sorted(local_log), LABELS)
        self.assertEqual(len(batches), 4)
        self.assertEqual(progress[-1]["completed_sources"], 4)

    def test_worker_that_crashes_mid_shard_is_redone_locally(self):
        local_log, progress = [], []
        worker = WorkerFixture(fake_scrape(fail_on="D"))
        try:
            batches, _ = self.run_parallel([worker.url], local_log, progress)
        finally:
            worker.close()

        self.assertEqual(sorted(b[0]["source"] for b in batches), LABELS)
        # The remote shard's completed site is forgotten and counted again once.
        self.assertEqual(progress[-1]["completed_sources"], 4)
        self.assertEqual(progress[-1]["jobs_collected"], 4)

    def test_busy_worker_is_not_waited_on(self):
        local_log = []
        worker = WorkerFixture(fake_scrape(delay=5))
        try:
            requests.post(f"{worker.url}/shard", json={"sources": ["A"]}, timeout=5)
            started = time.time()
            batches, _ = self.run_parallel([worker.url], local_log)
            elapsed = time.time() - started
        finally:
            worker.close()

        self.assertEqual(sorted(local_log), LABELS)
        self.assertEqual(len(batches), 4)
        self.assertLess(elapsed, 3)


class WorkerServerTest(unittest.TestCase):
    def setUp(self):
        self.fixture = WorkerFixture(fake_scrape(delay=0.05))

    def tearDown(self):
        self.fixture.close()

    def test_rejects_unknown_or_missing_sources(self):
        self.assertEqual(requests.post(f"{self.fixture.url}/shard", json={"sources": ["Z"]}).status_code, 400)
        self.assertEqual(requests.post(f"{self.fixture.url}/shard", json={}).status_code, 400)

    def test_reports_results_when_complete(self):
        shard_id = requests.post(f"{self.fixture.url}/shard", json={"sources": ["A", "B"]}).json()["shard_id"]
        for _ in range(100):
            status = requests.get(f"{self.fixture.url}/shard").json()
            if status["status"] == "complete":
                break
            time.sleep(0.02)

        self.assertEqual(status["shard_id"], shard_id)
        self.assertEqual([item["source"] for item in status["completed"]], ["A", "B"])
        self.assertEqual(len(status["batches"]), 2)
        self.assertEqual(requests.get(f"{self.fixture.url}/health").status_code, 200)


if __name__ == "__main__":
    unittest.main()
