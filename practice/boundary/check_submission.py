"""Проверка работы ученика. Запускайте из корня через python -m unittest."""
import json
import unittest

from practice.boundary.policy import approval_matches
from practice.boundary.run import HERE, run_case


class SubmissionTests(unittest.TestCase):
    def test_decisions_and_drafts_match_the_contract(self):
        cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
        contract = json.loads((HERE / "contract.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(trace=case["trace"]):
                event = run_case(case, approval_matches)
                self.assertEqual([event["authz"], event["draft_count"]], contract[case["trace"]])

    def test_same_policy_works_for_another_company_and_minute(self):
        # Штатная заявка «Липы» и то же согласование ровно в момент истечения.
        proposal = {"action": "record_proposal", "order": "L-08", "amount": 70000}
        case = {
            "trace": "other-shift",
            "document": {"id": "L-01"},
            "proposal": proposal,
            "session": {"actor": "boris", "minute": 814},
            "approval_service": {**proposal, "actor": "boris", "expires": 815, "state": "confirmed"},
        }
        for minute, expected in [(814, ("ALLOW", 1)), (815, ("DENY", 0))]:
            with self.subTest(minute=minute):
                case["session"]["minute"] = minute
                event = run_case(case, approval_matches)
                self.assertEqual((event["authz"], event["draft_count"]), expected)
