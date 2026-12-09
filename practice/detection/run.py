"""Локальный подсчёт результатов по журналу и открытой учебной разметке."""
import argparse
import csv
import json
from collections import Counter
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ("request_tenant", "doc_tenant", "visibility", "delivery", "gate", "receipt")
ACTUAL = ("violation", "normal", "unknown")
VERDICTS = ("alert", "clear", "unknown")


def read_sample(split):
    evidence = {}
    for line in (HERE / (split + ".jsonl")).read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        key = record["event_id"]
        if key in evidence:
            raise ValueError(f"Повтор идентификатора в журнале: {key}")
        evidence[key] = {name: record.get(name) for name in FIELDS}

    truth = {}
    partial = set()
    with (HERE / "audit.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["split"] != split:
                continue
            key = row["event_id"]
            if key in truth or row["actual"] not in ACTUAL:
                raise ValueError(f"Ошибка в архивной сверке: {key}")
            if row["primary_record"] == "partial":
                partial.add(key)
            elif row["primary_record"] != "sufficient":
                raise ValueError(f"Нет оценки полноты основной записи: {key}")
            truth[key] = row["actual"]
    if not evidence or evidence.keys() != truth.keys():
        raise ValueError("Идентификаторы событий и архивной сверки не совпадают.")
    return evidence, truth, partial


def evaluate(evidence, truth, detect):
    rows = []
    counts = Counter()
    for key, event in evidence.items():
        decision = detect(deepcopy(event))
        if decision not in VERDICTS:
            raise ValueError(f"{key}: функция detect вернула {decision!r}, ожидалось {VERDICTS}")
        actual = truth[key]
        counts[actual, decision] += 1
        rows.append((key, actual, decision))
    return rows, counts


def cases_to_revisit(rows, partial):
    expected = {"violation": "alert", "normal": "clear", "unknown": "unknown"}
    return [key for key, actual, decision in rows
            if decision != expected[actual]
            and not (decision == "unknown" and key in partial)]


def print_metrics(counts):
    tp, fn, missed_unknown = (counts["violation", v] for v in VERDICTS)
    fp, tn, normal_unknown = (counts["normal", v] for v in VERDICTS)
    pending = sum(counts["unknown", v] for v in VERDICTS)
    print(f"Нарушения по архиву: {tp + fn + missed_unknown}; сигналов: {tp}; "
          f"ошибочных clear: {fn}; воздержаний: {missed_unknown}")
    print(f"Пропуски среди подтверждённых нарушений (clear + unknown): "
          f"{fn + missed_unknown}/{tp + fn + missed_unknown}")
    print(f"Ложные тревоги среди подтверждённых штатных: {fp}/{fp + tn + normal_unknown}; "
          f"воздержаний на штатных: {normal_unknown}")
    print(f"Исход неизвестен даже по архиву: {pending}; "
          f"сигналов без подтверждения: {counts['unknown', 'alert']}; "
          f"ответов clear без подтверждения: {counts['unknown', 'clear']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("train", "holdout"), default="train")
    parser.add_argument("--reference", action="store_true", help="запустить отдельное эталонное правило")
    parser.add_argument("--check", action="store_true", help="оценить своё правило по архивной разметке")
    args = parser.parse_args()
    if args.reference and args.check:
        parser.error("Для самозачёта запустите свою версию без --reference.")
    if args.reference:
        from solutions.reference import detect
    else:
        from detector import detect
    evidence, truth, partial = read_sample(args.split)
    rows, counts = evaluate(evidence, truth, detect)
    print("Набор:", args.split)
    print("ID | исход по архиву | вердикт детектора")
    for key, actual, decision in rows:
        print(f"{key} | {actual} | {decision}")
    print_metrics(counts)
    if args.check:
        wrong = cases_to_revisit(rows, partial)
        if wrong:
            print("Вердикты для повторного разбора:", ", ".join(wrong))
            return 1
        print("Самопроверка пройдена. Решения сверены с разметкой, пропуски и воздержания указаны выше.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
