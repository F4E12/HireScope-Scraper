import json

from core.browser import start_browser
from scraper.glints import scrape_glints
from scraper.techinasia import scrape_techinasia_sitemap
import time

def run():
    p, browser, page = start_browser()
    all_jobs = []

    # Scraping dari Glints
    print("--- Scraping Glints ---")
    jobs_glints = scrape_glints(page, "Data Analyst", max_jobs=3)
    all_jobs.extend(jobs_glints)

    # Beri jeda antar platform agar tidak dianggap spamming dari satu IP
    print("\n--- Switch Platform Delay ---")
    time.sleep(10)

    # Scraping dari Tech in Asia
    print("--- Scraping Tech in Asia ---")
    jobs_tia = scrape_techinasia(page, "Data Analyst", max_jobs=3)
    all_jobs.extend(jobs_tia)

    browser.close()
    p.stop()

    # Simpan hasil gabungan
    with open("data/jobs_combined.json", "w", encoding="utf-8") as f:
        json.dump(all_jobs, f, indent=2, ensure_ascii=False)

if __name__ == "__main__":
    run()