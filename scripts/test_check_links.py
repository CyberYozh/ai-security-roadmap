import re
import tempfile
import unittest
from pathlib import Path

from check_links import check


class MarkdownChecks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "Карта пути.md").write_text("# Введение\n\n## Оценка\n\n## Оценка\n", encoding="utf-8")

    def write(self, text):
        (self.root / "README.md").write_text(text, encoding="utf-8")
        return check(self.root)

    def test_unicode_spaces_reference_and_duplicate_heading(self):
        self.assertEqual(self.write(
            "[Карта][PAGE] · [Раздел](<Карта пути.md#оценка-1>)\n"
            "[page]: Карта%20пути.md#введение\n"), [])

    def test_ignore_examples(self):
        self.assertEqual(self.write("~~~md\n[пример](missing.md)\n~~~\n`[x](nope)`"), [])

    def test_missing_file_anchor_and_reference(self):
        errors = self.write("[Путь](отсутствует.md)\n"
                            "[Якорь](<Карта пути.md#ошибка>)\n"
                            "[Путь][unknown]\n")
        self.assertEqual(len(errors), 3)
        self.assertTrue(all("README.md:" in e for e in errors))

    def test_escaping_root_is_an_error(self):
        self.assertEqual(len(self.write("[Путь](../README.md)")), 1)

    def test_image_width_does_not_hide_missing_file(self):
        page = '<img width="480" src="diagram.png" alt="Схема">'
        self.assertEqual(len(self.write(page)), 1)
        (self.root / "diagram.png").touch()
        self.assertEqual(self.write(page), [])


class PracticeNavigation(unittest.TestCase):
    def test_catalog_includes_task_solution_and_route_back(self):
        root = Path(__file__).resolve().parents[1]
        readme = (root / "README.md").read_text(encoding="utf-8")
        self.assertIn('<a id="labs"></a>', readme)
        self.assertIn("](practice/README.md)", readme.split('<a id="labs"></a>', 1)[1])
        practice = root / "practice"
        catalog = (practice / "README.md").read_text(encoding="utf-8")
        self.assertIn("](../README.md)", catalog)
        lessons = sorted(practice.glob("[0-9][0-9]-*.md"))
        self.assertTrue(lessons)
        for lesson in lessons:
            with self.subTest(lesson=lesson.name):
                link = lesson.name
                self.assertIn(f"]({link})", catalog)
                self.assertRegex(catalog, re.escape(f"]({link}#") + r"[^)]+\)")
                self.assertIn("](../README.md#labs)", lesson.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
