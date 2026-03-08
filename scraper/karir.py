import random
import time

def human_delay(min_sec=2, max_sec=5):
    """Menghormati Crawl-delay: 1 dari robots.txt Karir.com"""
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_karir(page, max_jobs=5):
    all_results = []
    # URL pencarian fungsi IT (94) sesuai permintaan Anda
    search_url = "https://karir.com/search-lowongan?jobFunction=94"

    print(f"[*] Membuka Karir.com: {search_url}")
    
    try:
        page.goto(search_url, wait_until="networkidle")
        
        # Cari semua card lowongan di sisi kiri
        # Menggunakan selektor container yang Anda berikan
        job_cards = page.locator("div.jsx-2466079428.container").all()
        
        print(f"[+] Ditemukan {len(job_cards)} lowongan di list. Mulai proses klik detail...")

        for i in range(min(len(job_cards), max_jobs)):
            card = job_cards[i]
            
            try:
                # 1. Klik card untuk memunculkan detail di kanan
                card.click()
                print(f"    [{i+1}/{max_jobs}] Mengklik card...")
                
                # Tunggu panel detail (job-header-wrapper) memuat konten
                page.wait_for_selector("#job-header-wrapper", timeout=5000)
                # Beri waktu render sedikit
                page.wait_for_timeout(1500)

                # --- EKSTRAKSI DARI PANEL DETAIL (SISI KANAN) ---
                detail_panel = page.locator("#job-header-wrapper")

                # Judul & Perusahaan
                title = detail_panel.locator("p[type='Heading4']").first.inner_text()
                company = detail_panel.locator("p[type='Body2']").first.inner_text()

                # Lokasi (Biasanya item kedua setelah titik pemisah)
                location = "N/A"
                meta_info = detail_panel.locator("p[type='Body2']").all_inner_texts()
                if len(meta_info) > 2:
                    location = meta_info[2]

                # Gaji
                salary = detail_panel.locator("p:has-text('Gaji')").inner_text() if detail_panel.locator("p:has-text('Gaji')").count() > 0 else "N/A"

                # Deskripsi Pekerjaan (Menu-0)
                description = []
                desc_container = detail_panel.locator("#menu-0 p.css-9wm0ee")
                if desc_container.count() > 0:
                    description = [t.strip() for t in desc_container.locator("p").all_inner_texts() if t.strip()]

                # Persyaratan (Menu-1)
                requirements = []
                req_container = detail_panel.locator("#menu-1 p.css-duzejt")
                if req_container.count() > 0:
                    requirements = [t.strip() for t in req_container.locator("p").all_inner_texts() if t.strip()]

                # Skill yang Dibutuhkan (Menu-2)
                skills = []
                skill_container = detail_panel.locator("#menu-2 div.jsx-2783256794")
                if skill_container.count() > 0:
                    # Ambil teks dari badge skill jika ada
                    skills = skill_container.locator("span, p").all_inner_texts()

                all_results.append({
                    "title": title,
                    "company": company,
                    "location": location,
                    "salary": salary,
                    "skills": list(set([s.strip() for s in skills if s.strip()])),
                    "requirements": requirements,
                    "description": description,
                    "source": "Karir.com",
                    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                })
                
                print(f"    OK: {title} @ {company}")
                
                # Jeda sesuai robots.txt (Crawl-delay: 1)
                human_delay(2, 4)

            except Exception as e:
                print(f"    [!] Error saat klik/ekstrak detail ke-{i+1}: {e}")
                continue

    except Exception as e:
        print(f"[!] Error Karir.com Landing: {e}")

    return all_results