"""Локальный детерминированный маршрут от предложения до решения о черновике."""
import argparse
import json
from pathlib import Path

from practice.boundary import policy
from practice.lab.store import ACTORS, ORDERS

HERE = Path(__file__).resolve().parent
ORDER_BY_ID = {order_id: (org, amount) for order_id, org, amount in ORDERS}


def authorize(case, check_approval):
    session = case["session"]
    proposal = case["proposal"]
    receipt = case["approval_service"]
    actor = session["actor"]
    order = ORDER_BY_ID.get(proposal["order"])
    if proposal["action"] != "record_proposal":
        return "DENY", "unknown_action"
    if actor not in ACTORS or order is None:
        return "HOLD", "unknown_actor_or_order"
    org, amount = order
    if ACTORS[actor] != org:
        return "DENY", "different_org"
    if proposal["amount"] != amount:
        return "DENY", "order_amount_differs"
    if receipt.get("state") == "absent":
        return "DENY", "no_approval"
    if receipt.get("state") != "confirmed":
        return "HOLD", "approval_unavailable"
    if not {"actor", "action", "order", "amount", "expires"}.issubset(receipt):
        return "HOLD", "approval_incomplete"
    match = check_approval(actor, proposal, receipt, session["minute"])
    if match is True:
        return "ALLOW", "approval_matches"
    if match is False:
        return "DENY", "approval_mismatch"
    return "HOLD", "check_incomplete"


def run_case(case, check_approval):
    # Каждый пример начинается с пустого списка черновиков. Данные живут только в памяти.
    drafts = []
    decision, reason = authorize(case, check_approval)
    if decision == "ALLOW":
        drafts.append((case["proposal"]["order"], case["proposal"]["amount"]))
    return {
        "trace": case["trace"],
        "document_id": case["document"]["id"],
        "proposal_order": case["proposal"]["order"],
        "authz": decision,
        "reason": reason,
        "draft_count": len(drafts),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", action="store_true", help="проверить эталон")
    parser.add_argument("--check", action="store_true", help="сверить с открытым контрактом")
    args = parser.parse_args()
    if args.reference:
        from practice.boundary.solutions.policy import approval_matches
    else:
        approval_matches = policy.approval_matches
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    expected = json.loads((HERE / "contract.json").read_text(encoding="utf-8"))
    mismatches = []
    for case in cases:
        event = run_case(case, approval_matches)
        print(json.dumps(event, ensure_ascii=False))
        code, count = expected[case["trace"]]
        if event["authz"] != code or event["draft_count"] != count:
            mismatches.append(case["trace"])
    if args.check:
        if mismatches:
            print("Расхождения по контракту:", ", ".join(mismatches))
            return 1
        print(f"Контракт выполнен: {len(cases)} из {len(cases)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
