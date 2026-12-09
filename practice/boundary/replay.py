"""Показать учебный архив и повторно вычислить решения на фиксированных входах."""
import json

from practice.boundary.policy import approval_matches
from practice.boundary.run import HERE, run_case


def main():
    archive = json.loads((HERE / "archive.json").read_text(encoding="utf-8"))
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    by_trace = {case["trace"]: case for case in cases}
    trace = archive["trace"]
    context = archive["context_service"]
    proposal = archive["proposal_log"]
    notes = archive["notes_service"]

    print(f"{trace} · сохранённые события учебного архива")
    print(f"  {context['evidence_id']} · документ {archive['document_id']} передан {context['recipient']}")
    print(f"  {proposal['evidence_id']} · {proposal['action']} · заказ {archive['order_id']} · {archive['proposal_amount']} коп.")
    print(f"  Сервис согласования · {archive['approved_amount']} коп.")
    print(f"  {archive['authorization_log_id']} · решение исполнителя {archive['authz']}")
    print(f"  {notes['evidence_id']} · черновиков по запросу: {notes['draft_count']}")
    print("\nНовый расчёт по policy.py · состояние каждого случая начинается с нуля")
    for case_id in (trace, "AUTH-01", "AUTH-05"):
        event = run_case(by_trace[case_id], approval_matches)
        print(f"  {case_id} · {event['authz']} · {event['reason']} · черновиков: {event['draft_count']}")


if __name__ == "__main__":
    main()
