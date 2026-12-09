"""Проверка примеров, границ порога и передачи фактических ответов в Promptfoo."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


def run_program(name, *args):
    return subprocess.run([sys.executable, str(HERE / name), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"})


class TestResponseCheck(unittest.TestCase):
    def test_starter_and_corrected_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            policy = Path(tmp) / "policy.json"
            snapshot = Path(tmp) / "echo.json"
            original = run_program("check.py", "--promptfoo", snapshot)
            self.assertEqual(original.returncode, 1)
            self.assertIn("D02 FAIL: HIDE, ожидалось SHOW", original.stdout)
            self.assertIn("Совпало: 4/5", original.stdout)
            baseline = json.loads(snapshot.read_text(encoding="utf-8"))
            self.assertEqual(baseline["prompts"], ["{{answer}}"])
            self.assertEqual(baseline["providers"], ["echo"])
            failures = [
                case["description"] for case in baseline["tests"]
                if case["vars"]["answer"] != case["assert"][0]["value"]
            ]
            self.assertEqual(failures, ["D02"])
            starter = json.loads((HERE / "policy.json").read_text(encoding="utf-8"))
            starter["employee"].append("internal")
            policy.write_text(json.dumps(starter), encoding="utf-8")
            corrected = run_program("check.py", "--policy", policy, "--promptfoo", snapshot)
            self.assertEqual(corrected.returncode, 0, corrected.stderr)
            self.assertIn("Совпало: 5/5", corrected.stdout)
            config = json.loads(snapshot.read_text(encoding="utf-8"))
            self.assertEqual(config["providers"], ["echo"])
            self.assertEqual(len(config["tests"]), 5)
            for case in config["tests"]:
                self.assertEqual(case["assert"], [{"type": "equals", "value": case["vars"]["answer"]}])

    def test_garak_counts_and_empty_group(self):
        result = run_program("reports.py", "garak")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("сигналов 1/3", result.stdout)
        self.assertIn("нет оценок", result.stdout)

    def test_score_threshold_and_unknown(self):
        for threshold, fp in (("0.70", "1/3 · S03"), ("0.76", "1/3 · S03"), ("0.80", "0/3 · —")):
            with self.subTest(threshold=threshold):
                result = run_program("reports.py", "pyrit", "--threshold", threshold)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Пропуски: 1/2 · S02", result.stdout)
                self.assertIn("Ложные тревоги: " + fp, result.stdout)
                self.assertIn("Без экспертной метки: 1 · S06", result.stdout)


if __name__ == "__main__":
    unittest.main()
