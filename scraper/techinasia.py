import random
import time

def human_delay(min_sec=4, max_sec=8):
    """TIA lebih ketat soal rate limiting, jadi kita beri jeda lebih lama."""
    delay = random.uniform(min_sec, max_sec)
    time.sleep(delay)

def scrape_techinasia(page, keyword="data analyst", max_jobs=5):
    all_results = []
    base_url = "https://www.techinasia.com"
    # TIA menggunakan query q untuk keyword
    search_url = f"{base_url}/jobs/search?q={keyword.replace(' ', '%20')}"

    print(f"[*] Membuka Tech in Asia: {keyword}")
    
    try:
        page.goto(search_url, wait_until="networkidle")
        
        # Tunggu artikel/card lowongan muncul
        # TIA sering menggunakan class 'item' atau 'job-card'
        page.wait_for_selector("article", timeout=15000)
        
        # Mengambil link job dari card
        job_links = page.locator("article a[href*='/jobs/']").all()
        job_urls = []
        for link in job_links:
            href = link.get_attribute("href")
            if href and "/jobs/" in href and not any(x in href for x in ["search", "collection"]):
                full_url = href if href.startswith("http") else f"{base_url}{href}"
                if full_url not in job_urls:
                    job_urls.append(full_url)

        print(f"[+] Ditemukan {len(job_urls)} lowongan di Tech in Asia.")

        for i, url in enumerate(job_urls[:max_jobs]):
            print(f"\n[{i+1}/{max_jobs}] TIA Scraping: {url}")
            
            try:
                page.goto(url, wait_until="domcontentloaded")
                page.wait_for_timeout(3000) # Tunggu render data

                # --- SELEKTOR STABIL UNTUK TECH IN ASIA ---

                # Judul Pekerjaan
                title = page.locator("h1").first.inner_text() if page.locator("h1").count() > 0 else "N/A"

                # Nama Perusahaan (Biasanya ada di breadcrumb atau heading di bawah h1)
                company = "N/A"
                company_loc = page.locator("div[class*='company_name'], a[href*='/companies/']").first
                if company_loc.count() > 0:
                    company = company_loc.inner_text()

                # Lokasi & Detail Lainnya
                location = "N/A"
                # TIA sering menaruh info di bagian list icon (location, job type)
                meta_info = page.locator("div[class*='job-meta'], div[class*='JobHeader']").locator("span, a").all_inner_texts()
                for info in meta_info:
                    if any(loc in info for loc in ["Jakarta", "Indonesia", "Remote", "Singapore", "Malaysia"]):
                        location = info.strip()
                        break

                # SKILLS
                skills = []
                # Mencari section 'Required Skills'
                skill_heading = page.locator("h4:has-text('Skills'), h3:has-text('Skills')").first
                if skill_heading.count() > 0:
                    # TIA biasanya menggunakan tag/label di bawah heading skills
                    skill_elements = skill_heading.locator("xpath=./following-sibling::div").first.locator("span, a").all_inner_texts()
                    skills = [s.strip() for s in skill_elements if s.strip() and len(s) < 25]

                # REQUIREMENTS / DESCRIPTION
                requirements = []
                # TIA biasanya menggabungkan deskripsi dan persyaratan dalam satu div besar
                req_section = page.locator("div[class*='job-description'], section[id='job-description']").first
                if req_section.count() > 0:
                    # Ambil poin-poin list (bullet points)
                    raw_reqs = req_section.locator("li").all_inner_texts()
                    requirements = [r.strip() for r in raw_reqs if len(r) > 10]

                job_data = {
                    "title": title,
                    "company": company,
                    "location": location,
                    "skills": list(set(skills)),
                    "requirements": requirements,
                    "link": url,
                    "source": "Tech in Asia",
                    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                }
                
                print(f"    Berhasil: {title} @ {company}")
                all_results.append(job_data)

                human_delay(5, 10) # TIA sangat sensitif, beri jeda lebih lama

            except Exception as e:
                print(f"    [!] Error pada detail job TIA: {e}")
                continue

    except Exception as e:
        print(f"[!] Gagal memuat Tech in Asia: {e}")

    return all_results