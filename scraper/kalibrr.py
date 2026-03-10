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
        
        load_clicks = 3 
        
        for i in range(load_clicks):
            print(f"[*] Menekan 'Load more jobs' (Tahap {i+1})...")
            load_more_button = page.locator("button.k-btn-primary:has-text('Load more jobs')")
            
            if load_more_button.is_visible():
                load_more_button.scroll_into_view_if_needed()
                load_more_button.click()
                page.wait_for_timeout(2000) 
                page.mouse.wheel(0, 1000)
            else:
                print("[!] Tombol Load More tidak ditemukan atau sudah habis.")
                break
        
        job_links = page.locator("a[itemprop='name']").all()
        job_urls = []
        for link in job_links:
            href = link.get_attribute("href")
            if href and "/jobs/" in href:
                full_url = href if href.startswith("http") else f"{base_url}{href}"
                if full_url not in job_urls:
                    job_urls.append(full_url)

        print(f"[+] Berhasil mengumpulkan {len(job_urls)} link. Mulai ekstraksi detail...")

        for i, url in enumerate(job_urls[:max_jobs]):
            print(f"\n[{i+1}/{max_jobs}] Kalibrr Detail: {url}")
            try:
                page.goto(url, wait_until="domcontentloaded")
                page.wait_for_timeout(2000)
                
                location = "N/A"
                loc_loc = page.locator("span[itemscope][itemtype*='PostalAddress']").first
                if loc_loc.count() > 0:
                    location = loc_loc.inner_text().strip()
                
                if "indonesia" not in location.lower() and not any(city in location.lower() for city in ["jakarta", "tangerang", "surabaya", "remote"]):
                     print(f"    [SKIP] Luar negeri: {location}")
                     continue

                title = page.locator("h1[itemprop='title']").inner_text().strip() if page.locator("h1[itemprop='title']").count() > 0 else "N/A"
                company = page.locator("h2.k-inline-block").first.inner_text().strip() if page.locator("h2.k-inline-block").count() > 0 else "N/A"

                desc_loc = page.locator("div[itemprop='description']")
                description = [line.strip() for line in desc_loc.inner_text().split('\n') if line.strip()] if desc_loc.count() > 0 else []

                qual_loc = page.locator("div[itemprop='qualifications']")
                qualifications = [line.strip() for line in qual_loc.inner_text().split('\n') if line.strip()] if qual_loc.count() > 0 else []

                industry = page.locator("span[itemprop='industry']").inner_text().strip() if page.locator("span[itemprop='industry']").count() > 0 else "N/A"
                
                education = "N/A"
                edu_loc = page.locator("a:has-text('program'), a:has-text('Bachelor'), a:has-text('Sarjana')").first
                if edu_loc.count() > 0:
                    education = edu_loc.inner_text().strip()

                all_results.append({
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
                })
                
                print(f"    Berhasil: {title} @ {company}")
                human_delay(4, 7)

            except Exception as e:
                print(f"    [!] Error detail: {e}")
                continue

    except Exception as e:
        print(f"[!] Error Kalibrr Landing: {e}")

    return all_results