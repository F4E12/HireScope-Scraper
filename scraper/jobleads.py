"""
JobLeads Scraper Module
-----------------------
Modul ini menangani ekstraksi data dari JobLeads. 
Strategi: Menggunakan 'Preview Panel' (mengklik daftar lowongan di kiri 
dan mengambil detail yang muncul di panel kanan) untuk efisiensi navigasi.

"""

import random
import time
from playwright.sync_api import Page

def human_delay(min_sec=1, max_sec=3):
    """
    Menghasilkan jeda waktu acak untuk meniru perilaku manusia.
    Jeda di JobLeads dibuat lebih singkat karena interaksi panel lebih cepat 
    daripada loading halaman penuh.
    """
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_jobleads(page: Page, max_jobs=10):
    """
    Fungsi utama untuk scraping JobLeads.
    
    Args:
        page (Page): Objek browser page dari Playwright.
        max_jobs (int): Batas maksimal jumlah lowongan yang diambil.
        
    Returns:
        list[dict]: Daftar pekerjaan dengan detail title, company, salary, dll.
    """
    all_results = []
    base_url = "https://www.jobleads.com"
    page_num = 1

    while len(all_results) < max_jobs:
        # Navigasi ke halaman pencarian Computer Science
        target_url = f"{base_url}/id/jobs/computer-science-jobs?page={page_num}"
        print(f"[*] Membuka JobLeads Page {page_num}: {target_url}")

        try:
            page.goto(target_url, wait_until="networkidle")

            # Menunggu hingga kartu lowongan muncul di DOM
            page.wait_for_selector("[data-testid^='seo-search-list-job-card-']", timeout=15000)

            job_cards = page.locator("[data-testid^='seo-search-list-job-card-']").all()

            if len(job_cards) == 0:
                break

            print(f"[+] Ditemukan {len(job_cards)} card di halaman {page_num}")

            for card in job_cards:

                if len(all_results) >= max_jobs:
                    break

                try:
                    print(f"[{len(all_results)+1}/{max_jobs}] Mengambil data dari panel preview...")

                    # Interaksi: Klik card untuk memicu munculnya preview panel
                    card.scroll_into_view_if_needed()
                    card.click()

                    page.wait_for_timeout(1500)

                    # Selektor utama untuk panel detail di sisi kanan
                    preview_panel = page.locator("[data-testid='job-preview-card']")

                    # Ekstraksi informasi dasar
                    title = preview_panel.locator("h5").first.inner_text().strip()
                    company = preview_panel.locator(".jlui-text-body-3").first.inner_text().strip()

                    # Inisialisasi variabel metadata dengan default "N/A"
                    salary = "N/A"
                    location = "N/A"
                    work_setting = "N/A"
                    job_type = "N/A"

                    # Ekstraksi data dari elemen 'chips' (label kecil)
                    chips = preview_panel.locator("[data-testid^='job-card-chip-']").all()

                    for chip in chips:
                        testid = chip.get_attribute("data-testid")
                        text = chip.inner_text().strip()

                        if "salary" in testid:
                            salary = text
                        elif "location" in testid:
                            location = text
                        elif "contract-type" in testid:
                            job_type = text
                        elif "work-setting" in testid:
                            work_setting = text

                    # Mengambil ringkasan pekerjaan jika tersedia
                    summary = ""
                    if preview_panel.locator("[data-testid='job-card-summary']").count() > 0:
                        summary = preview_panel.locator("[data-testid='job-card-summary'] p").first.inner_text().strip()

                    # Helper function internal untuk mengekstrak list (ul/li)
                    def get_list_preview(testid):
                        items = preview_panel.locator(f"[data-testid='{testid}'] ul li").all_inner_texts()
                        return [it.strip() for it in items if it.strip()]

                    qualifications = get_list_preview("job-card-qualifications")
                    responsibilities = get_list_preview("job-card-responsibilities")

                    # Helper function internal untuk mengekstrak chips kategori
                    def get_chips_preview(testid):
                        items = preview_panel.locator(f"[data-testid='{testid}'] + div [data-testid='job-card-chip']").all_inner_texts()
                        return [it.strip() for it in items if it.strip()]

                    skills = get_chips_preview("job-card-skills")
                    tools = get_chips_preview("job-card-tools")
                    education = get_chips_preview("job-card-education")

                    # Mengambil link asli lowongan dari card
                    job_link = card.locator("a[data-testid='search-job-card-link']").get_attribute("href")
                    full_url = f"{base_url}{job_link}" if job_link and not job_link.startswith("http") else job_link

                    # Menyusun data ke dalam dictionary gabungan
                    all_results.append({
                        "title": title,
                        "company": company,
                        "location": location + "-" + work_setting,
                        "salary": salary,
                        "job_type": job_type,
                        "summary": summary,
                        "qualifications": qualifications,
                        "responsibilities": responsibilities,
                        "skills": skills,
                        "tools": tools,
                        "education": education,
                        "link": full_url,
                        "source": "JobLeads",
                        "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                    })

                    print(f"    Berhasil mengambil: {title}")

                    human_delay()

                except Exception as inner_e:
                    print(f"    [!] Gagal pada card: {inner_e}")
                    continue
            
            # Pindah ke halaman berikutnya (Pagination)
            page_num += 1
            human_delay()

        except Exception as e:
            print(f"[!] Error Fatal JobLeads: {e}")
            break

    return all_results