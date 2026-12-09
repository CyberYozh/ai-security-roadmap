"""Пример проверки по контракту учебного выпуска."""


def approve(actual_sha256, approved_sha256, correct, total):
    if approved_sha256 is None or actual_sha256 != approved_sha256:
        return False
    return total == 6 and 5 <= correct <= total
