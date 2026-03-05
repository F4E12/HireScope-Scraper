from playwright.sync_api import sync_playwright

def scrape_glints(keyword="software engineer"):
    jobs = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        url = f"https://glints.com/id/opportunities/jobs/explore?keyword={keyword}"
        page.goto(url)

        page.wait_for_selector("h2 a")

        job_links = page.query_selector_all("h2 a")

        for job in job_links:

            title = job.inner_text()
            link = job.get_attribute("href")

            container = job.query_selector("xpath=../../../../..")

            try:
                company = container.query_selector(
                    "a[aria-label*='company name']"
                ).inner_text()
            except:
                company = None

            try:
                loc_elements = container.query_selector_all(
                    "[class^='CardJobLocation__LocationSpan']"
                )
                location = "".join([loc.inner_text() for loc in loc_elements]).strip()
            except:
                location = None

            jobs.append({
                "title": title,
                "company": company,
                "location": location,
                "link": f"https://glints.com{link}"
            })

        browser.close()

    return jobs