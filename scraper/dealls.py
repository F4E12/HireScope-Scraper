import random
import time
from playwright.sync_api import Page

def human_delay(min_sec=3, max_sec=6):
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_dealls(page: Page, keyword="Software developer", max_jobs=5):
    all_results = []
    base_url = "https://dealls.com"
    search_url = f"{base_url}/?loker=it-and-software-engineering"

    print(f"[*] Membuka Dealls Search: {search_url}")

    try:
        page.goto(search_url, wait_until="networkidle")
        page.wait_for_timeout(3000)

        job_selector = "a[data-index][href*='/loker/']:not([href*='/applied']):not([href*='/saved'])"

        job_urls = set()

        while len(job_urls) < max_jobs:

            page.wait_for_selector(job_selector, timeout=15000)

            job_elements = page.locator(job_selector).all()

            for el in job_elements:
                href = el.get_attribute("href")
                if href:
                    full_url = href if href.startswith("http") else f"{base_url}{href}"
                    if "~" in full_url:
                        job_urls.add(full_url)

            if len(job_urls) >= max_jobs:
                break

            load_more = page.locator("button:has(span:has-text('Lebih Banyak'))")

            if load_more.count() > 0:
                load_more.first.scroll_into_view_if_needed()
                page.wait_for_timeout(1000)
                load_more.first.click(force=True)
                page.wait_for_timeout(3000)
                human_delay(2,4)
            else:
                break

        job_urls = list(job_urls)[:max_jobs]

        print(f"[+] Berhasil mengumpulkan {len(job_urls)} link lowongan")

        for i, url in enumerate(job_urls):

            print(f"\n[{i+1}/{len(job_urls)}] Dealls Detail: {url}")

            try:
                page.goto(url, wait_until="domcontentloaded")
                page.wait_for_timeout(3000)

                header = page.locator("#job-header")

                title = header.locator("h1").first.inner_text().strip() if header.locator("h1").count() > 0 else "N/A"
                company = header.locator("h2").first.inner_text().replace("•", "").strip() if header.locator("h2").count() > 0 else "N/A"

                location = "N/A"
                salary = "N/A"
                job_type = "N/A"

                meta_texts = header.locator("div.flex.items-center, li.flex.items-center").all_inner_texts()

                for text in meta_texts:
                    t = text.strip()

                    if any(loc in t for loc in ["Surabaya","Jakarta","Bandung","Remote","On-site","Hybrid"]):
                        location = t

                    elif "Rp" in t:
                        salary = t

                    elif any(jt in t for jt in ["Full-Time","Contract","Internship","Part-Time"]):
                        job_type = t

                def get_section_list(header_text):
                    section = page.locator(f"div:has(h3:has-text('{header_text}'))").last
                    if section.count() > 0:
                        items = section.locator("li").all_inner_texts()
                        return [item.strip() for item in items if item.strip()]
                    return []

                description = get_section_list("Job Description")
                requirements = get_section_list("Requirements")

                all_results.append({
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
                })

                print(f"OK: {title} @ {company}")
                human_delay(3,5)

            except Exception as e:
                print(f"[!] Gagal memproses detail: {str(e)[:100]}")
                continue

    except Exception as e:
        print(f"[!] Error Fatal Dealls: {e}")

    return all_results