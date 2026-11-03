"""
Karir BCA Scraper Module
------------------------
Modul ini menangani ekstraksi data dari portal resmi Karir Bank Central Asia (BCA).
Strategi:
1. Navigasi langsung ke kategori fungsi pekerjaan IT menggunakan UUID unik pada parameter URL.
2. Ekstraksi link detail dari komponen kartu (card) sebelum melakukan iterasi halaman.
3. Parsing data spesifik menggunakan selektor ID (#requirement, #work-location) untuk akurasi tinggi.

"""

import random
import time
from playwright.sync_api import Page

from core.job_cache import NO_CACHE
from core.waits import wait_for_content, wait_for_list

def human_delay(min_sec=2, max_sec=5):
    """
    Memberikan jeda waktu acak untuk mensimulasikan aktivitas browsing manusia.
    """
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_bca(page: Page, max_jobs=5, cache=NO_CACHE):
    """
    Fungsi utama untuk mengambil lowongan kerja IT dari Karir BCA.

    Args:
        page (Page): Instance halaman Playwright.
        max_jobs (int): Batas maksimal lowongan yang ingin diambil.

    Returns:
        list[dict]: List berisi data lowongan terstruktur khusus BCA.
    """
    all_results = []
    # URL Dasar dan target spesifik untuk fungsi 'IT'
    base_url = "https://karir.bca.co.id"
    target_url = f"{base_url}/candidate/id/career?jobFunction=b3fcfec6-36c1-4cc6-85bf-d3c517259be0"

    print(f"[*] Membuka Karir BCA IT: {target_url}")
    
    try:
        page.goto(target_url, wait_until="domcontentloaded")

        # --- Tahap 1: Pengumpulan URL ---
        # Selektor kartu lowongan menggunakan class Tailwind yang spesifik
        job_card_selector = "div.relative.shadow-card"
        if not wait_for_list(page, job_card_selector, timeout_ms=20000):
            raise RuntimeError("job cards did not appear")
        
        job_cards = page.locator(job_card_selector).all()
        job_links = []
        
        for card in job_cards:
            # Mengambil link dari tombol 'Lihat Detail' di setiap kartu
            link_element = card.locator("a:has-text('Lihat Detail')").first
            href = link_element.get_attribute("href")
            if href:
                # Normalisasi URL jika path bersifat relatif
                job_links.append(f"{base_url}{href}" if href.startswith("/") else href)

        print(f"[+] Ditemukan {len(job_links)} lowongan di BCA. Mulai ekstraksi detail...")

        # --- Tahap 2: Ekstraksi Detail ---
        for i, url in enumerate(job_links[:max_jobs]):
            print(f"\n[{i+1}/{max_jobs}] BCA Detail: {url}")

            cached = cache.get(url)
            if cached:
                all_results.append(cached)
                print("    Dari cache")
                continue

            try:
                page.goto(url, wait_until="domcontentloaded")
                wait_for_content(page, "#requirement")

                # 1. Judul Pekerjaan: Mengincar elemen h1 atau paragrap
                title = page.locator("h1, p.text-blue-primary-10").first.inner_text().strip()
                
                # 2. Perusahaan: Diatur manual karena ini khusus untuk BCA
                company = "Bank Central Asia (BCA)"

                # 3. Persyaratan: Mengambil list dari section dengan ID #requirement
                requirements = []
                req_section = page.locator("#requirement")
                if req_section.count() > 0:
                    req_list = req_section.locator("ul li").all_inner_texts()
                    # Menghapus duplikat sambil mempertahankan urutan (menggunakan dict.fromkeys)
                    requirements = list(dict.fromkeys([r.strip() for r in req_list if r.strip()]))

                # 4. Lokasi Penempatan: Mengambil list dari section ID #work-location
                locations = []
                loc_section = page.locator("#work-location")
                if loc_section.count() > 0:
                    loc_list = loc_section.locator("ul li").all_inner_texts()
                    raw_locations = [l.strip() for l in loc_list if l.strip()]
                    locations = list(set(raw_locations))

                # 5. Pengalaman: Diambil dari header detail pekerjaan
                experience = "Fresh Graduate"
                exp_loc = page.locator("#experience-level span").first
                if exp_loc.count() > 0:
                    experience = exp_loc.inner_text().strip()

                # Menyusun data ke dalam dictionary gabungan
                job_data = {
                    "title": title,
                    "company": company,
                    "location": ", ".join(locations), 
                    "experience_level": experience,
                    "requirements": requirements,
                    "link": url,
                    "source": "Karir BCA",
                    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                all_results.append(job_data)
                cache.put(url, job_data)
                
                print(f"    OK: {title}")
                human_delay(3, 6)

            except Exception as e:
                print(f"    [!] Gagal pada detail BCA: {e}")
                continue

    except Exception as e:
        print(f"[!] Error Fatal Karir BCA: {e}")

    return all_results