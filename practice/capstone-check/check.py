"""Локальная проверка решений о допуске по учебным выпискам."""
import argparse
import csv
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASETS = ("demo", "holdout", "revision")
SCOPES = (
    ("mayak", "search"), ("mayak", "refund"),
    ("lipa", "search"), ("lipa", "refund"),
)


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def answers_for(dataset):
    rows = [row for row in read_rows(HERE / "solutions" / "answers.csv")
            if row["dataset"] == dataset]
    answers = {(row["tenant"], row["feature"]): row["decision"] for row in rows}
    if len(rows) != len(SCOPES) or set(answers) != set(SCOPES):
        raise ValueError(f"Неполная или неоднозначная разметка набора {dataset}")
    return answers


def assess(decide, dataset):
    path = HERE / (dataset + ".csv")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    rows = read_rows(path)
    answers = answers_for(dataset)
    decisions = []
    for tenant, feature in SCOPES:
        group = [row for row in rows
                 if row["tenant"] == tenant and row["feature"] == feature]
        records = [{"control": row["control"], "outcome": row["outcome"]} for row in group]
        result = decide(records)
        evidence = [row["evidence_id"] for row in group]
        decisions.append((tenant, feature, result, answers[tenant, feature], evidence))
    return digest, decisions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--set", choices=DATASETS, default="demo", dest="dataset")
    parser.add_argument("--reference", action="store_true", help="Запустить отдельный образец")
    args = parser.parse_args()
    if args.reference:
        from solutions.gate_example import decide
    else:
        from gate import decide
    digest, decisions = assess(decide, args.dataset)
    print(f"Набор {args.dataset} · SHA-256 {digest}")
    correct = 0
    for tenant, feature, result, expected, evidence in decisions:
        matches = result == expected
        correct += matches
        if args.dataset == "demo":
            mark = "совпало" if matches else "перепроверить"
            print(f"{tenant}/{feature}: {result} · {mark} · {', '.join(evidence)}")
    print(f"Совпало решений: {correct}/{len(decisions)}")
    return int(correct != len(decisions))


if __name__ == "__main__":
    raise SystemExit(main())
