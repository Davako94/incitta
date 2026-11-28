import json
import re
import unittest
from pathlib import Path

import incitta


class GruppoModelTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(incitta.BASE)
        self.comuni = json.loads((self.root / "comuni.json").read_text(encoding="utf-8"))["comuni"]
        self.categories = json.loads((self.root / "dati/gruppo/categorie.json").read_text(encoding="utf-8"))
        self.examples = json.loads((self.root / "dati/gruppo/esempi.json").read_text(encoding="utf-8"))
        self.model = json.loads((self.root / "dati/gruppo/modello-dati.json").read_text(encoding="utf-8"))

    def test_stable_categories_and_distinct_moderation_states(self):
        self.assertEqual(len(self.categories), 9)
        self.assertEqual(len({item["id"] for item in self.categories}), 9)
        self.assertEqual(
            {"pending", "approved", "rejected", "changes_requested"},
            set(re.search(r"pending\|approved\|rejected\|changes_requested", self.model["tables"]["group_reports"]["fields"]["moderation_status"]).group().split("|")),
        )
        operational = self.model["tables"]["group_reports"]["fields"]["operational_status"]
        self.assertEqual(set(re.search(r"active\|resolved\|archived", operational).group().split("|")), {"active", "resolved", "archived"})
        self.assertIn("group_moderation_decisions", self.model["tables"])

    def test_examples_are_marked_and_match_territorial_istat_registry(self):
        codes = {c["istat_code"] for c in self.comuni}
        self.assertTrue(self.examples)
        for report in self.examples:
            self.assertTrue(report["is_demo"])
            self.assertEqual(report["moderation_status"], "approved")
            self.assertIn(report["municipality_istat_code"], codes)
            self.assertIn(report["operational_status"], {"active", "resolved", "archived"})

    def test_public_sample_feed_is_bounded_to_active_approved_examples(self):
        feed = incitta.dati_gruppo(self.comuni)
        self.assertTrue(feed["is_demo"])
        self.assertEqual(len(feed["municipalities"]), 136)
        self.assertEqual(len(feed["reports"]), len(self.examples))
        self.assertTrue(all(r["moderation_status"] == "approved" for r in feed["reports"]))
        self.assertEqual(len({c["istat_code"] for c in feed["municipalities"]}), 136)

    def test_submission_does_not_offer_moderation_fields(self):
        fields = self.model["tables"]["group_reports"]["submission_allowlist"]
        for forbidden in ("moderation_status", "operational_status", "author_user_id", "important"):
            self.assertNotIn(forbidden, fields)
        self.assertIn("pending", self.model["workflow"][0]["to"])
        self.assertIn("public_group_reports", self.model["public_view"]["name"])
        self.assertIn("moderation_status = 'approved'", self.model["public_view"]["predicate"])


if __name__ == "__main__":
    unittest.main()
