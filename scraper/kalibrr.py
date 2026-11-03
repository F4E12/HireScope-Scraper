"""
Kalibrr Scraper Module
----------------------
Modul ini menangani ekstraksi data dari platform Kalibrr.
Strategi: 
1. Menangani 'Load More' secara repetitif untuk memuat daftar lowongan yang lebih panjang.
2. Memanfaatkan atribut Microdata (itemprop) untuk ekstraksi data yang lebih akurat.
3. Implementasi filter lokasi untuk memastikan data relevan dengan wilayah Indonesia.

"""

import random
import time

from core.job_cache import NO_CACHE
from core.waits import wait_for_content, wait_for_count_above, wait_for_list

def human_delay(min_sec=3, max_sec=6):
    """
    Memberikan jeda acak untuk menghindari deteksi bot.
    Kalibrr memiliki sistem proteksi yang cukup sensitif terhadap pola akses cepat.
    """
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_kalibrr(page, max_jobs=5, cache=NO_CACHE):
    """
    Fungsi utama untuk scraping lowongan IT di Kalibrr.

    Args:
        page (Page): Objek browser page Playwright.
        max_jobs (int): Batas maksimal data yang ingin diambil.

    Returns:
        list[dict]: Daftar lowongan yang berhasil diekstrak.
    """
    all_results = []
    base_url = "https://www.kalibrr.id"
    # Mengarah langsung ke landing page kategori IT & Software
    start_url = f"{base_url}/id-ID/home/i/it-and-software"

    print(f"[*] Membuka Kalibrr IT Landing: {start_url}")


    try:
        page.goto(start_url, wait_until="domcontentloaded")
        wait_for_list(page, "a[itemprop='name']")
        
        # --- Tahap 1: Loading Data ---
        # Klik tombol 'Load more' beberapa kali untuk memperbanyak daftar kartu lowongan
        load_clicks = 3 
        
        for i in range(load_clicks):
            print(f"[*] Menekan 'Load more jobs' (Tahap {i+1})...")
            load_more_button = page.locator("button.k-btn-primary:has-text('Load more jobs')")
            
            if load_more_button.is_visible():
                load_more_button.scroll_into_view_if_needed()
                before = page.locator("a[itemprop='name']").count()
                load_more_button.click()
                wait_for_count_above(page, "a[itemprop='name']", before) 
                # Simulasi scroll setelah klik untuk memicu lazy loading gambar/elemen
                page.mouse.wheel(0, 1000)
            else:
                print("[!] Tombol Load More tidak ditemukan atau sudah habis.")
                break
        
        # Ekstraksi semua link lowongan yang muncul menggunakan atribut itemprop
        job_links = page.locator("a[itemprop='name']").all()
        job_urls = []
        for link in job_links:
            href = link.get_attribute("href")
            if href and "/jobs/" in href:
                full_url = href if href.startswith("http") else f"{base_url}{href}"
                if full_url not in job_urls:
                    job_urls.append(full_url)

        print(f"[+] Berhasil mengumpulkan {len(job_urls)} link. Mulai ekstraksi detail...")

        # --- Tahap 2: Detail Extraction ---
        for i, url in enumerate(job_urls[:max_jobs]):
            print(f"\n[{i+1}/{max_jobs}] Kalibrr Detail: {url}")

            if cache.is_skipped(url):
                print("    [SKIP] Luar negeri (cache)")
                continue
            cached = cache.get(url)
            if cached:
                all_results.append(cached)
                print("    Dari cache")
                continue

            try:
                page.goto(url, wait_until="domcontentloaded")
                wait_for_content(page, "h1[itemprop='title']")
                
                # Ekstraksi Lokasi & Validasi wilayah
                location = "N/A"
                loc_loc = page.locator("span[itemscope][itemtype*='PostalAddress']").first
                if loc_loc.count() > 0:
                    location = loc_loc.inner_text().strip()
                
                # Filter: Hanya mengambil lowongan di Indonesia atau Remote
                if "indonesia" not in location.lower() and not any(city in location.lower() for city in ["jakarta", "tangerang", "surabaya", "remote"]):
                     print(f"    [SKIP] Luar negeri: {location}")
                     cache.skip(url)
                     continue

                # Ekstraksi menggunakan atribut itemprop
                title = page.locator("h1[itemprop='title']").inner_text().strip() if page.locator("h1[itemprop='title']").count() > 0 else "N/A"
                company = page.locator("h2.k-inline-block").first.inner_text().strip() if page.locator("h2.k-inline-block").count() > 0 else "N/A"

                # Deskripsi dan Kualifikasi (dipecah menjadi list per baris)
                desc_loc = page.locator("div[itemprop='description']")
                description = [line.strip() for line in desc_loc.inner_text().split('\n') if line.strip()] if desc_loc.count() > 0 else []

                qual_loc = page.locator("div[itemprop='qualifications']")
                qualifications = [line.strip() for line in qual_loc.inner_text().split('\n') if line.strip()] if qual_loc.count() > 0 else []

                industry = page.locator("span[itemprop='industry']").inner_text().strip() if page.locator("span[itemprop='industry']").count() > 0 else "N/A"
                
                # Ekstraksi informasi pendidikan melalui pencarian teks
                education = "N/A"
                edu_loc = page.locator("a:has-text('program'), a:has-text('Bachelor'), a:has-text('Sarjana')").first
                if edu_loc.count() > 0:
                    education = edu_loc.inner_text().strip()

                # Menyusun data ke dalam dictionary gabungan
                job_data = {
                    "title": title,
                    "company": company,
                    "location": location,
                    "description": description,
                    "requirements": qualifications,
                    "education": education,
                    "industry": industry,
                    "link": url,
                    "source": "Kalibrr",
                    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                all_results.append(job_data)
                cache.put(url, job_data)
                
                print(f"    Berhasil: {title} @ {company}")
                human_delay(4, 7)

            except Exception as e:
                print(f"    [!] Error detail: {e}")
                continue

    except Exception as e:
        print(f"[!] Error Kalibrr Landing: {e}")

    return all_results