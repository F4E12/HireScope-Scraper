import os
import re

from playwright.sync_api import sync_playwright

# Asset dan skrip pelacak yang tidak dibutuhkan untuk membaca teks lowongan.
# Memblokirnya membuat halaman lebih cepat siap dan menghemat memori. CSS
# tetap dimuat karena beberapa selektor bergantung pada elemen yang terlihat.
#
# Rute hanya cocok dengan URL ini, jadi request lain tidak lewat Python sama
# sekali: lebih cepat, dan tidak ada handler yang menggantung saat browser
# ditutup.
BLOCKED_URL = re.compile(
    r"\.(png|jpe?g|gif|webp|avif|ico|svg|woff2?|ttf|otf|eot|mp4|webm|mp3)(\?|#|$)"
    r"|^https?://[^/]*("
    r"google-analytics\.com|googletagmanager\.com|doubleclick\.net|googlesyndication\.com"
    r"|facebook\.net|connect\.facebook\.com|hotjar\.com|clarity\.ms|segment\.(io|com)"
    r"|mixpanel\.com|amplitude\.com|analytics\.tiktok\.com|criteo\.(com|net)|adsrvr\.org|bat\.bing\.com"
    r")(:\d+)?/",
    re.IGNORECASE,
)


def should_block(url):
    return bool(BLOCKED_URL.search(url))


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

    if os.getenv("SCRAPER_BLOCK_ASSETS", "1") != "0":
        context.route(BLOCKED_URL, lambda route: route.abort())

    page = context.new_page()

    return p, browser, page
