import json
import tempfile
import unittest
from pathlib import Path

from tools.signoff_audit import audit, markdown


class SignoffAuditTests(unittest.TestCase):
    def test_real_checkout_is_blocked_by_explicit_missing_stages(self):
        root = Path(__file__).resolve().parents[1]
        report = audit(root)
        self.assertEqual(report["overall"], "blocked")
        statuses = {record["stage"]: record["status"] for record in report["records"]}
        self.assertEqual(statuses["spec"], "passed")
        self.assertEqual(statuses["rtl_functional"], "passed")
        self.assertEqual(statuses["lvs"], "passed")
        self.assertEqual(statuses["pvt_sta"], "missing")
        self.assertEqual(statuses["dft"], "missing")
        self.assertEqual(statuses["tapeout"], "blocked")

    def test_missing_checkout_never_gets_inferred_as_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            report = audit(Path(directory))
            self.assertEqual(report["overall"], "blocked")
            self.assertTrue(all(record["status"] in {"missing", "blocked", "partial"} for record in report["records"]))
            self.assertIn("signoff status", markdown(report))

    def test_json_is_serializable(self):
        report = audit(Path(__file__).resolve().parents[1])
        json.dumps(report, ensure_ascii=False)


if __name__ == "__main__":
    unittest.main()
