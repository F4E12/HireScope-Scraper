import random
import time

def human_delay(min_sec=3, max_sec=6):
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_kalibrr(page, max_jobs=5):
    all_results = []
    base_url = "https://www.kalibrr.id"
    start_url = f"{base_url}/id-ID/home/i/it-and-software"

    print(f"[*] Membuka Kalibrr IT Landing: {start_url}")
    
    try:
        page.goto(start_url, wait_until="networkidle")
        
        for _ in range(2):
            page.mouse.wheel(0, 2000)
            page.wait_for_timeout(1000)

        job_links = page.locator("a[itemprop='name']").all()
        job_urls = []
        for link in job_links:
            href = link.get_attribute("href")
            if href and "/jobs/" in href:
                full_url = href if href.startswith("http") else f"{base_url}{href}"
                if full_url not in job_urls:
                    job_urls.append(full_url)

        print(f"[+] Ditemukan {len(job_urls)} lowongan. Mulai ekstraksi detail...")

        for i, url in enumerate(job_urls[:max_jobs]):
            print(f"\n[{i+1}/{max_jobs}] Kalibrr Detail: {url}")
            try:
                page.goto(url, wait_until="domcontentloaded")
                page.wait_for_timeout(2000)
                
                title = page.locator("h1[itemprop='title']").inner_text().strip() if page.locator("h1[itemprop='title']").count() > 0 else "N/A"
                
                company = "N/A"
                company_loc = page.locator("h2.k-inline-block").first
                if company_loc.count() > 0:
                    company = company_loc.inner_text().strip()

                location = "N/A"
                loc_loc = page.locator("span[itemscope][itemtype*='PostalAddress']").first
                if loc_loc.count() > 0:
                    location = loc_loc.inner_text().strip()

                description = []
                desc_loc = page.locator("div[itemprop='description']")
                if desc_loc.count() > 0:
                    raw_text = desc_loc.inner_text()
                    description = [line.strip() for line in raw_text.split('\n') if line.strip()]

                qualifications = []
                qual_loc = page.locator("div[itemprop='qualifications']")
                if qual_loc.count() > 0:
                    raw_text = qual_loc.inner_text()
                    qualifications = [line.strip() for line in raw_text.split('\n') if line.strip()]

                industry = page.locator("span[itemprop='industry']").inner_text().strip() if page.locator("span[itemprop='industry']").count() > 0 else "N/A"
                
                education = "N/A"
                edu_loc = page.locator("a:has-text('Lulus program')").first
                if edu_loc.count() > 0:
                    education = edu_loc.inner_text().strip()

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
                
                print(f"    Berhasil: {title} @ {company}")
                all_results.append(job_data)
                
                human_delay(4, 7)

            except Exception as e:
                print(f"    [!] Error detail: {e}")
                continue

    except Exception as e:
        print(f"[!] Error Kalibrr Landing: {e}")

    return all_results