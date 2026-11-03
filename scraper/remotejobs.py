import random
import time
from playwright.sync_api import Page

from core.job_cache import NO_CACHE

def human_delay(min_sec=2, max_sec=4):
    """Jeda simulasi manusia."""
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_remotejobs(page: Page, max_jobs=20, cache=NO_CACHE):
    all_results = []
    base_url = "https://www.remotejobs.io"
    # URL target dengan kategori yang sudah ditentukan
    current_url = f"{base_url}/search?joblocations=Work%20From%20Anywhere&categories=Data%20Analyst&categories=Cybersecurity&categories=Data%20Science&categories=Developer&categories=IT&categories=UI%20%26%20UX"

    print(f"[*] Membuka RemoteJobs Master: {current_url}")
    
    try:
        # Gunakan domcontentloaded agar tidak timeout karena aset tracker/iklan
        page.goto(current_url, wait_until="domcontentloaded")
        
        while len(all_results) < max_jobs:
            # Gunakan filter :visible untuk menghindari card duplikat dari versi mobile/hidden
            card_selector = "div:has(a[id^='job-card-title-']):visible"
            
            try:
                page.wait_for_selector(card_selector, timeout=10000)
            except:
                print("[!] Tidak ada card yang terlihat di halaman ini.")
                break
                
            cards = page.locator(card_selector).all()
            print(f"[*] Menemukan {len(cards)} card visual. Memproses...")

            for card in cards:
                if len(all_results) >= max_jobs:
                    break
                
                try:
                    # Ambil elemen judul untuk mendapatkan ID unik card ini
                    title_elem = card.locator("a[id^='job-card-title-']").first
                    job_id = title_elem.get_attribute("id").replace("job-card-title-", "")
                    
                    title = title_elem.inner_text().strip()
                    href = title_elem.get_attribute("href")
                    full_link = f"{base_url}{href}" if href.startswith("/") else href

                    # Deduplikasi link
                    if any(job['link'] == full_link for job in all_results):
                        continue

                    # --- PERBAIKAN PENGAMBILAN TAGS ---
                    # Kita gunakan job_id yang spesifik agar Playwright tidak mengambil tag milik card lain
                    # Selector: li yang ID-nya mengandung job_id card ini
                    tag_selector = f"li[id*='{job_id}']"
                    tags_list = card.locator(tag_selector).all_inner_texts()
                    
                    # Bersihkan dan hapus duplikat dalam list
                    tags = list(dict.fromkeys([t.strip() for t in tags_list if t.strip()]))

                    # Ambil Deskripsi
                    desc_elem = card.locator(f"#job-card-desc-{job_id}").first
                    description = desc_elem.inner_text().strip() if desc_elem.count() > 0 else "N/A"

                    all_results.append({
                        "title": title,
                        "company": "N/S (RemoteJobs Index)",
                        "location": "Work from Anywhere (Remote)",
                        "description_summary": description,
                        "tags": tags,
                        "link": full_link,
                        "source": "RemoteJobs.io",
                        "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                    })
                    print(f"    [+] Berhasil: {title}")

                except Exception as e:
                    print(f"    [!] Skip card karena error: {e}")
                    continue

            # --- PAGINATION LOGIC ---
            if len(all_results) < max_jobs:
                # Mencari tombol halaman berikutnya yang memiliki rel='next'
                next_page_btn = page.locator("a[rel='next']").first
                
                if next_page_btn.count() > 0:
                    next_url = next_page_btn.get_attribute("href")
                    # Pastikan URL valid
                    if next_url:
                        full_next_url = f"{base_url}{next_url}" if next_url.startswith("/") else next_url
                        print(f"[*] Berpindah ke halaman berikutnya: {full_next_url}")
                        page.goto(full_next_url, wait_until="domcontentloaded")
                        human_delay(2, 4)
                    else:
                        break
                else:
                    print("[!] Selesai: Tidak ada halaman berikutnya.")
                    break
            else:
                break

    except Exception as e:
        print(f"[!] Error Fatal RemoteJobs: {e}")

    return all_results