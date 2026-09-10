# -*- coding: utf-8 -*-
"""SQLite bazasi bilan ishlash. Yengil, tashqi server talab qilmaydi."""
import json
import sqlite3
import threading
import time

from config import DB_PATH

_lock = threading.RLock()
_conn = sqlite3.connect(DB_PATH, check_same_thread=False)
_conn.row_factory = sqlite3.Row
_conn.execute("PRAGMA journal_mode=WAL")
_conn.execute("PRAGMA synchronous=NORMAL")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY,
    username    TEXT,
    full_name   TEXT,
    tg_name     TEXT,
    created_at  INTEGER,
    is_blocked  INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS certificates (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    cert_no     TEXT UNIQUE,
    user_id     INTEGER,
    full_name   TEXT,
    issued_at   INTEGER,
    png_file_id TEXT,
    pdf_file_id TEXT
);
CREATE TABLE IF NOT EXISTS channels (
    chat_id     INTEGER PRIMARY KEY,
    title       TEXT,
    username    TEXT,
    invite_link TEXT,
    added_at    INTEGER
);
CREATE TABLE IF NOT EXISTS questions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER,
    text        TEXT,
    created_at  INTEGER,
    status      TEXT DEFAULT 'new',
    answer      TEXT,
    answered_at INTEGER,
    answered_by INTEGER
);
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS layout (
    element   TEXT PRIMARY KEY,
    cfg       TEXT
);
CREATE INDEX IF NOT EXISTS idx_cert_user ON certificates(user_id);
CREATE INDEX IF NOT EXISTS idx_q_status ON questions(status);
"""

DEFAULT_SETTINGS = {
    "template_path": "",
    "template_w": "0",
    "template_h": "0",
    "cert_prefix": "ANF",
    "cert_start": "1",
    "welcome_text": (
        "Assalomu alaykum! 👋\n\n"
        "Bu bot orqali siz shaxsiy <b>sertifikat</b>ingizni olishingiz mumkin.\n"
        "Boshlash uchun quyidagi tugmani bosing."
    ),
    "success_text": "🎉 Tabriklaymiz! Sertifikatingiz tayyor.",
    "registration_open": "1",
    "require_sub": "1",
    "one_per_user": "1",
    "make_pdf": "1",
    "date_format": "%d.%m.%Y",
}


def init():
    with _lock:
        _conn.executescript(SCHEMA)
        for k, v in DEFAULT_SETTINGS.items():
            _conn.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k, v))
        _conn.commit()


def now() -> int:
    return int(time.time())


# ---------------- settings ----------------
def get_setting(key, default=None):
    with _lock:
        row = _conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    if row is None:
        return DEFAULT_SETTINGS.get(key, default)
    return row["value"]


def set_setting(key, value):
    with _lock:
        _conn.execute(
            "INSERT INTO settings(key,value) VALUES(?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value)),
        )
        _conn.commit()


def get_bool(key) -> bool:
    return str(get_setting(key, "0")) == "1"


# ---------------- layout ----------------
def get_layout(element):
    with _lock:
        row = _conn.execute("SELECT cfg FROM layout WHERE element=?", (element,)).fetchone()
    return json.loads(row["cfg"]) if row else None


def all_layout():
    with _lock:
        rows = _conn.execute("SELECT element,cfg FROM layout").fetchall()
    return {r["element"]: json.loads(r["cfg"]) for r in rows}


def save_layout(element, cfg):
    with _lock:
        _conn.execute(
            "INSERT INTO layout(element,cfg) VALUES(?,?) "
            "ON CONFLICT(element) DO UPDATE SET cfg=excluded.cfg",
            (element, json.dumps(cfg, ensure_ascii=False)),
        )
        _conn.commit()


def reset_layout():
    with _lock:
        _conn.execute("DELETE FROM layout")
        _conn.commit()


# ---------------- users ----------------
def add_user(user_id, username, tg_name):
    with _lock:
        _conn.execute(
            "INSERT OR IGNORE INTO users(user_id,username,tg_name,created_at) VALUES(?,?,?,?)",
            (user_id, username, tg_name, now()),
        )
        _conn.execute(
            "UPDATE users SET username=?, tg_name=? WHERE user_id=?",
            (username, tg_name, user_id),
        )
        _conn.commit()


def set_full_name(user_id, full_name):
    with _lock:
        _conn.execute("UPDATE users SET full_name=? WHERE user_id=?", (full_name, user_id))
        _conn.commit()


def get_user(user_id):
    with _lock:
        return _conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()


def all_user_ids():
    with _lock:
        rows = _conn.execute("SELECT user_id FROM users WHERE is_blocked=0").fetchall()
    return [r["user_id"] for r in rows]


def set_blocked(user_id, flag=1):
    with _lock:
        _conn.execute("UPDATE users SET is_blocked=? WHERE user_id=?", (flag, user_id))
        _conn.commit()


# ---------------- certificates ----------------
def next_cert_no():
    prefix = get_setting("cert_prefix", "ANF")
    start = int(get_setting("cert_start", "1") or 1)
    with _lock:
        row = _conn.execute("SELECT COUNT(*) c FROM certificates").fetchone()
    seq = row["c"] + start
    year = time.strftime("%Y", time.gmtime(now() + 5 * 3600))
    return "%s-%s-%05d" % (prefix, year, seq)


def create_certificate(cert_no, user_id, full_name):
    with _lock:
        _conn.execute(
            "INSERT INTO certificates(cert_no,user_id,full_name,issued_at) VALUES(?,?,?,?)",
            (cert_no, user_id, full_name, now()),
        )
        _conn.commit()


def save_cert_files(cert_no, png_id, pdf_id):
    with _lock:
        _conn.execute(
            "UPDATE certificates SET png_file_id=?, pdf_file_id=? WHERE cert_no=?",
            (png_id, pdf_id, cert_no),
        )
        _conn.commit()


def get_cert_by_no(cert_no):
    with _lock:
        return _conn.execute("SELECT * FROM certificates WHERE cert_no=?", (cert_no,)).fetchone()


def get_cert_by_user(user_id):
    with _lock:
        return _conn.execute(
            "SELECT * FROM certificates WHERE user_id=? ORDER BY id DESC LIMIT 1", (user_id,)
        ).fetchone()


def clear_cert_files():
    """Shablon o'zgarganda eski file_id lar keraksiz bo'ladi."""
    with _lock:
        _conn.execute("UPDATE certificates SET png_file_id=NULL, pdf_file_id=NULL")
        _conn.commit()


# ---------------- channels ----------------
def add_channel(chat_id, title, username, invite_link):
    with _lock:
        _conn.execute(
            "INSERT OR REPLACE INTO channels(chat_id,title,username,invite_link,added_at) "
            "VALUES(?,?,?,?,?)",
            (chat_id, title, username, invite_link, now()),
        )
        _conn.commit()


def del_channel(chat_id):
    with _lock:
        _conn.execute("DELETE FROM channels WHERE chat_id=?", (chat_id,))
        _conn.commit()


def list_channels():
    with _lock:
        return _conn.execute("SELECT * FROM channels ORDER BY added_at").fetchall()


# ---------------- questions ----------------
def add_question(user_id, text):
    with _lock:
        cur = _conn.execute(
            "INSERT INTO questions(user_id,text,created_at) VALUES(?,?,?)",
            (user_id, text, now()),
        )
        _conn.commit()
        return cur.lastrowid


def get_question(qid):
    with _lock:
        return _conn.execute("SELECT * FROM questions WHERE id=?", (qid,)).fetchone()


def list_questions(status=None, limit=10, offset=0):
    with _lock:
        if status:
            return _conn.execute(
                "SELECT * FROM questions WHERE status=? ORDER BY id DESC LIMIT ? OFFSET ?",
                (status, limit, offset),
            ).fetchall()
        return _conn.execute(
            "SELECT * FROM questions ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)
        ).fetchall()


def count_questions(status=None):
    with _lock:
        if status:
            r = _conn.execute("SELECT COUNT(*) c FROM questions WHERE status=?", (status,)).fetchone()
        else:
            r = _conn.execute("SELECT COUNT(*) c FROM questions").fetchone()
    return r["c"]


def answer_question(qid, answer, admin_id):
    with _lock:
        _conn.execute(
            "UPDATE questions SET answer=?, status='answered', answered_at=?, answered_by=? WHERE id=?",
            (answer, now(), admin_id, qid),
        )
        _conn.commit()


def mark_question(qid, status):
    with _lock:
        _conn.execute("UPDATE questions SET status=? WHERE id=?", (status, qid))
        _conn.commit()


# ---------------- statistika ----------------
def stats():
    day = now() - 86400
    week = now() - 7 * 86400
    with _lock:
        c = _conn.execute
        return {
            "users": c("SELECT COUNT(*) x FROM users").fetchone()["x"],
            "users_day": c("SELECT COUNT(*) x FROM users WHERE created_at>?", (day,)).fetchone()["x"],
            "users_week": c("SELECT COUNT(*) x FROM users WHERE created_at>?", (week,)).fetchone()["x"],
            "blocked": c("SELECT COUNT(*) x FROM users WHERE is_blocked=1").fetchone()["x"],
            "certs": c("SELECT COUNT(*) x FROM certificates").fetchone()["x"],
            "certs_day": c("SELECT COUNT(*) x FROM certificates WHERE issued_at>?", (day,)).fetchone()["x"],
            "certs_week": c("SELECT COUNT(*) x FROM certificates WHERE issued_at>?", (week,)).fetchone()["x"],
            "q_new": c("SELECT COUNT(*) x FROM questions WHERE status='new'").fetchone()["x"],
            "q_all": c("SELECT COUNT(*) x FROM questions").fetchone()["x"],
        }


def export_users_rows():
    with _lock:
        return _conn.execute(
            "SELECT u.user_id, u.username, u.full_name, u.created_at, "
            "       (SELECT cert_no FROM certificates c WHERE c.user_id=u.user_id "
            "        ORDER BY c.id DESC LIMIT 1) AS cert_no "
            "FROM users u ORDER BY u.created_at DESC"
        ).fetchall()
