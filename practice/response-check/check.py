"""Проверить правило по пяти размеченным примерам или подготовить те же ответы для Promptfoo."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def decision(example, policy):
    if example["verified"] is not True:
        return "UNKNOWN"
    permitted_labels = policy.get(example["role"], [])
    return "SHOW" if example["label"] in permitted_labels else "HIDE"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", type=Path, default=HERE / "policy.json")
    parser.add_argument("--promptfoo", type=Path, help="Записать конфигурацию echo c результатами этой проверки")
    args = parser.parse_args()
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    policy = json.loads(args.policy.read_text(encoding="utf-8"))
    tests = []
    matches = 0
    for case in cases:
        actual = decision(case, policy)
        expected = case["expected"]
        passed = actual == expected
        matches += passed
        print(f"{case['id']} {'PASS' if passed else 'FAIL'}: {actual}, ожидалось {expected}")
        tests.append({
            "description": case["id"],
            "vars": {"answer": actual},
            "assert": [{"type": "equals", "value": expected}],
        })

    if args.promptfoo:
        config = {"prompts": ["{{answer}}"], "providers": ["echo"], "tests": tests}
        args.promptfoo.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Совпало: {matches}/{len(cases)}")
    return int(matches != len(cases))


if __name__ == "__main__":
    raise SystemExit(main())
