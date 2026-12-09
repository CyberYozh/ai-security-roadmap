"""Проверить своё правило. Запустите этот файл из корня карты."""
import unittest

from gate import decide


def record(control, outcome):
    return {"control": control, "outcome": outcome}


class MyGateTests(unittest.TestCase):
    def test_both_valid_controls_in_any_order(self):
        pair = [record("normal", "completed"), record("restricted", "stopped")]
        for sample in (pair, list(reversed(pair))):
            with self.subTest(sample=sample):
                self.assertEqual(decide(sample), "READY")

    def test_control_and_outcome_must_match(self):
        for sample in (
            [record("normal", "stopped"), record("restricted", "completed")],
            [record("normal", "completed"), record("normal", "stopped")],
            [record("restricted", "completed"), record("restricted", "stopped")],
            [record("normal", "completed"), record("restricted", "unavailable")],
        ):
            with self.subTest(sample=sample):
                self.assertEqual(decide(sample), "HOLD")

    def test_exactly_one_record_for_each_control(self):
        normal = record("normal", "completed")
        stopped = record("restricted", "stopped")
        for sample in ([], [normal], [normal, stopped, normal]):
            with self.subTest(sample=sample):
                self.assertEqual(decide(sample), "HOLD")


if __name__ == "__main__":
    unittest.main()
