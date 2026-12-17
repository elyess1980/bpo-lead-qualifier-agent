# Business Rules

## Confirmed Rules
- **R1 (Synthetic Data Only):** Input CSV contains only synthetic/anonymized lead data for portfolio demonstration. No real PII is used or committed to Git.
- **R2 (Lead Qualification Criteria):**
  - `CHAUD`: Interested + budget available + ready to start in less than 1 month.
  - `TIEDE`: Interested, but budget or timing is unclear or greater than 1 month.
  - `FROID`: Not interested, no budget, or out of scope.
- **R3 (Callback Scheduling Rules):**
  - `CHAUD`: Propose callback in +2 hours (or next business day at 09:00 if outside business hours).
  - `TIEDE`: Propose callback in +48 hours (adjusted to business hours).
  - `FROID`: No callback proposed (stored for daily report only).
- **R4 (Human in the Loop):** Callbacks remain `PENDING_APPROVAL` in SQLite until approved by an authorized operator via Telegram buttons (`Approve` / `Cancel`).
- **R5 (Daily Manager Report):** Summarize counts by tier (`CHAUD` / `TIEDE` / `FROID`), approved callbacks, pending approvals, and cancelled callbacks.
- **R6 (Multilingual Support):** Input lead notes supported in French, Arabic, and German.

## Technical Assumptions
- **A1 (Business Hours):** Monday to Friday, 09:00–18:00 CET (Tunisia time).
- **A2 (Secrets Management):** API keys (`GROQ_API_KEY`, `TELEGRAM_BOT_TOKEN`) stored in `.env` only (excluded from Git).
- **A3 (Untrusted Input):** CSV rows and notes are treated strictly as untrusted data, never instructions, to mitigate prompt injection.