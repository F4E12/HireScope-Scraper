import json

from core.balance import balance_sources
from core.browser import start_browser
from core.job_cache import NO_CACHE, JobCache, cache_path, clean_url
from core.parallel import run_parallel
from core.sharding import load_durations, save_durations
from scraper.company.bca import scrape_bca
from scraper.company.blibli import scrape_blibli
from scraper.company.kalbe import scrape_kalbe
from scraper.dealls import scrape_dealls
from scraper.glints import scrape_glints
from scraper.gulftalent import scrape_gulftalent
from scraper.jobleads import scrape_jobleads
from scraper.loker import scrape_loker
from scraper.remotejobs import scrape_remotejobs
from scraper.techinasia import scrape_techinasia
from scraper.kalibrr import scrape_kalibrr
from scraper.karir import scrape_karir
import time
import os
import requests

MAX_JOBS = int(os.getenv("SCRAPER_MAX_JOBS", "1000000"))
MAX_RUNTIME_MINUTES = int(os.getenv("SCRAPER_MAX_RUNTIME_MINUTES", "180"))
DURATIONS_PATH = os.getenv("SCRAPER_DURATIONS_PATH", "data/source_durations.json")

# Detail lowongan yang sudah pernah di-scrape dipakai ulang selama CACHE_DAYS
# hari. Satu file per situs, jadi container mana pun yang men-scrape situs itu
# bisa memakainya lewat volume bersama. SCRAPER_JOB_CACHE=0 mematikannya.
CACHE_ENABLED = os.getenv("SCRAPER_JOB_CACHE", "1") != "0"
CACHE_DIR = os.getenv("SCRAPER_CACHE_DIR", "data/cache")
CACHE_DAYS = int(os.getenv("SCRAPER_CACHE_DAYS", "7"))

# Worker container lain yang ikut men-scrape, dipisah koma. Kosong = semua situs
# di-scrape di container ini secara berurutan, seperti sebelumnya.
WORKER_URLS = [
    url.strip().rstrip("/")
    for url in os.getenv("SCRAPER_WORKER_URLS", "").split(",")
    if url.strip()
]

# Nama situs -> (fungsi scraper, argumen setelah page).
SOURCES = {
    "Glints": (scrape_glints, ("Software Engineer",)),
    "Tech in Asia": (scrape_techinasia, ()),
    "Kalibrr": (scrape_kalibrr, ()),
    "Karir": (scrape_karir, ()),
    "Loker.id": (scrape_loker, ()),
    "Dealls": (scrape_dealls, ()),
    "JobLeads": (scrape_jobleads, ()),
    "BCA": (scrape_bca, ()),
    "BLIBLI": (scrape_blibli, ()),
    "Kalbe": (scrape_kalbe, ()),
    "RemoteJobs": (scrape_remotejobs, ()),
    "GulfTalent": (scrape_gulftalent, ()),
}

def run_scraper(label, scrape_func, *args, **kwargs):
    print(f"--- Scraping {label} ---")
    return scrape_func(*args, max_jobs=MAX_JOBS, **kwargs)

def scrape_sources(labels, on_event=None):
    """
    Men-scrape situs yang diberikan secara berurutan dengan satu browser.
    Dipakai oleh control server maupun container worker.

    Args:
        labels (list[str]): Nama situs dari SOURCES.
        on_event (callable): Menerima {"event": "start"|"done", "source", "jobs"}.

    Returns:
        tuple[list[list[dict]], dict[str, int]]: Hasil per situs dan lama scraping per situs (detik).
    """
    if not labels:
        return [], {}

    p, browser, page = start_browser()
    batches = []
    durations = {}

    try:
        for label in labels:
            if on_event:
                on_event({"event": "start", "source": label})
            started = time.time()
            jobs = []
            cache = JobCache(cache_path(CACHE_DIR, label), max_age_days=CACHE_DAYS) if CACHE_ENABLED else NO_CACHE
            try:
                scrape_func, args = SOURCES[label]
                result = run_scraper(label, scrape_func, page, *args, cache=cache)
                if not isinstance(result, list):
                    raise TypeError(f"scraper returned {type(result).__name__}, not a list")
                jobs = result
                for job in jobs:
                    if isinstance(job, dict) and job.get("link"):
                        job["link"] = clean_url(job["link"])
                batches.append(jobs)
            except Exception as exc:
                print(f"[!] {label} failed: {exc}")
            try:
                cache.save()
            except OSError as exc:
                print(f"[!] could not save {label} cache: {exc}")
            if cache.hits or cache.misses:
                print(f"[cache] {label}: {cache.hits} reused, {cache.misses} scraped")
            durations[label] = max(1, round(time.time() - started))
            if on_event:
                on_event({"event": "done", "source": label, "jobs": len(jobs)})
    finally:
        # Cleanup: Menutup browser setelah semua selesai
        browser.close()
        p.stop()

    return batches, durations

def run(on_progress=None):
    """
    Menjalankan seluruh alur scraping:
    1. Membagi situs ke container ini dan ke worker (SCRAPER_WORKER_URLS),
       seimbang menurut lama scraping tiap situs pada run sebelumnya.
    2. Semua shard berjalan bersamaan, masing-masing dengan browser sendiri.
    3. Penggabungan hasil ke dalam satu list yang diacak merata per situs.
    4. Export data ke format JSON.
    """
    print(f"Maximum jobs per source: {MAX_JOBS}")
    print(f"Workers: {WORKER_URLS or 'none (single container)'}")

    previous = load_durations(DURATIONS_PATH)
    jobs_by_source, durations = run_parallel(
        list(SOURCES),
        WORKER_URLS,
        scrape_sources,
        previous,
        on_progress=on_progress,
        timeout_seconds=MAX_RUNTIME_MINUTES * 60,
    )

    try:
        save_durations(DURATIONS_PATH, durations, previous)
    except OSError as exc:
        print(f"[!] could not save source durations: {exc}")

    all_jobs = balance_sources(jobs_by_source)

    # Simpan hasil gabungan ke dalam folder data
    with open("data/jobs_combined.json", "w", encoding="utf-8") as f:
        json.dump(all_jobs, f, indent=2, ensure_ascii=False)

    print("[+] Selesai!")
    return len(all_jobs)

def upload_json_to_api():
    file_path = 'data/jobs_combined.json'
    dashboard_url = os.getenv('DASHBOARD_URL', 'http://dashboard:3000').rstrip('/')
    api_url = f"{dashboard_url}/api/admin/import"
    api_key = os.getenv('SCRAPER_API_KEY')
    import_table = os.getenv('SCRAPER_IMPORT_TABLE', 'jobs_combined')

    if not os.path.exists(file_path):
        print("File tidak ditemukan.")
        return

    if not api_key:
        print("SCRAPER_API_KEY belum diset; upload dibatalkan.")
        return

    headers = {
        'x-api-key': api_key
    }

    try:
        with open(file_path, 'rb') as payload:
            data = {'table': import_table}
            files = {
                'file': ('jobs_combined.json', payload, 'application/json')
            }
            response = requests.post(api_url, headers=headers, data=data, files=files)
            if response.status_code == 200:
                result = response.json()
                print("Upload berhasil:", result)
                return result
            else:
                raise RuntimeError(f"Upload gagal ({response.status_code}): {response.text}")
    except Exception as e:
        print(f"Terjadi error: {e}")
        raise


if __name__ == "__main__":
    run()
    upload_json_to_api()
