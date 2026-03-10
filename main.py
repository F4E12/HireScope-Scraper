import json

from core.browser import start_browser
from scraper.dealls import scrape_dealls
from scraper.glints import scrape_glints
from scraper.jobleads import scrape_jobleads
from scraper.loker import scrape_loker
from scraper.techinasia import scrape_techinasia
from scraper.kalibrr import scrape_kalibrr
from scraper.karir import scrape_karir
import time

def run():
    p, browser, page = start_browser()
    all_jobs = []

    # print("--- Scraping Glints ---")
    # jobs_glints = scrape_glints(page, "Software Engineer", max_jobs=3)
    # all_jobs.extend(jobs_glints)

    # switch_platform_delay()

    # print("--- Scraping Tech in Asia ---")
    # jobs_tia = scrape_techinasia(page, max_jobs=3)
    # all_jobs.extend(jobs_tia)


    # print("--- Scraping Kalibrr ---")
    # jobs_kalibrr = scrape_kalibrr(page, max_jobs=40)
    # all_jobs.extend(jobs_kalibrr)

    # switch_platform_delay()

    # print("--- Scraping Karir ---")
    # jobs_karir = scrape_karir(page, max_jobs=15)
    # all_jobs.extend(jobs_karir)

    # switch_platform_delay()

    # print("--- Scraping Loker.id ---")
    # jobs_loker = scrape_loker(page, max_jobs=50)
    # all_jobs.extend(jobs_loker)

    # switch_platform_delay()

    # print("--- Scraping Dealls ---")
    # jobs_dealls = scrape_dealls(page, max_jobs=50)
    # all_jobs.extend(jobs_dealls)

    # switch_platform_delay()

    print("--- Scraping JobLeads ---")
    jobs_jobleads = scrape_jobleads(page, max_jobs=50)
    all_jobs.extend(jobs_jobleads)

    browser.close()
    p.stop()

    # Simpan hasil gabungan
    with open("data/jobleads.json", "w", encoding="utf-8") as f:
        json.dump(all_jobs, f, indent=2, ensure_ascii=False)

def switch_platform_delay():
    print("\n--- Switch Platform Delay ---")
    time.sleep(10)

if __name__ == "__main__":
    run()