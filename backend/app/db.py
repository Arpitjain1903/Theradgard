"""
ThreadGuard — SQLite Persistence Layer
======================================
Single database, single file: backend/app/complaints.db

Schema:
  complaints  — one row per complaint submitted via /api/agent/route
  audit_log   — append-only event log (status changes, escalations)

Why one DB is enough:
  ThreadGuard is a complaint-routing platform. All state fits in one
  complaints table. ChromaDB (indianlabour project) was a separate
  RAG experiment — it is NOT imported by this backend at all.
"""

import sqlite3
import os
from datetime import datetime, timezone
from typing import Optional, Dict, Any

# ── DB lives next to this file inside the app/ package ───────────────────────
_DB_PATH = os.path.join(os.path.dirname(__file__), "complaints.db")


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row          # row["column"] access
    conn.execute("PRAGMA journal_mode=WAL")  # safe concurrent reads
    return conn


def init_db() -> None:
    """Create tables if they don't exist. Safe to call on every startup."""
    conn = _get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS complaints (
            case_id       TEXT PRIMARY KEY,
            type          TEXT NOT NULL,
            description   TEXT,
            severity      TEXT NOT NULL,
            state         TEXT NOT NULL,
            district      TEXT DEFAULT '',
            pincode       TEXT DEFAULT '',
            ngo_name      TEXT,
            ngo_email     TEXT,
            dept_name     TEXT,
            dept_phone    TEXT,
            dept_samadhan TEXT,
            law_reference TEXT,
            lang          TEXT DEFAULT 'EN',
            submitted_at  TEXT NOT NULL,
            status        TEXT DEFAULT 'processing',
            created_at    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS audit_log (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id       TEXT NOT NULL,
            event         TEXT NOT NULL,
            detail        TEXT,
            ts            TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES complaints(case_id)
        );
    """)
    conn.commit()
    conn.close()


def insert_complaint(data: Dict[str, Any]) -> None:
    """
    Persist a complaint received from the frontend.
    Silently ignored if the same case_id already exists (idempotent).
    """
    now = datetime.now(timezone.utc).isoformat()
    conn = _get_conn()
    conn.execute(
        """
        INSERT OR IGNORE INTO complaints (
            case_id, type, description, severity,
            state, district, pincode,
            ngo_name, ngo_email, dept_name, dept_phone, dept_samadhan,
            law_reference, lang, submitted_at, status, created_at
        ) VALUES (
            :complaintId, :type, :description, :severity,
            :state, :district, :pincode,
            :ngoName, :ngoEmail, :deptName, :deptPhone, :deptSamadhan,
            :lawReference, :lang, :submittedAt, :status, :created_at
        )
        """,
        {**data, "created_at": now},
    )
    conn.execute(
        "INSERT INTO audit_log (case_id, event, detail, ts) VALUES (?, ?, ?, ?)",
        (data["complaintId"], "RECEIVED", f"NGO: {data.get('ngoName')}", now),
    )
    conn.commit()
    conn.close()


def get_complaint(case_id: str) -> Optional[Dict[str, Any]]:
    """Return a complaint row as a dict, or None if not found."""
    conn = _get_conn()
    row = conn.execute(
        "SELECT * FROM complaints WHERE case_id = ?", (case_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def list_complaints(limit: int = 50) -> list:
    """Return the most recent complaints, newest first."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM complaints ORDER BY submitted_at DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_status(case_id: str, new_status: str, detail: str = "") -> bool:
    """Update complaint status and append an audit event. Returns True if updated."""
    now = datetime.now(timezone.utc).isoformat()
    conn = _get_conn()
    cur = conn.execute(
        "UPDATE complaints SET status = ? WHERE case_id = ?",
        (new_status, case_id),
    )
    if cur.rowcount > 0:
        conn.execute(
            "INSERT INTO audit_log (case_id, event, detail, ts) VALUES (?, ?, ?, ?)",
            (case_id, f"STATUS→{new_status.upper()}", detail, now),
        )
    conn.commit()
    conn.close()
    return cur.rowcount > 0
