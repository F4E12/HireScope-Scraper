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

    # print("--- Scraping Glints ---")
    # jobs_glints = scrape_glints(page, "Software Engineer", max_jobs=3)
    # all_jobs.extend(jobs_glints)

    # switch_platform_delay()

    # print("--- Scraping Tech in Asia ---")
    # jobs_tia = scrape_techinasia(page, max_jobs=50)
    # all_jobs.extend(jobs_tia)


    # print("--- Scraping Kalibrr ---")
    # jobs_kalibrr = scrape_kalibrr(page, max_jobs=50)
    # all_jobs.extend(jobs_kalibrr)

    # switch_platform_delay()

    print("--- Scraping Karir ---")
    jobs_karir = scrape_karir(page, max_jobs=50)
    all_jobs.extend(jobs_karir)

    # switch_platform_delay()

    # print("--- Scraping Loker.id ---")
    # jobs_loker = scrape_loker(page, max_jobs=50)
    # all_jobs.extend(jobs_loker)

    # switch_platform_delay()

    # print("--- Scraping Dealls ---")
    # jobs_dealls = scrape_dealls(page, max_jobs=50)
    # all_jobs.extend(jobs_dealls)

    # switch_platform_delay()

    # print("--- Scraping JobLeads ---")
    # jobs_jobleads = scrape_jobleads(page, max_jobs=50)
    # all_jobs.extend(jobs_jobleads)
    
    # switch_platform_delay()
    
    # print("--- Scraping BCA ---")
    # jobs_bca = scrape_bca(page, max_jobs=50)
    # all_jobs.extend(jobs_bca)

    # switch_platform_delay()

    # print("--- Scraping BLIBLI ---")
    # jobs_blibli = scrape_blibli(page, max_jobs=50)
    # all_jobs.extend(jobs_blibli)
    
    # switch_platform_delay()

    # print("--- Scraping kalbe ---")
    # jobs_kalbe = scrape_kalbe(page, max_jobs=50)
    # all_jobs.extend(jobs_kalbe)

    # switch_platform_delay()
    
    # print("--- Scraping remote ---")
    # jobs_remote = scrape_remotejobs(page, max_jobs=100)
    # all_jobs.extend(jobs_remote)
    
    # switch_platform_delay()
    
    # print("--- Scraping remote ---")
    # jobs_gulftalent = scrape_gulftalent(page, max_jobs=5)
    # all_jobs.extend(jobs_gulftalent)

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
