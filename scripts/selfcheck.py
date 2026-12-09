"""Проверить материалы и эталонные примеры офлайн из распакованной карты."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITES = (
    ("scripts", "test_*.py"),
    ("practice", "test_score.py"),
    ("practice/lab", "test_*.py"),
    ("practice/artifact-review", "test_*.py"),
    ("practice/agent-permissions", "test_*.py"),
    ("practice/boundary", "test_*.py"),
    ("practice/detection", "test_*.py"),
    ("practice/capstone-check", "test_*.py"),
    ("practice/response-check", "test_*.py"),
    ("practice/llm", "test_*.py"),
)


def main():
    for folder, pattern in SUITES:
        if not any((ROOT / folder).glob(pattern)):
            print(f"В комплекте отсутствуют тесты: {folder}/{pattern}", file=sys.stderr)
            return 1
        print(f"Проверка {folder}/{pattern}", flush=True)
        args = [sys.executable, "-m", "unittest", "discover", "-s", folder, "-p", pattern]
        status = subprocess.run(args, cwd=ROOT).returncode
        if status:
            return status
    return subprocess.run([sys.executable, "scripts/check_links.py"], cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main())
