import copy
import json
import unittest
from pathlib import Path
from unittest.mock import Mock

from verify import check_depth, check_images, compare

HERE = Path(__file__).resolve().parent


class Recorded(unittest.TestCase):
    def setUp(self):
        self.result = json.loads((HERE / "local-result.json").read_bytes())
        self.cases = self.result["images"]["cases"]
        self.rows = self.cases[0]["actual"]
        self.reference = self.cases[0]["expected"]

    def test_all_rankings(self):
        self.assertEqual(len(self.cases), 24)
        self.assertEqual(len({(r["q"], r["collection"]) for r in self.cases}), 24)
        self.assertEqual(self.result["images"]["signed_out_http_status"], 401)
        for item in self.cases:
            self.assertEqual(
                compare(item["actual"], item["expected"]), item["max_error"]
            )
            if item["collection"] == "absent":
                self.assertEqual(item["actual"], [])
            if item["collection"] is None:
                self.assertEqual(
                    item["actual"][0]["id"],
                    item["target_in_full_corpus"] or "corgi.jpg",
                )

    def test_depth(self):
        recordings = self.result["depth"]

        def fake(route, data, *, guest=False):
            self.assertFalse(guest)
            if route == "depth/put":
                return
            self.assertEqual(route, "depth/topk")
            if data.get("filter") == {"collection": "green"}:
                return recordings["database_filter"]
            return next(
                row["raw"]
                for row in recordings["client_filter"]
                if row["k"] == data["k"]
            )

        self.assertEqual(check_depth(fake), recordings)
        self.assertEqual(
            [len(x["kept"]) for x in recordings["client_filter"]], [0, 1, 2, 3]
        )

    def test_duplicate_or_missing_inputs(self):
        with self.assertRaises(ValueError):
            check_images(
                Mock(), {"images": [{"id": "cats.jpg"}] * 5, "queries": []}, []
            )

    def test_missing_row(self):
        with self.assertRaises(ValueError):
            compare(self.rows[:-1], self.reference)

    def test_extra_row_when_no_matches(self):
        with self.assertRaises(ValueError):
            compare(self.rows[:1], [])

    def test_changed_order(self):
        with self.assertRaises(ValueError):
            compare(self.rows[::-1], self.reference)

    def test_bad_scores(self):
        for score in [-0.5, float("nan"), float("inf")]:
            rows = copy.deepcopy(self.rows)
            rows[0]["score"] = score
            with self.assertRaises(ValueError):
                compare(rows, self.reference)


if __name__ == "__main__":
    unittest.main()
