"""SQLite 저장소. 세션/메시지는 절대 삭제하지 않는다(append-only)."""
import sqlite3, time
from config import DB_PATH


def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session TEXT NOT NULL, role TEXT NOT NULL,
            content TEXT NOT NULL, ts REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_msg_session ON messages(session, id);
        CREATE TABLE IF NOT EXISTS summaries(
            session TEXT PRIMARY KEY, summary TEXT NOT NULL,
            upto_id INTEGER NOT NULL, ts REAL NOT NULL);
        """)


def add(session, role, content):
    with conn() as c:
        c.execute("INSERT INTO messages(session,role,content,ts) VALUES(?,?,?,?)",
                  (session, role, content, time.time()))


def history(session):
    with conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT id,role,content FROM messages WHERE session=? ORDER BY id", (session,))]


def get_summary(session):
    with conn() as c:
        r = c.execute("SELECT summary,upto_id FROM summaries WHERE session=?", (session,)).fetchone()
        return (r["summary"], r["upto_id"]) if r else ("", 0)


def set_summary(session, summary, upto_id):
    with conn() as c:
        c.execute("INSERT OR REPLACE INTO summaries VALUES(?,?,?,?)",
                  (session, summary, upto_id, time.time()))
