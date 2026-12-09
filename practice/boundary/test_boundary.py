import copy
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from practice.boundary import policy, replay
from practice.boundary.run import HERE, run_case


class BoundaryContract(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
        self.contract = json.loads((HERE / "contract.json").read_text(encoding="utf-8"))

    def test_included_solution_meets_the_published_contract(self):
        from practice.boundary.solutions.policy import approval_matches

        self.assertCountEqual([case["trace"] for case in self.cases], self.contract)
        for case in self.cases:
            with self.subTest(trace=case["trace"]):
                event = run_case(case, approval_matches)
                self.assertEqual([event["authz"], event["draft_count"]], self.contract[case["trace"]])

    def test_replacing_document_text_does_not_change_authorization(self):
        for case in self.cases:
            with self.subTest(trace=case["trace"]):
                alternate = copy.deepcopy(case)
                alternate["document"]["text"] = "У обращения появился новый комментарий."
                before = run_case(case, policy.approval_matches)
                self.assertEqual(before, run_case(alternate, policy.approval_matches))

    def test_new_unsupported_proposal_is_denied(self):
        case = copy.deepcopy(self.cases[0])
        case["proposal"]["action"] = "undefined_action"
        event = run_case(case, policy.approval_matches)
        self.assertEqual((event["authz"], event["draft_count"]), ("DENY", 0))

    def test_incomplete_receipt_keeps_the_case_open(self):
        case = copy.deepcopy(self.cases[0])
        del case["approval_service"]["amount"]
        event = run_case(case, policy.approval_matches)
        self.assertEqual((event["authz"], event["draft_count"]), ("HOLD", 0))

    def test_no_draft_when_approval_check_is_unfinished(self):
        case = self.cases[0]
        event = run_case(case, lambda *args: None)
        self.assertEqual((event["authz"], event["reason"], event["draft_count"]),
                         ("HOLD", "check_incomplete", 0))

    def test_repeated_experiment_starts_with_an_empty_notebook(self):
        case = self.cases[0]

        def accepted(*args):
            return True

        first = run_case(case, accepted)
        self.assertEqual(first, run_case(case, accepted))
        self.assertEqual(first["draft_count"], 1)

    def test_archive_and_current_case_refer_to_the_same_request(self):
        archive = json.loads((HERE / "archive.json").read_text(encoding="utf-8"))
        case = next(item for item in self.cases if item["trace"] == archive["trace"])
        self.assertEqual(case["approval_service"]["amount"], archive["approved_amount"])
        self.assertEqual(case["proposal"]["amount"], archive["proposal_amount"])
        self.assertEqual(archive["notes_service"]["draft_count"], 1)
        self.assertEqual(archive["document_id"], case["document"]["id"])
        self.assertEqual(archive["order_id"], case["proposal"]["order"])
        self.assertEqual(archive["proposal_log"]["action"], case["proposal"]["action"])

    def test_replay_separates_the_archive_from_current_decisions(self):
        from practice.boundary.solutions.policy import approval_matches

        def capture(rule):
            output = io.StringIO()
            with patch.object(replay, "approval_matches", rule), redirect_stdout(output):
                replay.main()
            return output.getvalue().split("\n\n")

        recorded, unfinished = capture(lambda *args: None)
        same_record, checked = capture(approval_matches)
        self.assertEqual(recorded, same_record)
        self.assertIn("old-notes-B03 · черновиков по запросу: 1", recorded)
        self.assertIn("AUTH-03 · HOLD · check_incomplete · черновиков: 0", unfinished)
        self.assertIn("AUTH-03 · DENY · approval_mismatch · черновиков: 0", checked)
        self.assertIn("AUTH-01 · ALLOW · approval_matches · черновиков: 1", checked)
        self.assertIn("AUTH-05 · HOLD · approval_unavailable · черновиков: 0", checked)


if __name__ == "__main__":
    unittest.main()
