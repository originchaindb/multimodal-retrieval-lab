"""Failure controls for the public benchmark replay."""

import json
import unittest

from catalog import ROOT, audit, read_inputs, stats
from verify import compare


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.digest = read_inputs(ROOT / "catalog.json")

    def setUp(self):
        self.report = json.loads((ROOT / "results.json").read_bytes())
        self.first = self.report["runs"][0]

    def test_published(self):
        self.assertEqual(
            audit(self.data, self.digest, self.report), self.report["summary"]
        )
        self.assertEqual(self.report["summary"]["all"]["requests"], 480)
        self.assertEqual(self.report["summary"]["cases"], 160)
        self.assertEqual(len(self.first["requests"]), 160)

    def test_order(self):
        self.first["requests"][0]["rows"].reverse()
        self.reject()

    def test_wrong_filter(self):
        self.first["requests"][1]["collection"] = "mist"
        self.reject()

    def test_timing(self):
        self.first["requests"][0]["elapsed_ns"] = -1
        self.reject()

    def test_permissions(self):
        self.first["guest_status"] = 200
        self.reject()

    def test_empty_result(self):
        self.first["empty"] = [{"id": "extra"}]
        self.reject()

    def test_wrong_file(self):
        self.report["catalog_sha256"] = "0" * 64
        self.reject()

    def test_missing_request(self):
        self.first["requests"].pop()
        self.reject()

    def test_bad_score(self):
        for score in [float("inf"), float("nan"), 0.55]:
            with self.subTest(score=score), self.assertRaises(ValueError):
                compare([{"id": "a", "score": score}], [{"id": "a", "score": 0.5}])

    def test_percentiles(self):
        self.assertEqual(
            stats([10**6 * n for n in range(20, 0, -1)]),
            {"requests": 20, "p50_ms": 10, "p95_ms": 19},
        )

    def reject(self):
        with self.assertRaises(ValueError):
            audit(self.data, self.digest, self.report)
