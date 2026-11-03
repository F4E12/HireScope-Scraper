"""
Blibli Careers Scraper Module
-----------------------------
Modul ini menangani ekstraksi data dari portal karir resmi Blibli (PT Global Digital Niaga Tbk).
Strategi:
1. Optimasi Bandwidth: Memblokir pemuatan gambar dan font untuk mempercepat waktu render.
2. SVG Path Analysis: Mengidentifikasi metadata (Lokasi, Tipe Kerja) dengan mencocokkan atribut 'd' pada elemen SVG.
3. Fallback Extraction: Menggunakan logika selektor ganda untuk mengambil kualifikasi pekerjaan jika struktur HTML berubah.

"""

import random
import time
from playwright.sync_api import Page

from core.job_cache import NO_CACHE, card_key
from core.waits import wait_for_content

def human_delay(min_sec=2, max_sec=5):
    """
    Memberikan jeda waktu acak untuk mensimulasikan aktivitas browsing manusia.
    """
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_blibli(page: Page, max_jobs=5, cache=NO_CACHE):
    """
    Fungsi utama untuk mengambil lowongan kerja IT dari portal karir Blibli.

    Args:
        page (Page): Instance halaman Playwright.
        max_jobs (int): Batas maksimal lowongan yang ingin diambil.

    Returns:
        list[dict]: List berisi data lowongan terstruktur hasil scraping.
    """
    all_results = []
    base_url = "https://careers.blibli.com"
    # Filter URL langsung mengarah ke departemen Teknologi dan IT
    target_url = f"{base_url}/jobs?companyCodes=GDN&departments=Technology,Odoo+(Sub-Unit+2),IT+Audit+(Unit),Sales+Analytics+(Unit)"

    print(f"[*] Membuka Karir Blibli: {target_url}")
    
    try:
        # --- 1. OPTIMASI REQUEST ---
        # Gambar dan font sudah diblokir untuk semua situs di core/browser.py

        # --- 2. NAVIGASI ---
        page.goto(target_url, wait_until="domcontentloaded", timeout=60000)
        
        # Menunggu container utama muncul dan melakukan scroll untuk trigger lazy loading
        page.wait_for_selector(".job__card", timeout=20000)
        page.mouse.wheel(0, 1000)
        page.wait_for_timeout(1000)
        
        cards_count = page.locator(".job__card").count()
        print(f"[+] Terdeteksi {cards_count} lowongan. Memproses maksimal {max_jobs} data...")

        # --- 3. EKSTRAKSI DATA ---
        for i in range(min(cards_count, max_jobs)):
            try:
                # Mengambil referensi card dan judul awal
                current_card = page.locator(".job__card").nth(i)
                card_title = current_card.locator(".job__title").inner_text().strip()
                
                print(f"\n[{i+1}] Memproses Detail: {card_title}")

                key = card_key("blibli", current_card.inner_text())
                cached = cache.get(key)
                if cached:
                    all_results.append(cached)
                    print("    Dari cache")
                    continue
                
                # Masuk ke halaman detail lowongan
                current_card.click()
                page.wait_for_selector(".job-detail__content", timeout=15000)
                wait_for_content(page, ".job-detail__infos .custom-chip", timeout_ms=3000)

                # --- EKSTRAKSI METADATA (LOKASI, TIPE, PENGALAMAN) ---
                location = None
                job_type = "N/A"
                experience = "N/A"
                
                # Definisi path SVG unik untuk ikon lokasi (digunakan sebagai penanda field)
                loc_svg_path = "M12 2C7.31 2 3.5 5.81 3.5 10.5C3.5 17 11 22 12 22C13 22 20.5 17 20.5 10.5C20.5 5.81 16.69 2 12 2ZM12 13.52C10.07 13.52 8.5 11.95 8.5 10.02C8.5 8.09 10.07 6.52 12 6.52C13.93 6.52 15.5 8.09 15.5 10.02C15.5 11.95 13.93 13.52 12 13.52Z"
                
                # Parsing elemen 'chip' untuk membedakan kategori info
                chips = page.locator(".job-detail__infos .custom-chip").all()
                for chip in chips:
                    svg_path = chip.locator("svg path").first
                    if svg_path.count() > 0:
                        d_attr = svg_path.get_attribute("d")
                        text = chip.inner_text().strip()
                        
                        # Identifikasi field berdasarkan koordinat path SVG atau keyword teks
                        if d_attr == loc_svg_path:
                            location = text
                        elif "years" in text.lower() or "level" in text.lower():
                            experience = text
                        elif any(t in text.lower() for t in ["permanent", "internship", "contract"]):
                            job_type = text

                # --- EKSTRAKSI SYARAT (REQUIREMENTS) ---
                detail_container = page.locator(".job-detail__content")
                # Mencoba mengambil list di bawah judul 'Qualifications' atau 'Requirements'
                req_items = detail_container.locator("h3:has-text('Qualifications') + ul li, h3:has-text('Requirements') + ul li").all_inner_texts()
                
                if not req_items:
                    # Fallback: Ambil semua list di dalam deskripsi jika tidak ditemukan header yang spesifik
                    req_items = detail_container.locator(".job-detail__description ul li").all_inner_texts()
                
                # Membersihkan teks dan menghapus duplikat
                requirements = list(dict.fromkeys([r.strip() for r in req_items if r.strip()]))

                # Menyusun data ke dalam dictionary gabungan
                job_data = {
                    "title": card_title,
                    "company": "PT Global Digital Niaga Tbk (Blibli)",
                    "job_type": job_type,
                    "experience_level": experience,
                    "requirements": requirements,
                    "link": page.url,
                    "source": "Blibli",
                    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                }

                if location and "unknown" not in location.lower():
                    job_data["location"] = location

                all_results.append(job_data)
                cache.put(key, job_data)
                print(f"    [OK] Berhasil mengambil data.")

                # Navigasi kembali ke daftar lowongan
                page.go_back(wait_until="domcontentloaded")
                wait_for_content(page, ".job__card", timeout_ms=10000)
                human_delay()

            except Exception as e:
                print(f"    [!] Gagal pada card ke-{i+1}: {str(e)[:50]}")
                # Proteksi: Jika terjadi error saat di halaman detail, paksa kembali ke list
                if "/jobs/detail/" in page.url:
                    page.goto(target_url, wait_until="domcontentloaded")
                continue

    except Exception as e:
        print(f"[!] Error Fatal Blibli: {e}")

    return all_results