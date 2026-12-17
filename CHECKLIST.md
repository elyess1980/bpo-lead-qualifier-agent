# Project Verification Checklist

| ID | Requirement | How to Test | Expected Result | File | Proof | Observed | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| R1 | Synthetic data only | Inspect CSV | No real PII | `data/sample_leads.csv` | Manual inspection | - | NOT VERIFIED |
| R2 | Qualification (FR/AR/DE) | Run eval script | Accurate CHAUD/TIEDE/FROID | `src/qualifier.py` | `python evals/run_evals.py` | - | NOT VERIFIED |
| R3 | Deterministic callback math | Unit tests | +2h / +48h within biz hours | `src/scheduler.py` | `pytest tests/test_scheduler.py` | - | NOT VERIFIED |
| R4 | Human in the Loop approval | Telegram E2E test | Status stays `PENDING_APPROVAL` until click | `src/telegram_bot.py` | Manual + SQLite check | - | NOT VERIFIED |
| R5 | Daily manager report | Run `/report` | Correct counts from SQLite | `src/reporter.py` | `pytest tests/test_reporter.py` | - | NOT VERIFIED |
| S1 | Secrets excluded from Git | Check `.gitignore` | `.env` and `*.db` ignored | `.gitignore` | `git status` | - | NOT VERIFIED |
| S2 | Prompt injection defense | Golden dataset adversarial cases | Malicious note ignored | `src/qualifier.py` | `python evals/run_evals.py` | - | NOT VERIFIED |