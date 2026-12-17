from src.database import fetch_daily_summary


def build_daily_report(db_path: str) -> str:
    summary = fetch_daily_summary(db_path)
    by_tier = summary["by_tier"]
    by_status = summary["by_status"]

    lines = [
        "=== Daily Lead Qualification Report ===",
        f"CHAUD : {by_tier.get('CHAUD', 0)}",
        f"TIEDE : {by_tier.get('TIEDE', 0)}",
        f"FROID : {by_tier.get('FROID', 0)}",
        "---------------------------------------",
        f"SCHEDULED        : {by_status.get('SCHEDULED', 0)}",
        f"PENDING_APPROVAL : {by_status.get('PENDING_APPROVAL', 0)}",
        f"CANCELLED        : {by_status.get('CANCELLED', 0)}",
        f"NO_CALLBACK      : {by_status.get('NO_CALLBACK', 0)}",
        f"ERROR            : {by_status.get('ERROR', 0)}",
    ]
    return "\n".join(lines)