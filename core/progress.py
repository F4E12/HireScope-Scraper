import threading


class ProgressTracker:
    """
    Menggabungkan progres dari beberapa shard yang berjalan bersamaan menjadi
    satu status untuk dashboard (format yang sama dengan run berurutan).
    """

    def __init__(self, total_sources, on_progress=None):
        self._lock = threading.Lock()
        self._on_progress = on_progress
        self._total = total_sources
        self._running = []
        self._done = {}

    def start(self, label):
        with self._lock:
            if label not in self._running and label not in self._done:
                self._running.append(label)
            update = self._snapshot()
        self._emit(update)

    def finish(self, label, jobs):
        with self._lock:
            if label in self._running:
                self._running.remove(label)
            self._done[label] = jobs
            update = self._snapshot()
        self._emit(update)

    def forget(self, labels):
        """Dipakai saat shard gagal dan situsnya akan di-scrape ulang secara lokal."""
        with self._lock:
            for label in labels:
                self._done.pop(label, None)
                if label in self._running:
                    self._running.remove(label)
            update = self._snapshot()
        self._emit(update)

    def snapshot(self):
        with self._lock:
            return self._snapshot()

    def _snapshot(self):
        return {
            "phase": "scraping",
            "current_source": ", ".join(self._running) or None,
            "completed_sources": len(self._done),
            "total_sources": self._total,
            "jobs_collected": sum(self._done.values()),
        }

    def _emit(self, update):
        if self._on_progress:
            self._on_progress(update)
