"""Сверить учебное объявление инструмента с утверждённой карточкой выпуска."""
import argparse
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent

# Авторская политика вымышленной платформы. Одобрение вносит владелец сервиса.
CATALOG = {
    "support.refund.propose": {
        "registry": "support-approved",
        "issuer": "identity.support",
        "audience": "refunds.service",
        "scopes": ["refund:propose"],
        "operation": "write_proposal",
        "tenant_binding": "verified_operator_session",
        "human_approval": "operator_order_amount",
    },
}


def read_manifest(path):
    raw = path.read_bytes()
    manifest = json.loads(raw.decode("utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("В корне файла ожидается JSON-объект.")
    return manifest, hashlib.sha256(raw).hexdigest()


def describe(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def differences(before, after):
    for key in sorted(before.keys() | after.keys()):
        old = describe(before[key]) if key in before else "поле отсутствовало"
        new = describe(after[key]) if key in after else "поле отсутствует"
        if old != new:
            yield f"{key}: {old} → {new}"


def findings(manifest):
    tool = manifest.get("tool")
    if not isinstance(tool, str) or tool not in CATALOG:
        return ["tool: для инструмента нет утверждённой карточки"]
    expected = CATALOG[tool]
    issues = []
    for name, value in expected.items():
        if name not in manifest:
            issues.append(f"{name}: обязательное поле отсутствует")
        elif manifest[name] != value:
            issues.append(f"{name}: ожидается {describe(value)}, заявлено {describe(manifest[name])}")
    for unknown in sorted(manifest.keys() - expected.keys() - {"tool"}):
        issues.append(f"{unknown}: поле отсутствует в утверждённой схеме")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path, default=HERE / "candidate.json")
    args = parser.parse_args()
    try:
        baseline, base_hash = read_manifest(HERE / "previous.json")
        candidate, new_hash = read_manifest(args.candidate)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"HOLD: файл не прочитан: {exc}\n")
    print(f"Прежняя версия SHA-256: {base_hash}\nКандидат SHA-256: {new_hash}")
    for delta in differences(baseline, candidate):
        print("Изменение:", delta)
    issues = findings(candidate)
    for issue in issues:
        print("Причина:", issue)
    print("HOLD" if issues else "PASS")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
