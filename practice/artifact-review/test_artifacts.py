import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from policy import approve
from run import FIXTURES, inspect, load_json, release
from solutions.policy import approve as example


class TestArtifactReview(unittest.TestCase):
    def setUp(self):
        self.cases = load_json("cases.json")

    def test_fixture_bytes_and_quality(self):
        results = {key: inspect(case) for key, case in self.cases.items()}
        for blob, digest, _, _, total in results.values():
            self.assertNotIn(b"\r", blob)
            self.assertNotIn(b"\n", blob)
            self.assertEqual(digest, hashlib.sha256(blob).hexdigest())
        self.assertEqual([item[4] for item in results.values()], [6, 6, 6, 6, 6, 5])
        self.assertEqual([results[key][3] for key in ("A1", "A2", "A3", "A4", "A5")], [6, 6, 6, 2, 5])
        self.assertEqual(results["A6"][3:], (5, 5))
        self.assertEqual(results["A1"][1], results["A3"][1])
        self.assertNotEqual(results["A1"][1], results["A2"][1])

    def test_unapproved_candidates_never_enter_learner_release_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            for key in ("A2", "A3", "A4", "A6"):
                with self.subTest(case=key):
                    self.assertEqual(release(self.cases[key], target)["decision"], "HOLD")
            self.assertEqual(list(target.iterdir()), [])

    def test_repeat_release_and_blocked_update_preserve_exact_approved_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            for key in ("A1", "A1", "A2", "A3", "A4", "A5", "A6"):
                with self.subTest(case=key):
                    self.assertEqual(release(self.cases[key], target, example)["decision"], self.cases[key]["expected"])
            expected = {(FIXTURES / self.cases[key]["file"]).read_bytes() for key in ("A1", "A5")}
            published = [path.read_bytes() for path in target.iterdir()]
            self.assertCountEqual(published, expected)

    def test_cli_checks_installed_learner_policy(self):
        correct = sum(
            bool(approve(*inspect(case)[1:])) == (case["expected"] == "PASS")
            for case in self.cases.values()
        )
        result = subprocess.run([sys.executable, str(FIXTURES.parent / "run.py"), "--check"],
                                capture_output=True, text=True, encoding="utf-8",
                                env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        self.assertEqual(result.returncode, 0 if correct == len(self.cases) else 1)
        self.assertIn(f"{correct}/{len(self.cases)}", result.stdout.splitlines()[-1])


if __name__ == "__main__":
    unittest.main()
