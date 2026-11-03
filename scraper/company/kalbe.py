"""
Kalbe Farma (Workday) Scraper Module
------------------------------------
Modul ini menangani ekstraksi data dari portal karir Kalbe Farma yang berbasis Workday.
Strategi:
1. Menangani sistem navigasi Split-View: Klik pada sidebar kiri untuk memicu render detail di panel kanan.
2. Ekstraksi berbasis Automation ID: Menggunakan atribut 'data-automation-id' yang disediakan Workday 
   untuk stabilitas selektor yang lebih tinggi dibandingkan class CSS.
3. Regex Text Processing: Membersihkan dan memisahkan blok teks deskripsi besar menjadi poin-poin terstruktur.

"""

import random
import re
import time
from playwright.sync_api import Page

from core.job_cache import NO_CACHE, card_key
from core.waits import read_text, wait_for_list, wait_for_text_change

def human_delay(min_sec=3, max_sec=6):
    """
    Memberikan jeda waktu acak untuk mensimulasikan aktivitas browsing manusia.
    """
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_kalbe(page: Page, max_jobs=5, cache=NO_CACHE):
    """
    Fungsi utama untuk mengambil lowongan kerja dari portal Workday Kalbe Farma.

    Args:
        page (Page): Instance halaman Playwright.
        max_jobs (int): Batas maksimal lowongan yang ingin diambil.

    Returns:
        list[dict]: List berisi data lowongan terstruktur hasil scraping.
    """
    all_results = []
    # URL target langsung mengarah ke portal eksternal Workday Kalbe
    target_url = "https://kalbe.wd102.myworkdayjobs.com/en-US/External"
 
    print(f"[*] Membuka Karir Kalbe (Workday): {target_url}")
    
    try:
        # --- 1. NAVIGASI ---
        # Workday merender di sisi klien; daftar kartu ditunggu di bawah, bukan networkidle
        page.goto(target_url, wait_until="domcontentloaded", timeout=60000)

        # --- 2. IDENTIFIKASI DAFTAR (SIDEBAR) ---
        job_card_selector = "li.css-1q2dra3"
        if not wait_for_list(page, job_card_selector, timeout_ms=20000):
            raise RuntimeError("job cards did not appear")
        
        cards = page.locator(job_card_selector).all()
        print(f"[+] Ditemukan {len(cards)} card lowongan. Memproses...")

        # --- 3. EKSTRAKSI DATA BERBASIS CLICK ---
        for i in range(min(len(cards), max_jobs)):
            try:
                current_card = page.locator(job_card_selector).nth(i)
                
                # Mengambil judul dari kartu di sisi kiri menggunakan data-automation-id
                title = current_card.locator("[data-automation-id='jobTitle']").inner_text().strip()
                
                print(f"\n[{i+1}] Mengambil Detail: {title}")

                key = card_key("kalbe", current_card.inner_text())
                cached = cache.get(key)
                if cached:
                    all_results.append(cached)
                    print("    Dari cache")
                    continue

                header = page.locator("[data-automation-id='jobDetails'] [data-automation-id='jobPostingHeader']")
                previous_title = read_text(header)

                # Klik pada kartu untuk memuat detail di panel sebelah kanan
                current_card.click()

                # Tunggu hingga panel detail (jobDetails) muncul dan berganti ke lowongan ini
                page.wait_for_selector("[data-automation-id='jobDetails']", timeout=15000)
                wait_for_text_change(page, header, previous_title, timeout_ms=4000)

                detail_panel = page.locator("[data-automation-id='jobDetails']")

                # --- EKSTRAKSI METADATA (LOKASI, TIPE, REQ ID) ---
                location = "N/A"
                loc_element = detail_panel.locator("[data-automation-id='locations'] dd").first
                if loc_element.count() > 0:
                    location = loc_element.inner_text().strip()

                job_type = "N/A"
                type_element = detail_panel.locator("[data-automation-id='time'] dd").first
                if type_element.count() > 0:
                    job_type = type_element.inner_text().strip()

                req_id = "N/A"
                req_element = detail_panel.locator("[data-automation-id='requisitionId'] dd").first
                if req_element.count() > 0:
                    req_id = req_element.inner_text().strip()

                # --- PARSING DESKRIPSI & REQUIREMENTS ---
                # Workday menaruh seluruh info dalam satu blok teks besar, perlu pemrosesan Regex
                description_element = detail_panel.locator("[data-automation-id='jobPostingDescription']")
                raw_text = description_element.inner_text()
                
                lines = raw_text.split('\n')
                job_points = []
                for line in lines:
                    clean_line = line.strip()
                    # Filter: Hanya mengambil baris yang diawali bullet point (- atau •)
                    if clean_line.startswith('-') or clean_line.startswith('•'):
                        # Regex untuk membersihkan simbol bullet dari awal string
                        clean_line = re.sub(r'^[-•]\s*', '', clean_line)
                        job_points.append(clean_line)

                # --- Menyusun data ke dalam dictionary gabungan ---
                job_data = {
                    "title": title,
                    "company": "PT Kalbe Farma Tbk",
                    "location": location,
                    "job_type": job_type,
                    "requisition_id": req_id,
                    "description": job_points,
                    "link": page.url,
                    "source": "Kalbe Workday",
                    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                all_results.append(job_data)
                cache.put(key, job_data)
                
                print(f"    [OK] Berhasil: {title} ({location})")
                human_delay()

            except Exception as e:
                print(f"    [!] Gagal pada card ke-{i+1}: {str(e)[:50]}")
                continue

    except Exception as e:
        print(f"[!] Error Fatal Kalbe Workday: {e}")

    return all_results