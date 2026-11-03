# Multi-Platform Job Scraper (Playwright)

Sistem _automated web scraping_ yang dirancang untuk mengumpulkan data lowongan kerja dari berbagai platform populer di Indonesia secara efisien. Menggunakan **Playwright** untuk menangani rendering JavaScript dan bypass konten dinamis.

## 🚀 Platform yang Didukung

Proyek ini memiliki modul khusus untuk setiap platform:

- **Tech in Asia** (`scraper/techinasia.py`) - Menggunakan kombinasi Sitemap XML & DOM.
- **Kalibrr** (`scraper/kalibrr.py`)
- **Karir.com** (`scraper/karir.py`)
- **Loker.id** (`scraper/loker.py`)
- **Dealls** (`scraper/dealls.py`)
- **JobLeads** (`scraper/jobleads.py`)

## 🛠️ Persyaratan Sistem

1. **Python 3.8+**
2. **Pip** (Python Package Installer)

## 📦 Instalasi

1. **Clone Repositori**

    ```bash
    git clone [https://github.com/F4E12/HireScope-Scraper.git](https://github.com/F4E12/HireScope-Scraper.git)
    cd HireScope-Scraper
    ```

    Install Library Utama

    ```bash

    pip install -r requirements.txt
    ```

    Install Browser Engine
    Playwright membutuhkan browser Chromium untuk berjalan:

    ```bash

    playwright install chromium
    ```

### 📂 Struktur Proyek

```Plaintext

.
├── core/
│ └── browser.py # Inisialisasi & konfigurasi Playwright
├── scraper/
│ ├── **init**.py # Menjadikan folder sebagai module
│ ├── dealls.py
│ ├── glints.py
│ ├── jobleads.py
│ ├── kalibrr.py
│ ├── karir.py
│ ├── loker.py
│ └── techinasia.py
├── main.py # Entry point utama aplikasi
└── requirements.txt # Daftar dependencies
```

### 📖 Cara Penggunaan

Cukup jalankan perintah berikut untuk mengeksekusi semua scraper yang aktif di main.py:

```Bash

python main.py
```

Konfigurasi

Anda dapat menyesuaikan jumlah data yang diambil dengan mengubah parameter max_jobs pada pemanggilan fungsi di main.py:

```Python

# Contoh modifikasi di main.py

jobs_loker = scrape_loker(page, max_jobs=20)
```

### 🛡️ Mekanisme Anti-Bot

Proyek ini dilengkapi dengan fungsi human_delay() di setiap modul untuk mensimulasikan perilaku pengguna asli dengan:

    Memberikan jeda waktu acak (randomized sleep).

    Simulasi scrolling halaman.

    Menunggu network idle sebelum melakukan ekstraksi.

### 🚀 Optimasi Kecepatan

- **Cache detail lowongan** (`core/job_cache.py`): lowongan yang sudah di-scrape dalam 7 hari terakhir tidak dibuka lagi; detailnya dipakai ulang dengan `scraped_at` baru. Satu file per situs di `data/cache/`. Atur dengan `SCRAPER_CACHE_DAYS`, matikan dengan `SCRAPER_JOB_CACHE=0`.
- **Menunggu elemen, bukan jeda tetap** (`core/waits.py`): halaman detail lanjut begitu elemen yang dibutuhkan muncul. Bila tidak muncul, tetap lanjut setelah batas waktu seperti jeda lama.
- **Memblokir gambar, font, video, dan skrip pelacak** (`core/browser.py`). Matikan dengan `SCRAPER_BLOCK_ASSETS=0` bila sebuah situs bermasalah.
- **Tanpa jeda 10 detik antar situs**: tiap situs adalah server yang berbeda, jadi jeda itu tidak melindungi apa pun.
- `human_delay()` tetap dipertahankan di setiap situs agar tidak diblokir.

### ⚡ Scraping Paralel (Beberapa Container)

`control_server.py` membagi situs ke dirinya sendiri dan ke container worker (`worker_server.py`) yang terdaftar di `SCRAPER_WORKER_URLS`, lalu semuanya berjalan bersamaan, masing-masing dengan browser sendiri. Dengan satu worker, waktu scraping kira-kira menjadi separuh.

- Pembagian situs diseimbangkan menurut lama scraping tiap situs pada run sebelumnya (`data/source_durations.json`). Run pertama membagi menurut jumlah situs.
- Satu situs selalu di-scrape oleh satu container saja, jadi tiap situs tetap hanya melihat satu browser.
- Bila worker mati, sibuk, atau gagal, situsnya di-scrape ulang di container utama sehingga data tetap lengkap.
- Untuk menambah worker, salin service `scraper-worker` di `docker-compose.yml` dengan nama baru dan tambahkan URL-nya ke `SCRAPER_WORKER_URLS` (dipisah koma). Kosongkan variabel itu untuk kembali ke satu container.

### 📊 Output Data

Hasil gabungan di `data/jobs_combined.json` diacak dan dicampur merata per situs (lihat `core/balance.py`), tanpa ada data yang dibuang. Jalankan semua tes dengan `python -m unittest discover -s tests -t .`.

Hasil scraping dikumpulkan dalam bentuk list objek JSON dengan skema (menyesuaikan platform):

    title: Posisi pekerjaan.

    company: Nama perusahaan.

    location: Lokasi (dan tipe kerja seperti Remote/On-site).

    skills: Daftar keahlian yang dibutuhkan.

    link: URL detail lowongan.

    scraped_at: Timestamp waktu pengambilan data.
