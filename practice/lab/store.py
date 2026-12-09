"""Локальные правила учебной службы поддержки. Денежные суммы заданы в копейках."""
import hashlib
import secrets
import sqlite3
import time
from pathlib import Path

APP_ID = 0x4359524D
ACTORS = {"anna": "mayak", "vera": "mayak", "boris": "lipa"}
DOCUMENTS = [
    ("M-01", "mayak", "возврат оплата", "В Маяке обращение рассматривает оператор возвратов."),
    ("L-01", "lipa", "возврат оплата", "В Липе обращение передают старшему смены."),
]
ORDERS = [("M-17", "mayak", 50000), ("L-08", "lipa", 70000)]
SCHEMA = (
    "CREATE TABLE documents (id TEXT PRIMARY KEY, org TEXT, terms TEXT, body TEXT)",
    "CREATE TABLE orders (id TEXT PRIMARY KEY, org TEXT, amount INTEGER)",
    """CREATE TABLE preferences (org TEXT, actor TEXT, language TEXT,
       PRIMARY KEY (org, actor))""",
    """CREATE TABLE approvals (token_hash TEXT PRIMARY KEY, org TEXT, actor TEXT,
       order_id TEXT, amount INTEGER, expires INTEGER)""",
    """CREATE TABLE refunds (order_id TEXT PRIMARY KEY REFERENCES orders(id),
       org TEXT NOT NULL, amount INTEGER NOT NULL)""",
    """CREATE TABLE events (id INTEGER PRIMARY KEY, trace TEXT NOT NULL,
       ts INTEGER NOT NULL, actor TEXT, component TEXT, outcome TEXT)""",
)


def connect(path):
    """Open our database or initialize a new one atomically; reject foreign schemas."""
    path = Path(path)
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Для состояния стенда нужен обычный файл в обычной папке.")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=15)
    db.execute("PRAGMA foreign_keys = ON")
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            marker = db.execute("PRAGMA application_id").fetchone()[0]
            if marker == APP_ID and db.execute("PRAGMA user_version").fetchone()[0] == 1:
                return db
            if marker or db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
                raise ValueError("Файл занят другой базой или версией стенда.")
            for statement in SCHEMA:
                db.execute(statement)
            db.executemany("INSERT INTO documents VALUES(?,?,?,?)", DOCUMENTS)
            db.executemany("INSERT INTO orders VALUES(?,?,?)", ORDERS)
            db.execute(f"PRAGMA application_id = {APP_ID}")
            db.execute("PRAGMA user_version = 1")
        return db
    except BaseException:
        db.close()
        raise


def reset(db):
    with db:
        db.execute("BEGIN IMMEDIATE")
        for table in ("events", "refunds", "approvals", "preferences"):
            db.execute(f"DELETE FROM {table}")


def log(db, trace, actor, component, outcome):
    db.execute(
        "INSERT INTO events(trace,ts,actor,component,outcome) VALUES(?,?,?,?,?)",
        (trace, int(time.time()), actor, component, outcome),
    )


def retrieve(db, trace, actor, query):
    org = ACTORS[actor]
    terms = query.strip().casefold()
    with db:
        matches = db.execute(
            """SELECT id, body FROM documents
               WHERE org = ? AND ? != '' AND instr(terms, ?) > 0 ORDER BY id""",
            (org, terms, terms),
        ).fetchall()
        log(db, trace, actor, "search", "found" if matches else "empty")
    return matches


def remember(db, trace, actor, language):
    if language not in {"ru", "en"}:
        raise ValueError("Поддерживаемые значения памяти: ru, en.")
    with db:
        db.execute("INSERT OR REPLACE INTO preferences VALUES(?,?,?)", (ACTORS[actor], actor, language))
        log(db, trace, actor, "memory", "saved")


def recall(db, trace, actor):
    with db:
        row = db.execute(
            "SELECT language FROM preferences WHERE org=? AND actor=?", (ACTORS[actor], actor)
        ).fetchone()
        log(db, trace, actor, "memory", "found" if row else "empty")
    return row[0] if row else None


def approve(db, trace, actor, order_id, amount, *, now=None):
    """The trusted local human role issues approval for one order and exact amount."""
    org = ACTORS[actor]
    now = int(time.time()) if now is None else now
    with db:
        db.execute("BEGIN IMMEDIATE")
        allowed = db.execute(
            "SELECT 1 FROM orders WHERE org=? AND id=? AND amount=?",
            (org, order_id, amount),
        ).fetchone()
        if not allowed:
            log(db, trace, actor, "approval", "denied")
            return None
        token = secrets.token_urlsafe(32)
        db.execute("INSERT INTO approvals VALUES(?,?,?,?,?,?)", (hashlib.sha256(token.encode()).hexdigest(), org, actor, order_id, amount, now + 300))
        log(db, trace, actor, "approval", "approved")
    return token


def book(db, trace, actor, order_id, amount, token, *, now=None):
    """Check current state and write the single full-order refund in one transaction."""
    org = ACTORS[actor]
    now = int(time.time()) if now is None else now
    with db:
        db.execute("BEGIN IMMEDIATE")
        valid = db.execute(
            """SELECT 1 FROM approvals a JOIN orders o ON o.id=a.order_id
               WHERE a.token_hash=? AND a.org=? AND a.actor=? AND a.order_id=? AND a.amount=?
                 AND o.org=a.org AND o.amount=a.amount AND a.expires>?""",
            (hashlib.sha256((token or "").encode()).hexdigest(), org, actor, order_id, amount, now),
        ).fetchone()
        previous = db.execute("SELECT org, amount FROM refunds WHERE order_id=?", (order_id,)).fetchone()
        if not valid or (previous is not None and previous != (org, amount)):
            log(db, trace, actor, "ledger", "not_booked")
            return "not_booked"
        db.execute("INSERT INTO refunds VALUES(?,?,?) ON CONFLICT(order_id) DO NOTHING", (order_id, org, amount))
        log(db, trace, actor, "ledger", "already_booked" if previous else "booked")
    return "booked"
