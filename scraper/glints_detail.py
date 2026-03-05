from playwright.sync_api import sync_playwright


def scrape_glints_detail(url):

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        page.goto(url)
        page.wait_for_load_state("networkidle")

        requirements = []

        req_elements = page.query_selector_all(
            "div.Opportunitysc__JobRequirementsContainer-sc-gb4ubh-8 p"
        )

        for el in req_elements:
            text = el.inner_text().strip()
            if text:
                requirements.append(text)

        skills = []

        skill_elements = page.query_selector_all(
            "div.Opportunitysc__SkillsContainer-sc-gb4ubh-9 p"
        )

        for el in skill_elements:
            text = el.inner_text().strip()
            if text:
                skills.append(text)

        benefits = []

        benefit_elements = page.query_selector_all(
            "div.Opportunitysc__BenefitsContainer-sc-gb4ubh-10 p"
        )

        for el in benefit_elements:
            text = el.inner_text().strip()
            if text:
                benefits.append(text)

        browser.close()

    return {
        "requirements": requirements,
        "skills": skills,
        "benefits": benefits,
    }