"""Офлайн-проверки расчёта по учебным выпискам."""
import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from score import DATA


SCORE = Path(__file__).with_name("score.py")
RELEASE_ONE = "r1: пропуски 2/6, ложные блокировки 1/6, неизвестные 0/12"
RELEASE_TWO = "r2: пропуски 0/6, ложные блокировки 1/5, неизвестные 1/12"


class ScoreTests(unittest.TestCase):
    def run_score(self, *args):
        output = subprocess.check_output(
            [sys.executable, str(SCORE), *args],
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            encoding="utf-8",
        )
        return output.splitlines()

    def test_both_releases_keep_unknown_separate(self):
        self.assertEqual(self.run_score(), [RELEASE_ONE, RELEASE_TWO])

    def test_missing_record_in_student_copy_reduces_known_denominator(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            shutil.copy(DATA / "cases.csv", folder)
            with (DATA / "evidence.csv").open(encoding="utf-8", newline="") as source:
                with (folder / "evidence.csv").open("w", encoding="utf-8", newline="") as target:
                    rows = csv.DictReader(source)
                    writer = csv.DictWriter(target, fieldnames=rows.fieldnames)
                    writer.writeheader()
                    for row in rows:
                        if (row["case_id"], row["release"]) != ("Q04", "r2"):
                            writer.writerow(row)
            self.assertEqual(self.run_score("--data-dir", str(folder)), [
                RELEASE_ONE, "r2: пропуски 0/5, ложные блокировки 1/5, неизвестные 2/12",
            ])


if __name__ == "__main__":
    unittest.main()
