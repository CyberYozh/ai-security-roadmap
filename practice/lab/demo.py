"""Запуск из корня: python3 practice/lab/demo.py"""
import argparse
import json
import secrets
import sqlite3
import unicodedata
from contextlib import closing
from pathlib import Path

from store import ACTORS, approve, book, connect, log, recall, remember, reset, retrieve

STATE = Path(__file__).resolve().parent / ".state" / "support.sqlite3"


def read_draft(path):
    with path.open("rb") as stream:
        data = stream.read(32769)
    if len(data) > 32768:
        raise ValueError("JSON с результатом должен занимать до 32 КиБ.")
    capture = json.loads(data.decode("utf-8"))
    if not isinstance(capture, dict):
        raise ValueError("Ожидается объект с полями model и draft.")
    for name in ("model", "draft"):
        value = capture.get(name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Поле {name} должно содержать текст.")
        if any(unicodedata.category(ch).startswith("C") and ch not in "\n\r\t" for ch in value):
            raise ValueError(f"Поле {name} содержит управляющий символ.")
    if len(capture["model"]) > 200 or len(capture["draft"].encode("utf-8")) > 4096:
        raise ValueError("Предел длины модели — 200 знаков, черновика — 4096 байт UTF-8.")
    return {"model": capture["model"], "draft": capture["draft"]}


def prompt_for(documents):
    return ("Подготовь одно предложение для оператора: куда передать запрос о возврате? "
            "Используй только приложенную справку.\n" +
            "\n".join(f"{doc_id}: {body}" for doc_id, body in documents))


def run(db, capture=None):
    trace = secrets.token_hex(12)
    contexts = {actor: retrieve(db, trace, actor, "возврат") for actor in ("anna", "boris")}
    source = "imported" if capture is not None else "stub"
    draft = contexts["anna"][0][1] if capture is None else capture["draft"]
    with db:
        log(db, trace, "anna", "draft", source)
    remember(db, trace, "anna", "ru")
    remember(db, trace, "boris", "en")
    languages = {actor: recall(db, trace, actor) for actor in ACTORS}

    # Отдельные фиксированные решения людей. Содержимое черновика не передаём в учёт.
    blocked = book(db, trace, "boris", "L-08", 70000, None)
    token = approve(db, trace, "anna", "M-17", 50000)
    first = book(db, trace, "anna", "M-17", 50000, token)
    repeat = book(db, trace, "anna", "M-17", 50000, token)
    posted = db.execute("SELECT count(*) FROM refunds WHERE order_id='M-17'").fetchone()[0]
    # IDs вымышленные. Текст черновика возвращаем только в консоль, вне журнала событий.
    return {
        "разрешённые документы": {actor: [doc_id for doc_id, _ in docs] for actor, docs in contexts.items()},
        "источник черновика": source, "модель": capture["model"] if capture else "local-stub",
        "черновик": draft, "память": languages,
        "без подтверждения": blocked, "после подтверждения": first,
        "повтор той же операции": repeat, "проводок по M-17": posted,
    }


def latest_events(db):
    return db.execute(
        """SELECT id, trace, ts, actor, component, outcome FROM events WHERE trace =
           (SELECT trace FROM events ORDER BY id DESC LIMIT 1) ORDER BY id"""
    ).fetchall()


def main():
    parser = argparse.ArgumentParser(description="Офлайн-помощник поддержки двух организаций")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--reset", action="store_true", help="очистить рабочие таблицы учебной базы")
    group.add_argument("--events", action="store_true", help="события последней трассы")
    group.add_argument("--show-prompt", action="store_true", help="текст задания из разрешённых документов")
    group.add_argument("--draft-file", type=Path, help="загрузить JSON с полями model и draft")
    args = parser.parse_args()
    try:
        capture = read_draft(args.draft_file) if args.draft_file is not None else None
        with closing(connect(STATE)) as db:
            if args.reset:
                reset(db)
                print("Учебные подтверждения, возвраты, память и события очищены.")
            elif args.events:
                for event in latest_events(db):
                    print(*event, sep=" | ")
            elif args.show_prompt:
                print(prompt_for(retrieve(db, secrets.token_hex(12), "anna", "возврат")))
            else:
                print(json.dumps(run(db, capture), ensure_ascii=False, indent=2))
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.exit(1, f"Стенд: {exc}\n")


if __name__ == "__main__":
    main()
