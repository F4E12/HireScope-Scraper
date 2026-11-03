"""
Karir.com Scraper Module
------------------------
Modul ini menangani ekstraksi data dari portal Karir.com.
Strategi:
1. Iterasi berdasarkan ID Fungsi Pekerjaan (Job Function) khusus bidang IT.
2. Navigasi melalui tab menu detail (Description, Requirements, Skills) menggunakan ID selektor.
3. Penanganan pagination berbasis nomor halaman dinamis.

"""

import random
import time
from playwright.sync_api import Page

from core.job_cache import NO_CACHE, card_key
from core.waits import read_text, wait_for_list, wait_for_text_change

def human_delay(min_sec=2, max_sec=5):
    """
    Simulasi jeda waktu manusia untuk menghindari rate-limiting.
    """
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_karir(page: Page, max_jobs=5, cache=NO_CACHE):
    """
    Fungsi utama untuk mengambil data lowongan kerja dari Karir.com.

    Args:
        page (Page): Instance halaman Playwright.
        max_jobs (int): Jumlah maksimal pekerjaan yang ingin diambil per kategori.

    Returns:
        list[dict]: Kumpulan data pekerjaan yang berhasil diekstrak.
    """
    all_results = []
    # ID 91-94 merepresentasikan sub-kategori IT di Karir.com
    job_functions = [91, 92, 93, 94]

    for jf in job_functions:
        search_url = f"https://karir.com/search-lowongan?jobFunction={jf}"
        print(f"[*] Membuka Karir.com: {search_url}")

        try:
            page.goto(search_url, wait_until="domcontentloaded")
            wait_for_list(page, "div[class*='container']:has(div[class*='info-company-stack'])")

            while True:
                # Selektor untuk kartu lowongan kerja
                job_card_selector = "div[class*='container']:has(div[class*='info-company-stack'])"
                total_available = page.locator(job_card_selector).count()
                limit = min(total_available, max_jobs)

                print(f"[+] Ditemukan {total_available} lowongan. Memproses {limit} data...")

                for i in range(limit):
                    current_card = page.locator(job_card_selector).nth(i)

                    try:
                        key = card_key("karir", current_card.inner_text())
                        cached = cache.get(key)
                        if cached:
                            all_results.append(cached)
                            print("    Dari cache")
                            continue

                        title_locator = page.locator("#job-header-wrapper p[type='Heading4']")
                        previous_title = read_text(title_locator)

                        # Interaksi: Scroll dan klik kartu untuk memuat detail di sisi kanan/halaman baru
                        current_card.scroll_into_view_if_needed()
                        current_card.click(timeout=10000)

                        # Menunggu hingga panel detail berganti ke lowongan yang diklik
                        page.wait_for_selector("#job-header-wrapper", timeout=10000)
                        wait_for_text_change(page, title_locator, previous_title, timeout_ms=3000)

                        detail_panel = page.locator("#job-header-wrapper")


                        # Ekstraksi informasi dasar menggunakan tipe paragraph heading
                        title = detail_panel.locator("p[type='Heading4']").first.inner_text() if detail_panel.locator("p[type='Heading4']").count() > 0 else "N/A"
                        company = detail_panel.locator("p[type='Body2']").first.inner_text() if detail_panel.locator("p[type='Body2']").count() > 0 else "N/A"

                        # Lokasi biasanya berada pada indeks ke-3 dari kumpulan info metadata
                        location = "N/A"
                        meta_info = detail_panel.locator("p[type='Body2']").all_inner_texts()
                        if len(meta_info) >= 3:
                            location = meta_info[2]

                        # Ekstraksi konten dari tab menu yang berbeda (#menu-0, #menu-1, #menu-2)

                        # Tab Deskripsi
                        description = []
                        desc_p = detail_panel.locator("#menu-0 p.css-9wm0ee").locator("p").all_inner_texts()
                        description = [t.strip() for t in desc_p if t.strip()]

                        # Tab Requirements/Persyaratan
                        requirements = []
                        req_p = detail_panel.locator("#menu-1 p.css-duzejt").locator("p").all_inner_texts()
                        requirements = [t.strip() for t in req_p if t.strip()]

                        # Tab Skills/Keahlian
                        skills = []
                        skill_container = detail_panel.locator("#menu-2 div[class*='jsx-']")
                        if skill_container.count() > 0:
                            skills = [s.strip() for s in skill_container.locator("span, p").all_inner_texts() if s.strip()]

                        # Menyusun data ke dalam dictionary gabungan
                        job_data = {
                            "title": title,
                            "company": company,
                            "location": location,
                            "skills": list(set(skills)),
                            "requirements": requirements,
                            "description": description,
                            "link": page.url,
                            "source": "Karir.com",
                            "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                        }

                        print(f"OK: {title} @ {company}")
                        all_results.append(job_data)
                        cache.put(key, job_data)

                        human_delay(2, 4)

                    except:
                        continue

                # --- Logika Navigasi Halaman (Pagination) ---
                active_page = page.locator("div.pagination div[aria-current='true']")
                # Tanpa pagination berarti hanya satu halaman. Dulu ini menunggu 30 detik
                # sampai inner_text() gagal.
                if active_page.count() == 0:
                    break
                next_page_number = str(int(active_page.inner_text()) + 1)

                next_button = page.locator(f"div.pagination div:text('{next_page_number}')")

                if next_button.count() == 0:
                    break

                next_button.click()
                page.wait_for_timeout(2000)
                human_delay(2,4)

        except Exception as e:
            print(f"[!] Error Fatal Karir.com: {e}")

    return all_results