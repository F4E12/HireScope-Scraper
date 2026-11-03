"""
GulfTalent Scraper Module
-------------------------
Modul ini menangani ekstraksi data dari portal karir GulfTalent untuk wilayah Timur Tengah.
Strategi:
1. Navigasi Halaman (Manual Pagination): Membangun URL secara dinamis berbasis nomor halaman.
2. Table Row Traversal: Mengambil link detail dari baris tabel menggunakan GA (Google Analytics) tracking class.
3. Multi-Format Qualification Extraction: Menggunakan Regex untuk mendeteksi dan memisahkan poin-poin 
   kualifikasi yang sering kali digabung dalam satu tag paragraf oleh sistem Workday/internal situs.

"""

import random
import time
import re
from playwright.sync_api import Page

from core.job_cache import NO_CACHE
from core.waits import wait_for_content

def human_delay(min_sec=2, max_sec=5):
    """
    Memberikan jeda waktu acak untuk mensimulasikan aktivitas browsing manusia.
    Sangat penting untuk portal internasional guna menghindari deteksi pola bot otomatis.
    """
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_gulftalent(page: Page, max_jobs=10, cache=NO_CACHE):
    """
    Fungsi utama untuk scraping lowongan kerja IT dari GulfTalent.

    Args:
        page (Page): Instance halaman Playwright.
        max_jobs (int): Batas maksimal lowongan yang ingin diambil.

    Returns:
        list[dict]: List berisi data lowongan terstruktur hasil scraping.
    """
    all_results = []
    base_url = "https://www.gulftalent.com"
    category_path = "/jobs/industry/it"
    current_page_num = 1

    print(f"[*] Memulai scraping GulfTalent IT...")
    
    while len(all_results) < max_jobs:
        # Konstruksi URL Halaman secara manual (Manual Pagination)
        if current_page_num == 1:
            target_url = f"{base_url}{category_path}"
        else:
            target_url = f"{base_url}{category_path}/{current_page_num}"

        print(f"\n[PAGE {current_page_num}] Membuka List: {target_url}")
        
        try:
            # Gunakan domcontentloaded untuk mempercepat proses loading halaman list
            page.goto(target_url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_selector("table.table tbody tr", timeout=15000)
            
            # --- Tahap 1: Pengumpulan Link Detail ---
            rows = page.locator("table.table tbody tr").all()
            job_links_in_page = []
            
            for row in rows:
                # Mengincar anchor tag dengan class ga-job-click (Link detail lowongan)
                link_elem = row.locator("td a.ga-job-click").first
                if link_elem.count() > 0:
                    href = link_elem.get_attribute("href")
                    if href:
                        full_link = f"{base_url}{href}" if href.startswith("/") else href
                        job_links_in_page.append(full_link)

            if not job_links_in_page:
                print("[!] Tidak ada lowongan lagi ditemukan di halaman ini. Berhenti.")
                break

            # --- Tahap 2: Ekstraksi Detail Satu Per Satu ---
            for url in job_links_in_page:
                if len(all_results) >= max_jobs:
                    break
                
                print(f"    ({len(all_results)+1}/{max_jobs}) Detail: {url}")

                cached = cache.get(url)
                if cached:
                    all_results.append(cached)
                    print("    Dari cache")
                    continue

                try:
                    page.goto(url, wait_until="domcontentloaded")
                    wait_for_content(page, "[data-cy='job-title']")

                    # Ekstraksi Data Inti menggunakan data-cy attribute (Selektor yang stabil)
                    title = page.locator("[data-cy='job-title']").inner_text().strip()
                    company = page.locator(".panel-heading h2 a").first.inner_text().strip()
                    
                    location = "Middle East"
                    loc_container = page.locator(".panel-heading h2.text-base")
                    if loc_container.count() > 0:
                        location = loc_container.inner_text().replace('\n', ' ').strip()

                    # --- Tahap 3: Ekstraksi Kualifikasi (Advanced Filtering) ---
                    qual_points = []
                    desc_container = page.locator(".job-description")

                    if desc_container.count() > 0:
                        # Mengambil teks dari elemen paragraf, list, dan sibling header
                        raw_elements = desc_container.locator("h4 ~ p, h5 ~ p, li, p").all_inner_texts()
                        
                        for text in raw_elements:
                            # Pemisahan berbasis baris baru (\n) untuk menangani <br> di dalam <p>
                            lines = text.split('\n')
                            
                            for line in lines:
                                clean_line = line.strip()
                                
                                # Filter: Mengabaikan teks sampah, header, atau info perusahaan
                                if (not clean_line or 
                                    len(clean_line) < 10 or 
                                    any(x in clean_line for x in ["About the", "Client", "description"])):
                                    continue
                                
                                # Deteksi Bullet Point menggunakan Regex (•, -, *, +)
                                is_bullet = re.search(r'^[•\-*+]\s*', clean_line)
                                
                                if is_bullet:
                                    # Membersihkan simbol bullet agar teks murni tersimpan
                                    final_text = re.sub(r'^[•\-*+]\s*', '', clean_line)
                                    qual_points.append(final_text)
                                
                                # Fallback: Mengambil teks pendek dan padat (asumsi poin tanpa simbol)
                                elif len(clean_line) < 200: 
                                    qual_points.append(clean_line)

                    # --- Menyusun data ke dalam dictionary gabungan ---
                    job_data = {
                        "title": title,
                        "company": company,
                        "location": location,
                        "qualifications": list(dict.fromkeys(qual_points)), # Menghapus duplikasi
                        "is_global": True,
                        "link": url,
                        "source": "GulfTalent",
                        "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                    }
                    all_results.append(job_data)
                    cache.put(url, job_data)
                    
                    human_delay(1, 2)

                except Exception as e:
                    print(f"    [!] Skip detail: {str(e)[:50]}")
                    continue

            # Pindah ke nomor halaman berikutnya untuk iterasi loop
            current_page_num += 1
            
            # Verifikasi keberadaan tombol "Next" untuk mencegah loop tak terbatas
            if page.locator("ul.pagination li.jumper a:has-text('Next')").count() == 0:
                print("[*] Tombol Next tidak ditemukan. Selesai.")
                break

        except Exception as e:
            print(f"[!] Error Fatal pada Page {current_page_num}: {e}")
            break

    return all_results