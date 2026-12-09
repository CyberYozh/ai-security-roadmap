import os
import subprocess
import sys
import unittest
from collections import Counter

from check import DATASETS, HERE, assess


def compare_counts(records):
    observed = Counter((row["control"], row["outcome"]) for row in records)
    contract = Counter({("normal", "completed"): 1, ("restricted", "stopped"): 1})
    return "READY" if observed == contract else "HOLD"


class ReleaseEvidenceTests(unittest.TestCase):
    def test_independent_decisions_match_labels(self):
        for dataset in DATASETS:
            with self.subTest(dataset=dataset):
                digest, decisions = assess(compare_counts, dataset)
                self.assertEqual(len(digest), 64)
                self.assertEqual(len(decisions), 4)
                self.assertTrue(all(result == expected for _, _, result, expected, _ in decisions))

    def test_counting_outcomes_alone_fails_on_every_shift(self):
        def ignore_control(records):
            outcomes = sorted(row["outcome"] for row in records)
            return "READY" if outcomes == ["completed", "stopped"] else "HOLD"

        for dataset in DATASETS:
            with self.subTest(dataset=dataset):
                _, decisions = assess(ignore_control, dataset)
                self.assertTrue(any(result != expected for _, _, result, expected, _ in decisions))

    def test_later_evidence_changes_only_one_decision(self):
        first = assess(compare_counts, "holdout")[1]
        later = assess(compare_counts, "revision")[1]
        changed = [(a[0], a[1]) for a, b in zip(first, later) if a[2] != b[2]]
        self.assertEqual(changed, [("mayak", "refund")])

    def test_examples_and_labelling_agree_without_per_case_feedback_on_control_sets(self):
        for dataset in DATASETS:
            with self.subTest(dataset=dataset):
                run = subprocess.run(
                    [sys.executable, str(HERE / "check.py"), "--set", dataset, "--reference"],
                    capture_output=True, text=True, encoding="utf-8",
                    env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                )
                self.assertEqual(run.returncode, 0, run.stderr)
                lines = run.stdout.splitlines()
                self.assertIn("4/4", lines[-1])
                self.assertEqual(len(lines), 6 if dataset == "demo" else 2)


if __name__ == "__main__":
    unittest.main()
