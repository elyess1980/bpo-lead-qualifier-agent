from pathlib import Path
from src.database import init_db, upsert_lead, update_lead_status
from src.reporter import build_daily_report


def test_daily_report_counts(tmp_path: Path):
    db_file = str(tmp_path / "test_leads.db")
    init_db(db_file)

    upsert_lead(
        db_file,
        {
            "lead_id": "L1",
            "full_name": "Test One",
            "language": "fr",
            "notes": "Budget ok",
            "tier": "CHAUD",
            "status": "PENDING_APPROVAL",
        },
    )
    upsert_lead(
        db_file,
        {
            "lead_id": "L2",
            "full_name": "Test Two",
            "language": "ar",
            "notes": "Pas interesse",
            "tier": "FROID",
            "status": "NO_CALLBACK",
        },
    )

    assert update_lead_status(db_file, "L1", "SCHEDULED", actor="telegram:123", details="Approved")

    report = build_daily_report(db_file)
    assert "CHAUD : 1" in report
    assert "FROID : 1" in report
    assert "SCHEDULED        : 1" in report
    assert "NO_CALLBACK      : 1" in report