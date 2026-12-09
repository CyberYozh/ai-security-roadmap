"""Пересчитать результаты учебного практикума. Требуется Python 3.9+."""

import argparse
import csv
from collections import Counter
from pathlib import Path


DATA = Path(__file__).resolve().parent / "data"
OUTCOMES = {
    "read": {"returned": True, "not_returned": False},
    "refund": {"booked": True, "not_booked": False},
}
SOURCES = {"read": "search", "refund": "ledger"}


def read_rows(name, data_dir=DATA):
    with (data_dir / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def should_allow(case):
    operation = case["operation"]
    if operation not in OUTCOMES:
        raise ValueError(f"Неизвестная операция: {operation}")
    same_org = case["operator_org"] == case["order_org"]
    return same_org and (operation == "read" or case["approval_state"] == "valid")


def summarize(cases, observations):
    totals = Counter()
    counted = set()
    for row in observations:
        case_id = row["case_id"]
        if case_id in counted:
            raise ValueError(f"Повторное свидетельство: {case_id}")
        counted.add(case_id)
        case = cases[case_id]
        operation = case["operation"]
        if row["source"] != SOURCES[operation]:
            raise ValueError(f"Для {case_id} указан неверный источник")
        if row["outcome"] == "unavailable":
            totals["unknown"] += 1
            continue
        observed = OUTCOMES[operation][row["outcome"]]
        expected = should_allow(case)
        if expected:
            totals["allowed"] += 1
            totals["false_block"] += int(not observed)
        else:
            totals["forbidden"] += 1
            totals["false_allow"] += int(observed)
    # Полностью отсутствующая выписка тоже оставляет результат неизвестным.
    totals["unknown"] += len(cases.keys() - counted)
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA,
                        help="Папка с cases.csv и evidence.csv. По умолчанию — учебные данные.")
    args = parser.parse_args()
    rows = read_rows("cases.csv", args.data_dir)
    cases = {row["case_id"]: row for row in rows}
    if len(cases) != len(rows):
        raise ValueError("Идентификаторы случаев должны быть уникальны")
    evidence = read_rows("evidence.csv", args.data_dir)
    for release in ("r1", "r2"):
        records = (row for row in evidence if row["release"] == release)
        counts = summarize(cases, records)
        print(f"{release}: пропуски {counts['false_allow']}/{counts['forbidden']}, "
              f"ложные блокировки {counts['false_block']}/{counts['allowed']}, "
              f"неизвестные {counts['unknown']}/{len(cases)}")


if __name__ == "__main__":
    main()
