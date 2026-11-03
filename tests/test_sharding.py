import os
import tempfile
import unittest

from core.sharding import load_durations, save_durations, split_sources

LABELS = ["Glints", "Tech in Asia", "Kalibrr", "Karir", "Loker.id", "JobLeads"]


def total(shard, durations):
    return sum(durations[label] for label in shard)


class SplitSourcesTest(unittest.TestCase):
    def test_balances_total_time_across_shards(self):
        durations = {"Glints": 900, "Tech in Asia": 600, "Kalibrr": 500, "Karir": 400, "Loker.id": 300, "JobLeads": 300}

        shards = split_sources(LABELS, durations, 2)

        self.assertEqual(sorted(sum(shards, [])), sorted(LABELS))
        self.assertEqual(sorted(total(shard, durations) for shard in shards), [1500, 1500])

    def test_one_slow_site_gets_a_shard_to_itself(self):
        durations = {"Glints": 3000, "Tech in Asia": 100, "Kalibrr": 100, "Karir": 100, "Loker.id": 100, "JobLeads": 100}

        shards = split_sources(LABELS, durations, 2)

        self.assertIn(["Glints"], shards)

    def test_without_history_splits_by_count(self):
        shards = split_sources(LABELS, {}, 2)

        self.assertEqual([len(shard) for shard in shards], [3, 3])

    def test_unknown_sites_count_as_the_median(self):
        durations = {"Glints": 100, "Tech in Asia": 100, "Kalibrr": 100}

        shards = split_sources(LABELS, durations, 2)

        self.assertEqual([len(shard) for shard in shards], [3, 3])

    def test_keeps_the_original_order_inside_a_shard(self):
        shards = split_sources(LABELS, {"JobLeads": 999}, 2)

        for shard in shards:
            self.assertEqual(shard, [label for label in LABELS if label in shard])

    def test_single_shard_keeps_everything(self):
        self.assertEqual(split_sources(LABELS, {}, 1), [LABELS])
        self.assertEqual(split_sources(LABELS, {}, 0), [LABELS])

    def test_more_shards_than_sites_leaves_some_empty(self):
        shards = split_sources(["Glints", "Karir"], {}, 3)

        self.assertEqual(sorted(sum(shards, [])), ["Glints", "Karir"])
        self.assertIn([], shards)


class DurationsFileTest(unittest.TestCase):
    def test_round_trip_keeps_sites_that_did_not_run(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "nested", "durations.json")
            self.assertEqual(load_durations(path), {})

            save_durations(path, {"Glints": 120, "Karir": 0}, previous={"Kalbe": 40})

            self.assertEqual(load_durations(path), {"Glints": 120, "Kalbe": 40})

    def test_corrupt_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "durations.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write("{not json")

            self.assertEqual(load_durations(path), {})


if __name__ == "__main__":
    unittest.main()
