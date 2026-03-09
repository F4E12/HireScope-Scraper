import json

from core.browser import start_browser
from scraper.dealls import scrape_dealls
from scraper.glints import scrape_glints
from scraper.loker import scrape_loker
from scraper.techinasia import scrape_techinasia
from scraper.kalibrr import scrape_kalibrr
from scraper.karir import scrape_karir
import time

def run():
    p, browser, page = start_browser()
    all_jobs = []

    # Scraping dari Glints
    # print("--- Scraping Glints ---")
    # jobs_glints = scrape_glints(page, "Data Analyst", max_jobs=3)
    # all_jobs.extend(jobs_glints)

    # # Beri jeda antar platform agar tidak dianggap spamming dari satu IP
    # print("\n--- Switch Platform Delay ---")
    # time.sleep(10)

    # Scraping dari Tech in Asia
    # print("--- Scraping Tech in Asia ---")
    # jobs_tia = scrape_techinasia(page, max_jobs=3)
    # all_jobs.extend(jobs_tia)

    # print("--- Scraping Kalibrr ---")
    # jobs_kalibrr = scrape_kalibrr(page, max_jobs=5)
    # all_jobs.extend(jobs_kalibrr)
    
    # print("--- Scraping Karir ---")
    # jobs_karir = scrape_karir(page, max_jobs=5)
    # all_jobs.extend(jobs_karir)

    # print("--- Scraping Loker.id ---")
    # jobs_loker = scrape_loker(page, max_jobs=5)
    # all_jobs.extend(jobs_loker)

    print("--- Scraping Dealls ---")
    jobs_dealls = scrape_dealls(page, max_jobs=5)
    all_jobs.extend(jobs_dealls)

    browser.close()
    p.stop()

    # Simpan hasil gabungan
    with open("data/jobs_combined.json", "w", encoding="utf-8") as f:
        json.dump(all_jobs, f, indent=2, ensure_ascii=False)

if __name__ == "__main__":
    run()