import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


def get_connection(db_path: str) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS leads (
                lead_id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                company TEXT,
                language TEXT NOT NULL,
                notes TEXT NOT NULL,
                tier TEXT,
                reason TEXT,
                model_used TEXT,
                suggested_callback TEXT,
                status TEXT NOT NULL DEFAULT 'NEW',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lead_id TEXT NOT NULL,
                action TEXT NOT NULL,
                actor TEXT NOT NULL,
                details TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def upsert_lead(db_path: str, lead: dict[str, Any]) -> None:
    now = _utc_now()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO leads (
                lead_id, full_name, company, language, notes,
                tier, reason, model_used, suggested_callback,
                status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(lead_id) DO UPDATE SET
                tier = excluded.tier,
                reason = excluded.reason,
                model_used = excluded.model_used,
                suggested_callback = excluded.suggested_callback,
                status = excluded.status,
                updated_at = excluded.updated_at
            """,
            (
                lead["lead_id"],
                lead["full_name"],
                lead.get("company", ""),
                lead.get("language", "fr"),
                lead["notes"],
                lead.get("tier"),
                lead.get("reason"),
                lead.get("model_used"),
                lead.get("suggested_callback"),
                lead.get("status", "NEW"),
                now,
                now,
            ),
        )
        conn.commit()


def update_lead_status(
    db_path: str,
    lead_id: str,
    new_status: str,
    actor: str,
    details: Optional[str] = None,
) -> bool:
    now = _utc_now()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "UPDATE leads SET status = ?, updated_at = ? WHERE lead_id = ?",
            (new_status, now, lead_id),
        )
        if cur.rowcount == 0:
            return False
        conn.execute(
            """
            INSERT INTO audit_logs (lead_id, action, actor, details, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (lead_id, f"STATUS_CHANGE:{new_status}", actor, details or "", now),
        )
        conn.commit()
    return True


def fetch_daily_summary(db_path: str) -> dict[str, Any]:
    with get_connection(db_path) as conn:
        tier_rows = conn.execute(
            "SELECT COALESCE(tier, 'UNCLASSIFIED') AS tier, COUNT(*) AS cnt FROM leads GROUP BY tier"
        ).fetchall()
        status_rows = conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM leads GROUP BY status"
        ).fetchall()
    return {
        "by_tier": {row["tier"]: row["cnt"] for row in tier_rows},
        "by_status": {row["status"]: row["cnt"] for row in status_rows},
    }

def get_known_lead_ids(db_path: str) -> set[str]:
    """Retourne l'ensemble des lead_id déjà présents dans la table leads."""
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT lead_id FROM leads").fetchall()
        return {str(row["lead_id"]).strip() for row in rows if row["lead_id"]}


def filter_unprocessed_leads(db_path: str, leads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Filtre une liste de leads pour ne garder que ceux absents de SQLite."""
    known_ids = get_known_lead_ids(db_path)
    return [
        lead for lead in leads
        if str(lead.get("lead_id", "")).strip() not in known_ids
    ]