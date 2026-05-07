from playwright.sync_api import sync_playwright

def start_browser():

    p = sync_playwright().start()

    browser = p.chromium.launch(
        headless=True,
        args=["--disable-blink-features=AutomationControlled", 
              '--no-sandbox', 
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage']
    )

    context = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    )

    page = context.new_page()

    return p, browser, page