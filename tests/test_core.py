import json
import tempfile
import unittest
from pathlib import Path

from jsample.core import (
    SampleConfig,
    format_report,
    iter_records,
    sample_file,
    split_rows,
    write_jsonl,
)


def dump_rows(path, rows):
    with Path(path).open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")


class IterRecordsTest(unittest.TestCase):
    def test_skips_malformed_and_non_object_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.jsonl"
            path.write_text('{"a": 1}\nnot json\n\n[1, 2]\n{"a": 2}\n', encoding="utf-8")
            records = list(iter_records(path))
            self.assertEqual([rec for _, rec in records if rec is not None], [{"a": 1}, {"a": 2}])
            self.assertEqual(sum(1 for _, rec in records if rec is None), 2)


class SampleFileTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "rows.jsonl"
        dump_rows(self.path, [{"id": i, "label": "odd" if i % 2 else "even"} for i in range(200)])

    def test_same_seed_returns_same_rows(self):
        first = sample_file(self.path, SampleConfig(n=25, seed=7))
        second = sample_file(self.path, SampleConfig(n=25, seed=7))
        self.assertEqual(first.rows, second.rows)
        self.assertEqual(first.kept, 25)

    def test_different_seed_changes_rows(self):
        first = sample_file(self.path, SampleConfig(n=25, seed=7))
        other = sample_file(self.path, SampleConfig(n=25, seed=8))
        self.assertNotEqual(first.rows, other.rows)

    def test_zero_sample_still_counts_rows(self):
        result = sample_file(self.path, SampleConfig(n=0, seed=1))
        self.assertEqual(result.kept, 0)
        self.assertEqual(result.seen, 200)

    def test_balance_covers_every_kept_row(self):
        result = sample_file(self.path, SampleConfig(n=40, seed=3))
        balance = result.balance("label")
        self.assertEqual(sum(balance.values()), result.kept)
        self.assertEqual(set(balance), {"even", "odd"})


class SplitRowsTest(unittest.TestCase):
    def test_split_sizes_follow_ratio(self):
        rows = [{"id": i} for i in range(100)]
        train, val = split_rows(rows, 0.25, 11)
        self.assertEqual(len(train), 75)
        self.assertEqual(len(val), 25)
        self.assertEqual(sorted(r["id"] for r in train + val), list(range(100)))


class WriteJsonlTest(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nested" / "out.jsonl"
            write_jsonl(target, [{"b": 2, "a": 1}])
            self.assertEqual(target.read_text(encoding="utf-8"), '{"a": 1, "b": 2}\n')


class FormatReportTest(unittest.TestCase):
    def test_report_lists_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rows.jsonl"
            dump_rows(path, [{"label": "a"}, {"label": "a"}, {"label": "b"}])
            config = SampleConfig(n=10, seed=1)
            result = sample_file(path, config)
            report = format_report(result, config)
            self.assertIn("kept: 3", report)
            self.assertIn("a: 2 (66.7%)", report)
