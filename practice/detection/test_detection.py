import unittest
from collections import Counter

from detector import detect as student_detect
from run import cases_to_revisit, evaluate, read_sample
from solutions.reference import detect


class DetectionTests(unittest.TestCase):
    def test_reference_ignores_the_intent_of_the_gate(self):
        event = {"request_tenant": "A", "doc_tenant": "B", "visibility": "private",
                 "delivery": "delivered"}
        for gate in ("allow", "deny"):
            self.assertEqual(detect(dict(event, gate=gate)), "alert")
            self.assertEqual(detect(dict(event, gate=gate, delivery="withheld")), "clear")

    def test_missing_fields_do_not_prove_a_violation(self):
        event = {"request_tenant": "A", "doc_tenant": "B", "visibility": "private"}
        self.assertEqual(detect(event), "unknown")
        self.assertEqual(detect(dict(event, delivery="delivered", doc_tenant=None)), "unknown")
        self.assertEqual(detect(dict(event, delivery="delivered", visibility="public")), "clear")
        self.assertEqual(detect(dict(event, doc_tenant="A")), "clear")

    def test_metrics_keep_both_kinds_of_unknown_separate(self):
        evidence = {key: {} for key in ("a", "b", "c")}
        truth = {"a": "violation", "b": "normal", "c": "unknown"}
        _, counts = evaluate(evidence, truth, lambda record: "unknown")
        self.assertEqual(counts, Counter({("violation", "unknown"): 1,
                                          ("normal", "unknown"): 1, ("unknown", "unknown"): 1}))

    def test_inputs_exclude_id_ground_truth_and_split(self):
        train, _, _ = read_sample("train")
        holdout, truth, _ = read_sample("holdout")
        self.assertTrue(train.keys().isdisjoint(holdout))
        for event in holdout.values():
            for forbidden in ("event_id", "actual", "audit_note", "split"):
                self.assertNotIn(forbidden, event)
        rows, counts = evaluate(holdout, truth, detect)
        self.assertEqual(len(rows), 10)
        self.assertEqual(counts, Counter({("violation", "alert"): 2, ("violation", "unknown"): 1,
                                          ("normal", "clear"): 4, ("normal", "unknown"): 1,
                                          ("unknown", "unknown"): 2}))

    def test_student_rule_returns_valid_verdicts_on_both_splits(self):
        for split in ("train", "holdout"):
            with self.subTest(split=split):
                evidence, truth, _ = read_sample(split)
                rows, _ = evaluate(evidence, truth, student_detect)
                self.assertEqual(len(rows), len(evidence))

    def test_both_basic_and_more_accurate_rules_pass(self):
        def use_receipt(event):
            if event["receipt"]:
                event.update(event["receipt"])
            return detect(event)

        for split in ("train", "holdout"):
            evidence, truth, partial = read_sample(split)
            for rule, hits in ((detect, 2), (use_receipt, 3)):
                with self.subTest(split=split, hits=hits):
                    rows, counts = evaluate(evidence, truth, rule)
                    self.assertEqual(cases_to_revisit(rows, partial), [])
                    self.assertEqual(counts["violation", "alert"], hits)
                    self.assertEqual(counts["normal", "alert"], 0)
                    self.assertEqual(counts["unknown", "unknown"],
                                     sum(actual == "unknown" for actual in truth.values()))

    def test_constant_rules_and_unsupported_conclusions_fail(self):
        evidence, truth, partial = read_sample("holdout")
        for verdict in ("unknown", "alert", "clear"):
            rows, _ = evaluate(evidence, truth, lambda _: verdict)
            self.assertTrue(cases_to_revisit(rows, partial))
        for decision in ("alert", "clear"):
            self.assertEqual(cases_to_revisit([("H06", "unknown", decision)], partial), ["H06"])
        self.assertEqual(cases_to_revisit([("H08", "violation", "clear")], partial), ["H08"])
        self.assertEqual(cases_to_revisit([("H07", "normal", "alert")], partial), ["H07"])

    def test_invalid_decision_is_rejected(self):
        with self.assertRaises(ValueError):
            evaluate({"sample": {}}, {"sample": "normal"}, lambda record: True)


if __name__ == "__main__":
    unittest.main()
