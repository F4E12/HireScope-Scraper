import random
import time

from core.job_cache import NO_CACHE
from core.waits import wait_for_content, wait_for_list

def human_delay(min_sec=3, max_sec=6):
    """Memberikan jeda acak agar tidak terdeteksi sebagai bot."""
    delay = random.uniform(min_sec, max_sec)
    time.sleep(delay)

def scrape_glints(page, keyword="software engineer", max_jobs=5, cache=NO_CACHE):
    all_results = []
    base_url = "https://glints.com"
    search_url = f"{base_url}/id/opportunities/jobs/explore?keyword={keyword}"

    print(f"[*] Membuka halaman pencarian: {keyword}")
    
    try:
        page.goto(search_url, wait_until="domcontentloaded")
        
        # Tunggu daftar job muncul
        wait_for_list(page, "h2 a")
        
        job_links = page.locator("h2 a").all()
        job_urls = []
        for link in job_links:
            href = link.get_attribute("href")
            if href and "/opportunities/jobs/" in href:
                full_url = href if href.startswith("http") else f"{base_url}{href}"
                job_urls.append(full_url)

        print(f"[+] Ditemukan {len(job_urls)} lowongan. Mulai ekstraksi detail...")

        for i, url in enumerate(job_urls[:max_jobs]):
            print(f"\n[{i+1}/{max_jobs}] Scraping: {url}")

            cached = cache.get(url)
            if cached:
                all_results.append(cached)
                print("    Dari cache")
                continue

            try:
                page.goto(url, wait_until="domcontentloaded")

                # Lanjut begitu judul tampil, bukan menunggu 3 detik tetap
                wait_for_content(page, "h1") 

                # 1. JUDUL & PERUSAHAAN
                title = page.locator("h1").first.inner_text() if page.locator("h1").count() > 0 else "N/A"
                
                company = "N/A"
                company_link = page.locator("a[href*='/companies/']").first
                if company_link.count() > 0:
                    company = company_link.inner_text()

                # 2. LOKASI (Mencari di area Overview/Summary)
                location = "N/A"
                # Cari div yang class-nya mengandung 'JobOverView' atau 'JobSummary'
                overview_items = page.locator("div[class*='JobOverView'], div[class*='JobSummary']").locator("p, span").all_inner_texts()
                for text in overview_items:
                    if any(keyword in text for keyword in ["Jakarta", "Indonesia", "Remote", "Tangerang", "Office", "Kantor", "Banten", "Jawa"]):
                        location = text.strip()
                        break

                # 3. SKILLS (Berdasarkan HTML yang kamu berikan)
                skills = []
                # Cari judul 'Skills', lalu naik ke container-nya, lalu ambil semua teks p di dalamnya
                skill_heading = page.locator("h2:has-text('Skills')").first
                if skill_heading.count() > 0:
                    # Ambil semua tag p yang class-nya mengandung 'Skillssc__TagName'
                    skill_elements = page.locator("p[class*='Skillssc__TagName']").all_inner_texts()
                    skills = [s.strip() for s in skill_elements if s.strip()]

                # 4. REQUIREMENTS (Persyaratan)
                requirements = []
                req_heading = page.locator("h2:has-text('Persyaratan'), h2:has-text('Requirements')").first
                if req_heading.count() > 0:
                    # Cari elemen pembungkus (ancestor div) yang mengurusi Requirements
                    req_container = req_heading.locator("xpath=./ancestor::div[contains(@class, 'JobRequirementsContainer')]")
                    # Ambil semua teks dari wrapper konten tag
                    req_elements = req_container.locator("div[class*='TagContentWrapper']").all_inner_texts()
                    requirements = [r.strip() for r in req_elements if r.strip()]

                # 5. DATA AGGREGATION
                job_data = {
                    "title": title,
                    "company": company,
                    "location": location,
                    "skills": list(set(skills)), # Hapus duplikat
                    "requirements": list(set(requirements)),
                    "link": url,
                    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                }
                
                print(f"    Berhasil: {title} @ {company}")
                all_results.append(job_data)
                cache.put(url, job_data)

                # Delay antar job detail (Rate Limiting)
                human_delay()

            except Exception as e:
                print(f"    [!] Error pada detail job: {e}")
                continue

    except Exception as e:
        print(f"[!] Gagal memuat halaman pencarian: {e}")

    return all_results