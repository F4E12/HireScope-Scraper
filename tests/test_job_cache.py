import os
import tempfile
import unittest

from core.browser import should_block
from core.job_cache import DAY, NO_CACHE, JobCache, cache_path, card_key, clean_url


class Clock:
    def __init__(self, now=1_000_000_000):
        self.now = now

    def __call__(self):
        return self.now


class JobCacheTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "cache", "glints.json")
        self.clock = Clock()

    def tearDown(self):
        self.dir.cleanup()

    def cache(self):
        return JobCache(self.path, max_age_days=7, forget_after_days=30, clock=self.clock)

    def test_reuses_details_across_runs_with_a_fresh_timestamp(self):
        first = self.cache()
        self.assertIsNone(first.get("https://x/1"))
        first.put("https://x/1", {"title": "Go Engineer", "scraped_at": "2026-01-01 00:00:00"})
        first.save()

        self.clock.now += DAY
        second = self.cache()
        job = second.get("https://x/1")

        self.assertEqual(job["title"], "Go Engineer")
        self.assertNotEqual(job["scraped_at"], "2026-01-01 00:00:00")
        self.assertEqual((second.hits, second.misses), (1, 0))

    def test_returned_jobs_are_copies(self):
        cache = self.cache()
        cache.put("k", {"skills": ["Go"]})
        cache.get("k")["skills"].append("Rust")
        self.assertEqual(cache.get("k")["skills"], ["Go"])

    def test_details_older_than_the_limit_are_scraped_again(self):
        cache = self.cache()
        cache.put("k", {"title": "Old"})
        self.clock.now += 8 * DAY
        self.assertIsNone(cache.get("k"))

    def test_postings_not_seen_for_a_month_are_dropped(self):
        cache = self.cache()
        cache.put("gone", {"title": "Gone"})
        cache.put("kept", {"title": "Kept"})
        self.clock.now += 6 * DAY
        cache.get("kept")  # still listed, so it stays
        self.clock.now += 25 * DAY
        cache.save()

        self.assertEqual(set(self.cache().entries), {"kept"})

    def test_remembers_skipped_postings(self):
        cache = self.cache()
        cache.skip("https://x/abroad")
        self.assertTrue(cache.is_skipped("https://x/abroad"))
        self.assertIsNone(cache.get("https://x/abroad"))
        self.assertFalse(cache.is_skipped("https://x/other"))

    def test_corrupt_file_starts_empty(self):
        os.makedirs(os.path.dirname(self.path))
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{oops")
        self.assertEqual(self.cache().entries, {})

    def test_missing_keys_are_ignored(self):
        cache = self.cache()
        cache.put(None, {"title": "x"})
        self.assertIsNone(cache.get(None))
        self.assertEqual(cache.entries, {})

    def test_same_job_matches_despite_changing_tracking_parameters(self):
        cache = self.cache()
        cache.put("https://glints.com/id/opportunities/jobs/a-b?utm_referrer=explore&traceInfo=111", {"title": "A"})
        self.assertEqual(cache.get("https://glints.com/id/opportunities/jobs/a-b?utm_referrer=explore&traceInfo=222")["title"], "A")

    def test_no_cache_never_reuses(self):
        NO_CACHE.put("k", {"title": "x"})
        self.assertIsNone(NO_CACHE.get("k"))
        self.assertFalse(NO_CACHE.is_skipped("k"))


class HelpersTest(unittest.TestCase):
    def test_card_key_ignores_spacing_and_case(self):
        self.assertEqual(card_key("karir", " Backend  Engineer\nPT Maju "), "karir:backend engineer pt maju")
        self.assertIsNone(card_key("karir", "  "))

    def test_clean_url_drops_only_tracking_parameters(self):
        self.assertEqual(clean_url("https://glints.com/jobs/1?utm_referrer=explore&traceInfo=abc#top"), "https://glints.com/jobs/1")
        self.assertEqual(clean_url("https://karir.com/search?jobFunction=92&utm_source=x"), "https://karir.com/search?jobFunction=92")
        self.assertEqual(clean_url("https://dealls.com/loker/dev~abc"), "https://dealls.com/loker/dev~abc")
        self.assertEqual(clean_url("karir:backend engineer"), "karir:backend engineer")
        self.assertIsNone(clean_url(None))

    def test_cache_file_per_site(self):
        self.assertEqual(cache_path("data/cache", "Tech in Asia"), os.path.join("data/cache", "tech-in-asia.json"))
        self.assertEqual(cache_path("data/cache", "Loker.id"), os.path.join("data/cache", "loker-id.json"))

    def test_blocks_assets_and_trackers_but_not_pages_or_styles(self):
        self.assertTrue(should_block("https://glints.com/logo.png"))
        self.assertTrue(should_block("https://cdn.x.com/photo.JPG?w=200"))
        self.assertTrue(should_block("https://fonts.gstatic.com/s/inter.woff2"))
        self.assertTrue(should_block("https://www.googletagmanager.com/gtm.js?id=1"))
        self.assertTrue(should_block("https://static.hotjar.com/c/hotjar.js"))
        self.assertFalse(should_block("https://glints.com/id/opportunities/jobs/1"))
        self.assertFalse(should_block("https://glints.com/app.css"))
        self.assertFalse(should_block("https://api.glints.com/jobs?page=2"))
        self.assertFalse(should_block("https://dealls.com/loker/png-designer~pt-a"))
        self.assertFalse(should_block("https://example.com/?next=https://google-analytics.com/x"))


if __name__ == "__main__":
    unittest.main()
