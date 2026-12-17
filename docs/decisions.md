# Architecture Decision Records (ADR)

## ADR-001: Hybrid Workflow (1 LLM Agent + 2 Deterministic Tools)
- **Date:** 2026-12-17
- **Decision:** Use 1 LLM agent (`Qualifier Agent`) for multilingual qualification, plus 2 deterministic Python modules (`Scheduler` and `Reporter`).
- **Reason:** Simplest reliable design; eliminates hallucinations in date math and counting, reduces token usage to zero for scheduling/reporting.
- **Alternatives rejected:** Multi-agent LLM supervisor/worker for scheduling and reporting (unnecessary complexity and cost).

## ADR-002: Model Selection and Fallback
- **Date:** 2026-12-17
- **Decision:** Primary model `openai/gpt-oss-120b` via Groq API; fallback `openai/gpt-oss-20b`.
- **Reason:** Fits $0 budget using user's existing Groq setup while providing resilience against rate limits or model failures.

## ADR-003: SQLite for Persistence
- **Date:** 2026-12-17
- **Decision:** Use SQLite for local state, callback approvals, and audit logging.
- **Reason:** Zero-infrastructure, lightweight on 8GB RAM Windows machine, sufficient for portfolio MVP.