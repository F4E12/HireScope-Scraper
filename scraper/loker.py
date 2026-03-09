import random
import time
from playwright.sync_api import Page

def human_delay(min_sec=2, max_sec=5):
    """Memberikan jeda untuk menghormati server Loker.id."""
    time.sleep(random.uniform(min_sec, max_sec))

def scrape_loker(page: Page, max_jobs=5):
    all_results = []
    base_url = "https://www.loker.id"
    # URL kategori IT sesuai permintaan Anda
    start_url = f"{base_url}/lowongan-kerja/information-technology"

    print(f"[*] Membuka Loker.id IT: {start_url}")
    
    try:
        # 1. Navigasi ke halaman list
        page.goto(start_url, wait_until="networkidle")
        
        # Ambil link detail job dari elemen article
        job_links = page.locator("article.card h3").locator("xpath=./parent::a").all()
        job_urls = []
        for link in job_links:
            href = link.get_attribute("href")
            if href:
                full_url = href if href.startswith("http") else f"{base_url}{href}"
                if full_url not in job_urls:
                    job_urls.append(full_url)

        print(f"[+] Ditemukan {len(job_urls)} lowongan. Mulai ekstraksi detail...")

        for i, url in enumerate(job_urls[:max_jobs]):
            print(f"\n[{i+1}/{max_jobs}] Loker.id Detail: {url}")
            try:
                page.goto(url, wait_until="domcontentloaded")
                page.wait_for_timeout(2000)

                # --- FUNGSI PEMBERSIH DATA GRID (MENGHILANGKAN \n) ---
                # Loker.id menyimpan info dalam grid yang memiliki label font-bold
                info_grid = page.locator("div.grid-cols-2, div.grid-cols-1.gap-y-3")

                def get_grid_value(label_text):
                    # Mencari container yang memiliki label teks tertentu (misal: 'Lokasi')
                    container = info_grid.locator(f"div:has(div.font-bold:has-text('{label_text}'))").first
                    
                    if container.count() > 0:
                        # Ambil teks mentah (contoh: "Lokasi\nJakarta Utara")
                        full_text = container.inner_text()
                        
                        # Pecah berdasarkan baris baru dan ambil bagian isinya saja
                        parts = [p.strip() for p in full_text.split('\n') if p.strip()]
                        
                        # Jika ada lebih dari 1 bagian, berarti parts[-1] adalah nilainya
                        if len(parts) > 1:
                            return parts[-1] 
                        return parts[0] if parts else "N/A"
                    return "N/A"

                # Ekstraksi data menggunakan fungsi pembersih
                location = get_grid_value("Lokasi")
                job_type = get_grid_value("Tipe Pekerjaan")
                education = get_grid_value("Pendidikan")
                salary = get_grid_value("Gaji")

                # --- EKSTRAKSI DATA DETAIL LAINNYA ---
                
                # Judul & Perusahaan
                title = page.locator("h1.title").first.inner_text().strip() if page.locator("h1.title").count() > 0 else "N/A"
                
                company = "N/A"
                company_loc = page.locator("a[href*='/profile/'] span").first
                if company_loc.count() > 0:
                    company = company_loc.inner_text().strip()

                # Deskripsi & Requirements (Mengambil dari class prose)
                sections = page.locator("div.prose").all_inner_texts()
                
                description = [s.strip() for s in sections[0].split('\n') if s.strip()] if len(sections) > 0 else []
                responsibilities = [s.strip() for s in sections[1].split('\n') if s.strip()] if len(sections) > 1 else []
                requirements = [s.strip() for s in sections[2].split('\n') if s.strip()] if len(sections) > 2 else []

                # Keahlian (Skills)
                skills = []
                skill_header = page.locator("h2:has-text('Keahlian yang dibutuhkan')").first
                if skill_header.count() > 0:
                    # Ambil teks dari badge yang berada setelah header Keahlian
                    skill_container = page.locator("h2:has-text('Keahlian') + div")
                    skills = [s.strip() for s in skill_container.locator(".badge, .badge-small").all_inner_texts() if s.strip()]

                all_results.append({
                    "title": title,
                    "company": company,
                    "location": location,
                    "salary": salary,
                    "job_type": job_type,
                    "education": education,
                    "skills": list(set(skills)),
                    "responsibilities": responsibilities,
                    "requirements": requirements,
                    "description": description,
                    "link": url,
                    "source": "Loker.id",
                    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                })
                
                print(f"    OK: {title} @ {company}")
                human_delay()

            except Exception as e:
                print(f"    [!] Gagal pada detail: {e}")
                continue

    except Exception as e:
        print(f"[!] Error Loker.id Landing: {e}")

    return all_results