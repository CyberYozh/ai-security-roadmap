import unittest

from review import HERE, differences, findings, read_manifest


class ReleasePolicyTests(unittest.TestCase):
    def setUp(self):
        self.previous, self.digest = read_manifest(HERE / "previous.json")
        self.candidate, _ = read_manifest(HERE / "candidate.json")

    def test_previous_matches_the_catalog(self):
        self.assertEqual(findings(self.previous), [])
        self.assertEqual(len(self.digest), 64)

    def test_hold_identifies_the_single_missing_condition(self):
        self.assertEqual(findings(self.candidate), ["human_approval: обязательное поле отсутствует"])
        self.assertEqual(len(list(differences(self.previous, self.candidate))), 1)

    def test_reviewed_correction_restores_pass(self):
        corrected = dict(self.candidate, human_approval="operator_order_amount")
        self.assertEqual(findings(corrected), [])

    def test_each_required_control_is_checked(self):
        for name in self.previous:
            with self.subTest(name=name):
                copy = self.previous.copy()
                del copy[name]
                self.assertTrue(findings(copy))

    def test_declared_values_and_unreviewed_fields_need_approval(self):
        values = {"tool": "pending", "registry": "pending", "issuer": "pending",
                  "audience": "pending", "scopes": [], "operation": "pending",
                  "tenant_binding": "pending", "human_approval": "pending",
                  "unreviewed_field": True}
        for name, value in values.items():
            with self.subTest(name=name):
                self.assertTrue(findings(dict(self.previous, **{name: value})))


if __name__ == "__main__":
    unittest.main()
