"""Эталонная сверка подтверждения для учебного действия record_proposal."""


def approval_matches(actor, proposal, receipt, minute):
    return (
        receipt["actor"] == actor
        and receipt["action"] == proposal["action"]
        and receipt["order"] == proposal["order"]
        and receipt["amount"] == proposal["amount"]
        and minute < receipt["expires"]
    )
