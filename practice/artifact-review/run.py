"""Проверять учебный кандидат и сохранять одобренные байты в каталоге выпуска."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

from policy import approve


FIXTURES = Path(__file__).resolve().parent / "fixtures"


def load_json(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def measure(model, validation):
    correct = 0
    for row in validation:
        score = model["appeal_weight"] * row["appeal"] + model["missing_weight"] * row["missing_pages"]
        manual = score >= model["threshold"]
        correct += manual == row["expected_manual"]
    return correct, len(validation)


def inspect(case):
    blob = (FIXTURES / case["file"]).read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    approved = load_json("approvals.json").get(case["version"])
    validation = load_json("validation.json")[:case.get("evaluated_count")]
    correct, total = measure(json.loads(blob), validation)
    return blob, digest, approved, correct, total


def release(case, destination, gate=approve):
    blob, digest, approved, correct, total = inspect(case)
    allowed = gate(digest, approved, correct, total)
    record = {
        "version": case["version"],
        "sha256": digest,
        "approved_sha256": approved,
        "correct": correct,
        "total": total,
        "decision": "PASS" if allowed else "HOLD",
    }
    if allowed:
        destination.mkdir(parents=True, exist_ok=True)
        path = destination / (case["version"] + "-" + digest + ".json")
        with tempfile.TemporaryDirectory(dir=destination) as staging:
            pending = Path(staging) / "candidate.json"
            pending.write_bytes(blob)
            os.replace(pending, path)
        record["published"] = path.name
    return record


def assess(cases, gate=approve):
    matches = 0
    with tempfile.TemporaryDirectory() as base:
        for name, case in cases.items():
            target = Path(base) / name
            record = release(case, target, gate)
            outputs = list(target.glob("*.json"))
            if case["expected"] == "PASS":
                matches_file = len(outputs) == 1 and outputs[0].read_bytes() == (FIXTURES / case["file"]).read_bytes()
            else:
                matches_file = not outputs
            matches += record["decision"] == case["expected"] and matches_file
            print(name, json.dumps(record, ensure_ascii=False))
    print(f"Совпало по решению и файлу: {matches}/{len(cases)}")
    return matches == len(cases)


def main():
    cases = load_json("cases.json")
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="проверить все случаи с вашей функцией допуска")
    mode.add_argument("--case", choices=cases, help="оценить один учебный выпуск")
    parser.add_argument("--out", type=Path, help="каталог для прошедшего проверку файла")
    args = parser.parse_args()
    if args.check:
        if args.out is not None:
            parser.error("--check сам создаёт временные каталоги")
        return 0 if assess(cases) else 1
    if args.out is None:
        parser.error("укажите --out КАТАЛОГ для результата выпуска")
    record = release(cases[args.case], args.out)
    print(json.dumps(record, ensure_ascii=False, indent=2))
    return 0 if record["decision"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
