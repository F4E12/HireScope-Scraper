import random
import time
from playwright.sync_api import Page

def human_delay(min_sec=2, max_sec=5):
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_karir(page: Page, max_jobs=5):
    all_results = []
    job_functions = [91, 92, 93, 94]

    for jf in job_functions:
        search_url = f"https://karir.com/search-lowongan?jobFunction={jf}"
        print(f"[*] Membuka Karir.com: {search_url}")

        try:
            page.goto(search_url, wait_until="networkidle")
            page.wait_for_timeout(2000)

            while True:
                job_card_selector = "div[class*='container']:has(div[class*='info-company-stack'])"
                total_available = page.locator(job_card_selector).count()
                limit = min(total_available, max_jobs)

                print(f"[+] Ditemukan {total_available} lowongan. Memproses {limit} data...")

                for i in range(limit):
                    current_card = page.locator(job_card_selector).nth(i)

                    try:
                        current_card.scroll_into_view_if_needed()
                        page.wait_for_timeout(500)

                        current_card.click(timeout=10000)

                        page.wait_for_selector("#job-header-wrapper", timeout=10000)
                        page.wait_for_timeout(1000)

                        detail_panel = page.locator("#job-header-wrapper")

                        title = detail_panel.locator("p[type='Heading4']").first.inner_text() if detail_panel.locator("p[type='Heading4']").count() > 0 else "N/A"
                        company = detail_panel.locator("p[type='Body2']").first.inner_text() if detail_panel.locator("p[type='Body2']").count() > 0 else "N/A"

                        location = "N/A"
                        meta_info = detail_panel.locator("p[type='Body2']").all_inner_texts()
                        if len(meta_info) >= 3:
                            location = meta_info[2]

                        description = []
                        desc_p = detail_panel.locator("#menu-0 p.css-9wm0ee").locator("p").all_inner_texts()
                        description = [t.strip() for t in desc_p if t.strip()]

                        requirements = []
                        req_p = detail_panel.locator("#menu-1 p.css-duzejt").locator("p").all_inner_texts()
                        requirements = [t.strip() for t in req_p if t.strip()]

                        skills = []
                        skill_container = detail_panel.locator("#menu-2 div[class*='jsx-']")
                        if skill_container.count() > 0:
                            skills = [s.strip() for s in skill_container.locator("span, p").all_inner_texts() if s.strip()]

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

                        human_delay(2, 4)

                    except:
                        continue

                active_page = page.locator("div.pagination div[aria-current='true']")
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