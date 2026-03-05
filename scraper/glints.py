import random
import time
import json
from playwright.sync_api import sync_playwright


def human_delay(min_sec=3, max_sec=7):
    delay = random.uniform(min_sec, max_sec)
    print(f"--- Menunggu {delay:.2f} detik ---")
    time.sleep(delay)


def scrape_glints(keyword="software engineer", max_jobs=5):
    all_results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"]
        )

        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
        )

        page = context.new_page()

        search_url = f"https://glints.com/id/opportunities/jobs/explore?keyword={keyword}"

        print(f"Mencari: {keyword}")
        page.goto(search_url, wait_until="networkidle")

        page.wait_for_selector("h2 a")

        job_elements = page.query_selector_all("h2 a")
        job_urls = [
            f"https://glints.com{el.get_attribute('href')}"
            for el in job_elements
            if el.get_attribute("href")
        ]

        print(f"Ditemukan {len(job_urls)} jobs")

        for i, url in enumerate(job_urls[:max_jobs]):

            print(f"\n[{i+1}/{max_jobs}] Scraping {url}")

            page.goto(url, wait_until="domcontentloaded")


            title = "N/A"
            if page.locator("h1").count() > 0:
                title = page.locator("h1").first.inner_text()

            company = "N/A"
            company_locator = page.locator("a[href*='/companies/']")
            if company_locator.count() > 0:
                company = company_locator.first.inner_text()

            location = "N/A"

            overview_items = page.locator("div[class*='JobOverView'] p")

            for j in range(overview_items.count()):
                text = overview_items.nth(j).inner_text()

                if "Indonesia" in text or "Jakarta" in text or "Remote" in text:
                    location = text
                    break

            skills = []

            skill_tags = page.locator("p.Skillssc__TagName-sc-1h7ic4i-8")

            for j in range(skill_tags.count()):
                skill = skill_tags.nth(j).inner_text().strip()
                if skill:
                    skills.append(skill)

            requirements = []

            req_tags = page.locator(
                "div.JobRequirementssc__TagsWrapper-sc-15g5po6-2 div.TagStyle__TagContentWrapper-sc-r1wv7a-1"
            )

            for j in range(req_tags.count()):
                req = req_tags.nth(j).inner_text().strip()
                if req:
                    requirements.append(req)

            job_data = {
                "title": title,
                "company": company,
                "location": location,
                "skills": skills,
                "requirements": requirements,
                "link": url,
                "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }

            print(job_data)

            all_results.append(job_data)

            human_delay(4, 8)

        browser.close()

    return all_results