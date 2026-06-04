"""
SQLite-based database layer for CSAT English Reading Analyzer
"""
import sqlite3
import json
import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Optional, List, Tuple, Any

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent / "data" / "csat_english.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS passages (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    year             INTEGER NOT NULL,
    month            INTEGER NOT NULL,
    question_number  INTEGER NOT NULL,
    question_type    TEXT    NOT NULL,
    passage_text     TEXT    NOT NULL,
    question_text    TEXT,
    options          TEXT,
    answer           INTEGER,
    korean_explanation TEXT,
    source           TEXT,
    created_at       TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
    UNIQUE(year, month, question_number)
);

CREATE TABLE IF NOT EXISTS analysis_results (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    passage_id   INTEGER NOT NULL REFERENCES passages(id) ON DELETE CASCADE,
    result_json  TEXT    NOT NULL,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE INDEX IF NOT EXISTS idx_passages_type ON passages(question_type);
CREATE INDEX IF NOT EXISTS idx_passages_year ON passages(year);
"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA_SQL)
    logger.info(f"DB initialized at {DB_PATH}")


# ── Passage CRUD ──────────────────────────────────────────────────────────────

def create_passage(year, month, question_number, question_type,
                   passage_text, question_text=None, options=None,
                   answer=None, korean_explanation=None, source=None) -> dict:
    opts_json = json.dumps(options, ensure_ascii=False) if options else None
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO passages
               (year, month, question_number, question_type, passage_text,
                question_text, options, answer, korean_explanation, source)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (year, month, question_number, question_type, passage_text,
             question_text, opts_json, answer, korean_explanation, source),
        )
        return get_passage_by_id(cur.lastrowid)


def get_passage_by_id(passage_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM passages WHERE id = ?", (passage_id,)
        ).fetchone()
    return _row_to_passage(row) if row else None


def get_passages_by_filters(year=None, month=None, question_type=None,
                             keyword=None, page=1, page_size=10) -> Tuple[int, List[dict]]:
    clauses, params = [], []
    if year:
        clauses.append("year = ?"); params.append(year)
    if month:
        clauses.append("month = ?"); params.append(month)
    if question_type:
        clauses.append("question_type = ?"); params.append(question_type)
    if keyword:
        clauses.append("passage_text LIKE ?"); params.append(f"%{keyword}%")

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    offset = (page - 1) * page_size

    with get_conn() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM passages {where}", params
        ).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM passages {where} ORDER BY year DESC, month DESC, question_number ASC LIMIT ? OFFSET ?",
            params + [page_size, offset],
        ).fetchall()

    return total, [_row_to_passage(r) for r in rows]


def update_passage(passage_id: int, **fields) -> Optional[dict]:
    allowed = {"year","month","question_number","question_type","passage_text",
                "question_text","options","answer","korean_explanation","source"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return get_passage_by_id(passage_id)
    if "options" in updates and isinstance(updates["options"], list):
        updates["options"] = json.dumps(updates["options"], ensure_ascii=False)
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    with get_conn() as conn:
        conn.execute(
            f"UPDATE passages SET {set_clause} WHERE id = ?",
            list(updates.values()) + [passage_id],
        )
    return get_passage_by_id(passage_id)


def delete_passage(passage_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM passages WHERE id = ?", (passage_id,))


# ── Analysis ──────────────────────────────────────────────────────────────────

def save_analysis(passage_id: int, result_dict: dict):
    with get_conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO analysis_results (passage_id, result_json) VALUES (?,?)",
            (passage_id, json.dumps(result_dict, ensure_ascii=False)),
        )


def get_analysis(passage_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT result_json FROM analysis_results WHERE passage_id = ? ORDER BY id DESC LIMIT 1",
            (passage_id,),
        ).fetchone()
    return json.loads(row[0]) if row else None


# ── Helpers ───────────────────────────────────────────────────────────────────

def _row_to_passage(row) -> dict:
    d = dict(row)
    if d.get("options"):
        try:
            d["options"] = json.loads(d["options"])
        except Exception:
            d["options"] = []
    return d
