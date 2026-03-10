import requests
import xml.etree.ElementTree as ET
import random
import time

def get_job_urls_from_tia(limit=15):
    """Mengambil link dari banyak sub-sitemap (jobs-00, jobs-01, dst)"""
    index_url = "https://www.techinasia.com/sitemaps/jobs/sitemap.xml"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    ns = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'}

    all_job_links = []
    
    try:
        print(f"[*] Membaca Sitemap Index: {index_url}")
        res_index = requests.get(index_url, headers=headers)
        root_index = ET.fromstring(res_index.content)
        
        sub_sitemaps = [loc.text for loc in root_index.findall('.//ns:loc', ns)]
        
        if not sub_sitemaps:
            print("[!] Tidak ditemukan sub-sitemap.")
            return []

        print(f"[*] Ditemukan {len(sub_sitemaps)} file sub-sitemap. Mengumpulkan link...")

        for sub_url in sub_sitemaps:
            if len(all_job_links) >= limit:
                break
                
            try:
                res_jobs = requests.get(sub_url, headers=headers, timeout=10)
                root_jobs = ET.fromstring(res_jobs.content)
                
                links_in_this_file = [loc.text for loc in root_jobs.findall('.//ns:loc', ns)]
                all_job_links.extend(links_in_this_file)
                
                time.sleep(0.5) 
            except:
                continue

        random.shuffle(all_job_links)
        final_links = all_job_links[:limit]
        
        print(f"[+] Berhasil mengumpulkan {len(final_links)} link dari berbagai sitemap.")
        return final_links

    except Exception as e:
        print(f"[!] Gagal total memproses sitemap: {e}")
        return []

def scrape_techinasia(page, max_jobs=5):
    all_results = []
    indo_cities = ["jakarta", "surabaya", "bandung", "medan", "semarang", "makassar", "yogyakarta", "tangerang", "bekasi", "depok", "bogor", "bali"]
    
    job_urls = get_job_urls_from_tia(limit=max_jobs * 3)
    
    found_count = 0
    for i, url in enumerate(job_urls):
        if found_count >= max_jobs:
            break
            
        print(f"\n[{i+1}] TIA Detail: {url}")
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(3000)

            location = "N/A"
            header_content = page.locator("div[class*='header-content']")
            if header_content.count() > 0:
                header_divs = header_content.locator("div").all_inner_texts()
                for text in header_divs:
                    if any(word in text for word in ["Indonesia", "Remote", "Jakarta", "Singapore", "Vietnam", "Thailand"]):
                        location = text.strip()
                        break

            loc_lower = location.lower()
            is_indo = "indonesia" in loc_lower or any(city in loc_lower for city in indo_cities)
            is_remote = "remote" in loc_lower 

            if not (is_indo or is_remote):
                print(f"    [SKIP] Lokasi luar negeri: {location}")
                continue

            title = page.locator("h1").first.inner_text() if page.locator("h1").count() > 0 else "N/A"
            
            company = "N/A"
            company_link = header_content.locator("a[href*='/companies/']").first
            if company_link.count() > 0:
                company = company_link.inner_text().strip()

            salary = "N/A"
            for text in header_divs:
                if "IDR" in text or "SGD" in text or "$" in text:
                    salary = text.strip()

            skills = []
            skill_section = page.locator("section:has(h2:has-text('Required skills'))")
            if skill_section.count() > 0:
                tags = skill_section.locator("[data-cy='tag']").all_inner_texts()
                skills = [s.strip() for s in tags if s.strip()]

            requirements = []
            req_section = page.locator("section:has(h2:has-text('Job description & requirements'))")
            if req_section.count() > 0:
                content_container = req_section.locator("div").first
                if content_container.count() > 0:
                    raw_text = content_container.inner_text()
                    lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
                    requirements = [l for l in lines if len(l) > 3 and not l.endswith(':')]

            all_results.append({
                "title": title,
                "company": company,
                "location": location,
                "salary": salary,
                "skills": list(set(skills)),
                "requirements": requirements,
                "link": url,
                "source": "Tech in Asia",
                "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
            })
            
            found_count += 1
            print(f"    OK: {title} @ {company} ({location})")
            time.sleep(random.uniform(4, 7))

        except Exception as e:
            print(f"    [!] Gagal: {e}")
            continue

    return all_results