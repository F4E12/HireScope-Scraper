"""
Dealls Scraper Module
---------------------
Modul ini menangani ekstraksi data lowongan kerja dari platform Dealls.
Strategi: 
1. Melakukan otomatisasi klik pada tombol 'Lebih Banyak' untuk memuat lebih banyak lowongan.
2. Melakukan ekstraksi URL detail berdasarkan pola 'data-index' dan filter URL khusus.
3. Parsing detail pekerjaan menggunakan selektor CSS berbasis struktur header dan section list.

"""

import random
import time
from playwright.sync_api import Page

from core.job_cache import NO_CACHE
from core.waits import wait_for_content, wait_for_count_above, wait_for_list

def human_delay(min_sec=3, max_sec=6):
    """
    Memberikan jeda acak untuk mensimulasikan waktu baca manusia dan 
    mengurangi risiko deteksi bot oleh server Dealls.
    """
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_dealls(page: Page, keyword="Software developer", max_jobs=5, cache=NO_CACHE):
    """
    Fungsi utama untuk mengambil data lowongan dari Dealls.

    Args:
        page (Page): Instance halaman Playwright.
        keyword (str): Kata kunci (saat ini default ke kategori IT & Software).
        max_jobs (int): Target jumlah lowongan yang ingin dikumpulkan.

    Returns:
        list[dict]: Kumpulan data hasil scraping.
    """
    all_results = []
    base_url = "https://dealls.com"
    # URL target langsung ke kategori IT & Software Engineering
    search_url = f"{base_url}/?loker=it-and-software-engineering"

    print(f"[*] Membuka Dealls Search: {search_url}")

    try:
        page.goto(search_url, wait_until="domcontentloaded")
        wait_for_list(page, "a[data-index][href*='/loker/']")
        
        # Selektor link lowongan: Menghindari link 'applied' atau 'saved' agar tidak duplikat/salah ambil
        job_selector = "a[data-index][href*='/loker/']:not([href*='/applied']):not([href*='/saved'])"

        job_urls = set()

        # --- Tahap 1: Pengumpulan URL (Crawling) ---
        while len(job_urls) < max_jobs:

            page.wait_for_selector(job_selector, timeout=15000)

            job_elements = page.locator(job_selector).all()

            for el in job_elements:
                href = el.get_attribute("href")
                if href:
                    full_url = href if href.startswith("http") else f"{base_url}{href}"
                    # Karakter '~' biasanya menandakan ID unik lowongan di Dealls
                    if "~" in full_url:
                        job_urls.add(full_url)

            if len(job_urls) >= max_jobs:
                break

            # Menangani Pagination / Load More
            load_more = page.locator("button:has(span:has-text('Lebih Banyak'))")

            if load_more.count() > 0:
                before = page.locator(job_selector).count()
                load_more.first.scroll_into_view_if_needed()
                load_more.first.click(force=True)
                if not wait_for_count_above(page, job_selector, before):
                    break
                human_delay(2,4)
            else:
                break

        # Membatasi jumlah link sesuai parameter max_jobs
        job_urls = list(job_urls)[:max_jobs]

        print(f"[+] Berhasil mengumpulkan {len(job_urls)} link lowongan")

        # --- Tahap 2: Ekstraksi Detail (Scraping) ---
        for i, url in enumerate(job_urls):

            print(f"\n[{i+1}/{len(job_urls)}] Dealls Detail: {url}")

            cached = cache.get(url)
            if cached:
                all_results.append(cached)
                print("    Dari cache")
                continue

            try:
                page.goto(url, wait_until="domcontentloaded")
                wait_for_content(page, "#job-header h1")

                header = page.locator("#job-header")

                # Ambil Title dan Company
                title = header.locator("h1").first.inner_text().strip() if header.locator("h1").count() > 0 else "N/A"
                company = header.locator("h2").first.inner_text().replace("•", "").strip() if header.locator("h2").count() > 0 else "N/A"

                # Parsing Metadata (Lokasi, Gaji, Tipe Kerja)
                location = "N/A"
                salary = "N/A"
                job_type = "N/A"

                # Mengambil semua teks dari elemen fleksibel di header
                meta_texts = header.locator("div.flex.items-center, li.flex.items-center").all_inner_texts()

                for text in meta_texts:
                    t = text.strip()

                    # Filter berdasarkan kata kunci spesifik untuk menentukan kategori field
                    if any(loc in t for loc in ["Surabaya","Jakarta","Bandung","Remote","On-site","Hybrid"]):
                        location = t

                    elif "Rp" in t:
                        salary = t

                    elif any(jt in t for jt in ["Full-Time","Contract","Internship","Part-Time"]):
                        job_type = t

                # Helper function untuk mengambil list dari section (Job Desc & Requirements)
                def get_section_list(header_text):
                    section = page.locator(f"div:has(h3:has-text('{header_text}'))").last
                    if section.count() > 0:
                        items = section.locator("li").all_inner_texts()
                        return [item.strip() for item in items if item.strip()]
                    return []

                description = get_section_list("Job Description")
                requirements = get_section_list("Requirements")

                # Menyusun data ke dalam dictionary gabungan
                job_data = {
                    "title": title,
                    "company": company,
                    "location": location,
                    "salary": salary,
                    "job_type": job_type,
                    "description": description,
                    "requirements": requirements,
                    "link": url,
                    "source": "Dealls",
                    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                all_results.append(job_data)
                cache.put(url, job_data)

                print(f"OK: {title} @ {company}")
                human_delay(3,5)

            except Exception as e:
                print(f"[!] Gagal memproses detail: {str(e)[:100]}")
                continue

    except Exception as e:
        print(f"[!] Error Fatal Dealls: {e}")

    return all_results