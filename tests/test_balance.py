import random
import unittest
from collections import Counter

from core.balance import balance_sources


def batch(site, size):
    return [{"site": site, "id": index} for index in range(size)]


class BalanceSourcesTest(unittest.TestCase):
    def test_keeps_every_job_exactly_once(self):
        batches = [batch("a", 50), batch("b", 7), batch("c", 1)]

        balanced = balance_sources(batches, random.Random(1))

        self.assertEqual(len(balanced), 58)
        self.assertEqual(
            Counter((job["site"], job["id"]) for job in balanced),
            Counter((job["site"], job["id"]) for jobs in batches for job in jobs),
        )

    def test_each_round_has_one_job_from_every_site(self):
        balanced = balance_sources([batch("a", 5), batch("b", 5), batch("c", 5)], random.Random(2))

        for start in range(0, 15, 3):
            sites = {job["site"] for job in balanced[start:start + 3]}
            self.assertEqual(sites, {"a", "b", "c"})

    def test_top_of_list_stays_even_when_site_sizes_differ(self):
        balanced = balance_sources([batch("big", 265), batch("mid", 50), batch("small", 10)], random.Random(3))

        counts = Counter(job["site"] for job in balanced[:30])
        self.assertEqual(counts, {"big": 10, "mid": 10, "small": 10})

    def test_order_within_a_site_is_randomised(self):
        balanced = balance_sources([batch("a", 100)], random.Random(4))

        self.assertNotEqual([job["id"] for job in balanced], list(range(100)))

    def test_does_not_change_the_input(self):
        batches = [batch("a", 3), []]

        balance_sources(batches, random.Random(5))

        self.assertEqual(batches, [batch("a", 3), []])

    def test_handles_no_results(self):
        self.assertEqual(balance_sources([]), [])
        self.assertEqual(balance_sources([[], []]), [])


if __name__ == "__main__":
    unittest.main()
