import copy
import json
import os
import re
import time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

DAY = 24 * 60 * 60

# Query parameters that only track the visit. Glints, for one, adds a new
# traceInfo to every link on every page load, which would make the same job
# look new each day to both the cache and the dashboard's duplicate check.
TRACKING_PARAMS = {"traceinfo", "gclid", "fbclid", "trackingid", "tracking_id", "ref", "referrer", "refid"}


def clean_url(url):
    """Link without tracking parameters or fragment; anything that is not a URL is returned as is."""
    if not isinstance(url, str) or not url.startswith(("http://", "https://")):
        return url
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not (k.lower().startswith("utm_") or k.lower() in TRACKING_PARAMS)]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ""))


class JobCache:
    """
    Menyimpan detail lowongan yang sudah pernah di-scrape, per situs.

    Sebagian besar lowongan masih tayang keesokan harinya, jadi halaman
    detailnya tidak perlu dibuka lagi: detail lama dipakai ulang dengan
    scraped_at yang baru. Detail dianggap basi setelah `max_age_days` dan
    di-scrape ulang; entri yang tidak muncul lagi selama `forget_after_days`
    dibuang saat disimpan.

    Kunci biasanya URL lowongan. Situs yang baru memperlihatkan URL setelah
    kartu diklik memakai teks kartu sebagai kunci.
    """

    def __init__(self, path, max_age_days=7, forget_after_days=30, clock=time.time):
        self.path = path
        self.max_age = max_age_days * DAY
        self.forget_after = forget_after_days * DAY
        self.clock = clock
        self.hits = 0
        self.misses = 0
        self.entries = self._load()

    def _load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (FileNotFoundError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def _fresh(self, key):
        entry = self.entries.get(clean_url(key))
        if not entry or self.clock() - entry.get("fetched_at", 0) > self.max_age:
            return None
        entry["seen_at"] = self.clock()
        return entry

    def get(self, key):
        """Detail lowongan dari cache dengan scraped_at sekarang, atau None bila harus di-scrape."""
        entry = self._fresh(key) if key else None
        if not entry or "job" not in entry:
            self.misses += 1
            return None
        self.hits += 1
        job = copy.deepcopy(entry["job"])
        job["scraped_at"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.clock()))
        return job

    def is_skipped(self, key):
        """True bila lowongan ini sebelumnya dilewati (mis. lokasi di luar negeri)."""
        entry = self._fresh(key) if key else None
        if entry and entry.get("skip"):
            self.hits += 1
            return True
        return False

    def put(self, key, job):
        if key:
            now = self.clock()
            self.entries[clean_url(key)] = {"job": copy.deepcopy(job), "fetched_at": now, "seen_at": now}

    def skip(self, key):
        if key:
            now = self.clock()
            self.entries[clean_url(key)] = {"skip": True, "fetched_at": now, "seen_at": now}

    def save(self):
        cutoff = self.clock() - self.forget_after
        self.entries = {k: v for k, v in self.entries.items() if v.get("seen_at", 0) >= cutoff}
        directory = os.path.dirname(self.path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        tmp_path = f"{self.path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(self.entries, f, ensure_ascii=False)
        os.replace(tmp_path, self.path)


class NoCache:
    """Pengganti JobCache saat cache tidak dipakai: semua lowongan di-scrape."""
    hits = 0
    misses = 0

    def get(self, key):
        return None

    def is_skipped(self, key):
        return False

    def put(self, key, job):
        pass

    def skip(self, key):
        pass

    def save(self):
        pass


NO_CACHE = NoCache()


def card_key(prefix, text):
    """Kunci cache dari teks kartu lowongan untuk situs yang URL-nya baru muncul setelah diklik."""
    normalized = re.sub(r"\s+", " ", text or "").strip().lower()
    return f"{prefix}:{normalized}" if normalized else None


def cache_path(directory, label):
    slug = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
    return os.path.join(directory, f"{slug}.json")
