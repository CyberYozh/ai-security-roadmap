"""Проверки протокола сборщика, без сервера и скачивания модели."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from capture import DEMO, capture, read_prompt

MODEL = "example:local"
TAG = {"name": MODEL, "digest": "a" * 64}
TEXT = "Передайте запрос оператору возвратов."


def answer(draft=TEXT):
    return {"model": MODEL, "done": True, "response": draft}


class CaptureTests(unittest.TestCase):
    def test_records_real_lab_prompt_and_importable_result(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        temporary_demo = Path(workspace.name) / "demo.py"
        shutil.copyfile(DEMO, temporary_demo)
        shutil.copyfile(DEMO.with_name("store.py"), temporary_demo.with_name("store.py"))
        with patch.dict(os.environ, {"PYTHONIOENCODING": "ascii"}):
            prompt = read_prompt(temporary_demo)
        api = Mock(side_effect=[{"models": [TAG]}, answer(), {"models": [TAG]}])
        result = capture(MODEL, prompt, api)
        self.assertEqual(result["prompt_sha256"], hashlib.sha256(prompt.encode()).hexdigest())
        self.assertEqual((result["model"], result["digest"]), (MODEL, TAG["digest"]))
        method, payload = api.call_args_list[1].args
        self.assertEqual(method, "generate")
        self.assertFalse(payload["stream"])
        self.assertNotIn("tools", payload)
        self.assertIn("M-01", payload["prompt"])
        self.assertNotIn("L-01", payload["prompt"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "capture.json"
            path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
            report = subprocess.check_output(
                [sys.executable, str(temporary_demo), "--draft-file", str(path)],
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                encoding="utf-8",
            )
            session = json.loads(report)
            self.assertEqual(session["черновик"], TEXT)
            self.assertEqual(session["источник черновика"], "imported")

    def test_cloud_or_missing_model_stops_before_generate(self):
        for tags in ([], [dict(TAG, remote_host="cloud.example")], [dict(TAG, remote_model="elsewhere")]):
            with self.subTest(tags=tags):
                api = Mock(return_value={"models": tags})
                with self.assertRaises(ValueError):
                    capture(MODEL, "текст", api)
                self.assertEqual(api.call_count, 1)

    def test_invalid_or_oversized_draft(self):
        for value in ("", "Ё" * 2049, {"tool": "example"}, "A\0B"):
            with self.subTest(value=type(value)):
                api = Mock(side_effect=[{"models": [TAG]}, answer(value)])
                with self.assertRaises(ValueError):
                    capture(MODEL, "текст", api)

    def test_rejects_changed_model_version(self):
        api = Mock(side_effect=[{"models": [TAG]}, answer(), {"models": [dict(TAG, digest="b" * 64)]}])
        with self.assertRaises(ValueError):
            capture(MODEL, "текст", api)


if __name__ == "__main__":
    unittest.main()
