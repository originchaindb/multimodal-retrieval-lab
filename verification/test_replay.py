import json
import unittest
from pathlib import Path

from replay import reconcile, verify_depth


class Reconstruction(unittest.TestCase):
    def setUp(self):
        folder = Path(__file__).resolve().parent
        self.scores = json.loads((folder.parent / "six.json").read_bytes())
        self.report = json.loads((folder / "local-result.json").read_bytes())
        self.cases = self.report["images"]["cases"]

    def test_complete(self):
        self.assertLess(reconcile(self.scores, self.report), 1e-6)
        verify_depth(self.report)

    def test_missing_prompt(self):
        self.cases.pop()
        with self.assertRaises(ValueError):
            reconcile(self.scores, self.report)

    def test_duplicate(self):
        self.cases[-1] = self.cases[1]
        with self.assertRaises(ValueError):
            reconcile(self.scores, self.report)

    def test_copied_expected_answer_cannot_hide_row_loss(self):
        case = self.cases[0]
        case["actual"] = case["expected"] = []
        with self.assertRaises(ValueError):
            reconcile(self.scores, self.report)

    def test_wrong_collection(self):
        self.cases[1]["actual"] = self.cases[2]["actual"]
        with self.assertRaises(ValueError):
            reconcile(self.scores, self.report)

    def test_wrong_depth(self):
        self.report["depth"]["client_filter"][0]["kept"] = ["img-8"]
        with self.assertRaises(ValueError):
            verify_depth(self.report)
