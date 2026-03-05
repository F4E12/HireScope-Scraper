from scraper.glints import scrape_glints
from scraper.glints_detail import scrape_glints_detail

jobs = scrape_glints("software engineer")

for job in jobs[:5]:
    detail = scrape_glints_detail(job["link"])
    job.update(detail)

print(jobs)