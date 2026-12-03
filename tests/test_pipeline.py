from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from pipeline import connect, ingest, rule_triage, normalise_subject

class PipelineTests(unittest.TestCase):
    def test_security_baseline(self):
        out = rule_triage({"subject": "Unexpected MFA prompt", "message": "It wasn't me, potential account hacked"})
        self.assertEqual(out["category"], "Security")
        self.assertEqual(out["priority"], "high")

    def test_outage_baseline(self):
        out = rule_triage({"subject": "Company-wide network outage", "message": "Everyone cannot connect; production down"})
        self.assertEqual(out["priority"], "critical")

    def test_duplicate_subject(self):
        self.assertEqual(normalise_subject("RE: VPN won't connect"), normalise_subject("VPN won't connect"))

    def test_idempotent_import(self):
        with tempfile.TemporaryDirectory() as td:
            with closing(connect(Path(td) / "db.sqlite")) as conn:
                fixture = Path(__file__).resolve().parent.parent / "sample_tickets.jsonl"
                first = ingest(conn, fixture)
                second = ingest(conn, fixture)
                self.assertEqual(first[0], 5)
                self.assertEqual(second[0], 0)
                self.assertEqual(second[1], 5)
                row = conn.execute("SELECT duplicate_of FROM tickets WHERE id='LAB-005'").fetchone()
                self.assertEqual(row["duplicate_of"], "LAB-001")

if __name__ == "__main__": unittest.main()
