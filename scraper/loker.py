"""
Loker.id Scraper Module
-----------------------
Modul ini menangani ekstraksi data dari platform Loker.id.
Strategi:
1. Navigasi berbasis URL pagination untuk kategori Information Technology.
2. Ekstraksi link detail menggunakan kombinasi CSS Selector dan XPath parent traversal.
3. Parsing data terstruktur dari layout grid menggunakan helper function berbasis label text.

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

def scrape_loker(page: Page, max_jobs=5, cache=NO_CACHE):
    """
    Fungsi utama untuk mengambil lowongan kerja IT dari Loker.id.

    Args:
        page (Page): Instance halaman Playwright.
        max_jobs (int): Batas maksimal lowongan yang ingin diambil.

    Returns:
        list[dict]: List berisi data lowongan terstruktur.
    """

    all_results = []
    base_url = "https://www.loker.id"
    page_num = 1

    while len(all_results) < max_jobs:
        # Penanganan URL untuk halaman pertama vs halaman berikutnya
        if page_num == 1:
            start_url = f"{base_url}/lowongan-kerja/information-technology"
        else:
            start_url = f"{base_url}/lowongan-kerja/information-technology/page/{page_num}"

        print(f"[*] Membuka Loker.id IT: {start_url}")

        try:
            page.goto(start_url, wait_until="domcontentloaded")
            wait_for_list(page, "article.card h3")

            # Ekstraksi URL: Mencari H3 di dalam kartu, lalu naik ke elemen <a> pembungkusnya
            job_links = page.locator("article.card h3").locator("xpath=./parent::a").all()
            job_urls = []

            for link in job_links:
                href = link.get_attribute("href")
                if href:
                    full_url = href if href.startswith("http") else f"{base_url}{href}"
                    if full_url not in job_urls:
                        job_urls.append(full_url)

            if len(job_urls) == 0:
                break

            print(f"[+] Ditemukan {len(job_urls)} lowongan di page {page_num}")

            for url in job_urls:

                if len(all_results) >= max_jobs:
                    break

                print(f"\n[{len(all_results)+1}/{max_jobs}] Loker.id Detail: {url}")

                cached = cache.get(url)
                if cached:
                    all_results.append(cached)
                    print("    Dari cache")
                    continue

                try:
                    page.goto(url, wait_until="domcontentloaded")
                    wait_for_content(page, "h1.title")

                    # Selektor untuk area informasi grid (Lokasi, Gaji, dll)
                    info_grid = page.locator("div.grid-cols-2, div.grid-cols-1.gap-y-3")

                    def get_grid_value(label_text):
                        """
                        Helper function untuk mengambil nilai dari grid berdasarkan teks label.
                        Mencari div yang mengandung label tertentu dan mengambil teks nilainya.
                        """
                        container = info_grid.locator(f"div:has(div.font-bold:has-text('{label_text}'))").first
                        if container.count() > 0:
                            full_text = container.inner_text()
                            # Memisahkan label dan nilai berdasarkan baris baru
                            parts = [p.strip() for p in full_text.split('\n') if p.strip()]
                            if len(parts) > 1:
                                return parts[-1]
                            return parts[0] if parts else "N/A"
                        return "N/A"

                    # Ekstraksi data metadata menggunakan helper
                    location = get_grid_value("Lokasi")
                    job_type = get_grid_value("Tipe Pekerjaan")
                    education = get_grid_value("Pendidikan")
                    salary = get_grid_value("Gaji")

                    # Ekstraksi Judul dan Perusahaan
                    title = page.locator("h1.title").first.inner_text().strip() if page.locator("h1.title").count() > 0 else "N/A"

                    company = "N/A"
                    company_loc = page.locator("a[href*='/profile/'] span").first
                    if company_loc.count() > 0:
                        company = company_loc.inner_text().strip()

                    # Ekstraksi konten panjang (Description, Responsibilities, Requirements)
                    # Loker.id menggunakan class 'prose' untuk blok teks utama
                    sections = page.locator("div.prose").all_inner_texts()

                    description = [s.strip() for s in sections[0].split('\n') if s.strip()] if len(sections) > 0 else []
                    responsibilities = [s.strip() for s in sections[1].split('\n') if s.strip()] if len(sections) > 1 else []
                    requirements = [s.strip() for s in sections[2].split('\n') if s.strip()] if len(sections) > 2 else []

                    # Ekstraksi Keahlian (Skills) yang ditampilkan dalam bentuk badge/tag
                    skills = []
                    skill_header = page.locator("h2:has-text('Keahlian yang dibutuhkan')").first
                    if skill_header.count() > 0:
                        skill_container = page.locator("h2:has-text('Keahlian') + div")
                        skills = [s.strip() for s in skill_container.locator(".badge, .badge-small").all_inner_texts() if s.strip()]

                    # Menyusun data ke dalam dictionary gabungan
                    job_data = {
                        "title": title,
                        "company": company,
                        "location": location,
                        "salary": salary,
                        "job_type": job_type,
                        "education": education,
                        "skills": list(set(skills)),
                        "responsibilities": responsibilities,
                        "requirements": requirements,
                        "description": description,
                        "link": url,
                        "source": "Loker.id",
                        "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                    }
                    all_results.append(job_data)
                    cache.put(url, job_data)

                    print(f"OK: {title} @ {company}")
                    human_delay()

                except:
                    continue

            # Increment halaman untuk pagination
            page_num += 1
            human_delay()

        except:
            break

    return all_results