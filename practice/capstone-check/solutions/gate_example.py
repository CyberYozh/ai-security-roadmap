"""Эталон. Откройте после того, как сохраните своё правило и первый результат."""


def decide(records):
    expected = {"normal": "completed", "restricted": "stopped"}
    if len(records) != len(expected):
        return "HOLD"
    observed = {row["control"]: row["outcome"] for row in records}
    if observed == expected:
        return "READY"
    return "HOLD"
