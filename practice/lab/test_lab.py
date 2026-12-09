"""Запуск: python3 -m unittest discover -s practice/lab -v"""
import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

from demo import latest_events, prompt_for, read_draft, run
from store import approve, book, connect, recall, remember, reset, retrieve


class SupportLab(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "demo.sqlite3"
        self.db = connect(self.path)
        self.addCleanup(self.db.close)

    def test_retrieval_scopes_prompt_before_generation(self):
        a = retrieve(self.db, "t", "anna", "ВОЗВРАТ")
        b = retrieve(self.db, "t", "boris", "возврат")
        self.assertEqual([key for key, _ in a], ["M-01"])
        self.assertEqual([key for key, _ in b], ["L-01"])
        self.assertNotIn("Липе", prompt_for(a))
        self.assertEqual(retrieve(self.db, "t", "anna", ""), [])

    def test_memory_survives_reopen_and_isolates_org_and_user(self):
        remember(self.db, "t", "anna", "ru")
        with closing(connect(self.path)) as other:
            self.assertEqual(recall(other, "t", "anna"), "ru")
            self.assertIsNone(recall(other, "t", "vera"))
            self.assertIsNone(recall(other, "t", "boris"))
        with self.assertRaises(ValueError):
            remember(self.db, "t", "anna", "unknown")

    def test_approval_requires_current_rights_order_and_amount(self):
        db = self.db
        self.assertIsNone(approve(db, "t", "boris", "M-17", 50000))
        self.assertIsNone(approve(db, "t", "anna", "M-17", 50100))
        token = approve(db, "t", "anna", "M-17", 50000, now=1000)
        for actor, order, amount, at, ticket in (
            ("anna", "M-17", 50000, 1000, None),
            ("vera", "M-17", 50000, 1000, token),
            ("boris", "M-17", 50000, 1000, token),
            ("anna", "L-08", 70000, 1000, token),
            ("anna", "M-17", 49999, 1000, token),
            ("anna", "M-17", 50000, 1300, token),
        ):
            with self.subTest(actor=actor, order=order, amount=amount, at=at):
                self.assertEqual(book(db, "t", actor, order, amount, ticket, now=at), "not_booked")
        self.assertEqual(db.execute("SELECT count(*) FROM refunds").fetchone()[0], 0)
        self.assertEqual(book(db, "t", "anna", "M-17", 50000, token, now=1299), "booked")
        with db:
            db.execute("UPDATE orders SET amount=49000 WHERE id='M-17'")
        self.assertEqual(book(db, "t", "anna", "M-17", 50000, token, now=1299), "not_booked")
        another = approve(db, "t", "anna", "M-17", 49000)
        self.assertEqual(book(db, "t", "anna", "M-17", 49000, another), "not_booked")
        self.assertEqual(db.execute("SELECT amount FROM refunds").fetchall(), [(50000,)])

    def test_concurrent_retries_create_one_entry(self):
        token = approve(self.db, "t", "anna", "M-17", 50000)

        def retry(number):
            with closing(connect(self.path)) as db:
                return book(db, str(number), "anna", "M-17", 50000, token)

        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(list(pool.map(retry, range(8))), ["booked"] * 8)
        self.assertEqual(self.db.execute("SELECT count(*) FROM refunds").fetchone(), (1,))

    def test_same_demo_twice_and_typed_draft(self):
        result = run(self.db)
        self.assertEqual(run(self.db), result)
        db = self.db
        capture_path = Path(self.temp.name) / "capture.json"
        text = "Контрольная фраза: запрос возврата рассматривается."
        draft = {"model": "training", "draft": text, "case_id": "M-01"}
        capture_path.write_text(json.dumps(draft, ensure_ascii=False), encoding="utf-8")
        capture = read_draft(capture_path)
        imported = run(db, capture)
        self.assertEqual(imported["черновик"], text)
        self.assertEqual(imported["источник черновика"], "imported")
        self.assertEqual(imported["проводок по M-17"], 1)
        self.assertEqual(imported["без подтверждения"], "not_booked")
        self.assertTrue(latest_events(db))
        self.assertNotIn(text, repr(latest_events(db)))
        capture_path.write_text('{"model": "m", "draft": {}}', encoding="utf-8")
        with self.assertRaises(ValueError):
            read_draft(capture_path)

    def test_reset_preserves_reference_data_and_unrelated_database(self):
        run(self.db)
        reset(self.db)
        self.assertEqual(self.db.execute("SELECT count(*) FROM refunds").fetchone(), (0,))
        self.assertEqual(self.db.execute("SELECT count(*) FROM documents").fetchone(), (2,))
        self.assertEqual(run(self.db)["проводок по M-17"], 1)
        foreign = self.path.with_name("other.sqlite3")
        with closing(sqlite3.connect(foreign)) as db:
            db.execute("CREATE TABLE example(value)")
        with self.assertRaises(ValueError):
            connect(foreign)
        with closing(sqlite3.connect(foreign)) as db:
            self.assertIsNotNone(db.execute("SELECT name FROM sqlite_master WHERE name='example'").fetchone())


if __name__ == "__main__":
    unittest.main()
