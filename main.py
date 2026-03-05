from scraper.glints import scrape_glints
from scraper.glints_detail import scrape_glints_detail
import json

data = scrape_glints(keyword="Data Analyst", max_jobs=3)

with open("glints_results.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=4, ensure_ascii=False)

print("\nSelesai! Data disimpan di 'glints_results.json'")