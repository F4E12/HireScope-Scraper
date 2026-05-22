import json

from core.browser import start_browser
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

def run_scraper(label, scrape_func, *args, **kwargs):
    print(f"--- Scraping {label} ---")
    jobs = scrape_func(*args, max_jobs=MAX_JOBS, **kwargs)
    switch_platform_delay()
    return jobs

def run():
    """
    Menjalankan seluruh alur scraping:
    1. Inisialisasi browser via Playwright.
    2. Eksekusi setiap modul scraper platform secara sekuensial.
    3. Penggabungan hasil ke dalam satu list.
    4. Export data ke format JSON.
    """

    # Inisialisasi browser engine
    p, browser, page = start_browser()
    all_jobs = []


    # --- Eksekusi Scraper Per Platform ---
    # Setiap fungsi scraper mengembalikan list of dictionaries

    print(f"Maximum jobs per source: {MAX_JOBS}")

    all_jobs.extend(run_scraper("Glints", scrape_glints, page, "Software Engineer"))
    all_jobs.extend(run_scraper("Tech in Asia", scrape_techinasia, page))
    all_jobs.extend(run_scraper("Kalibrr", scrape_kalibrr, page))
    all_jobs.extend(run_scraper("Karir", scrape_karir, page))
    all_jobs.extend(run_scraper("Loker.id", scrape_loker, page))
    all_jobs.extend(run_scraper("Dealls", scrape_dealls, page))
    all_jobs.extend(run_scraper("JobLeads", scrape_jobleads, page))
    all_jobs.extend(run_scraper("BCA", scrape_bca, page))
    all_jobs.extend(run_scraper("BLIBLI", scrape_blibli, page))
    all_jobs.extend(run_scraper("Kalbe", scrape_kalbe, page))
    all_jobs.extend(run_scraper("RemoteJobs", scrape_remotejobs, page))
    all_jobs.extend(run_scraper("GulfTalent", scrape_gulftalent, page))

    # Cleanup: Menutup browser setelah semua selesai
    browser.close()
    p.stop()

    # Simpan hasil gabungan ke dalam folder data
    with open("data/jobs_combined.json", "w", encoding="utf-8") as f:
        json.dump(all_jobs, f, indent=2, ensure_ascii=False)

    print("[+] Selesai!")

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
                print("Upload berhasil:", response.json())
            else:
                print(f"Upload gagal ({response.status_code}):", response.text)
    except Exception as e:
        print(f"Terjadi error: {e}")

def switch_platform_delay():
    """
    Memberikan jeda waktu saat berpindah platform.
    Berguna untuk menghindari deteksi pola bot yang terlalu cepat 
    saat mengakses domain yang berbeda.
    """
    print("\n--- Switch Platform Delay ---")
    time.sleep(10)

if __name__ == "__main__":
    run()
    upload_json_to_api()
